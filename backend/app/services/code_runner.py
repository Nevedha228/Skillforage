"""Sandboxed local code execution for Python, Java and C.

Student code is NEVER executed inside the API process. Every compile and run is a separate
child process, started through a small launcher that:

  1. applies POSIX resource limits (CPU seconds, address space, file size, open files, core dumps);
  2. optionally drops privileges to ``nobody`` when the API itself runs as root;
  3. ``exec``s the real command inside fresh Linux user / network / mount / PID namespaces, with
     the backend directory (``.env``, SQLite files, source) and the home directory hidden behind
     an empty tmpfs.

The launcher is used instead of ``preexec_fn`` because ``preexec_fn`` is not safe in a threaded
server (FastAPI runs sync endpoints in a thread pool).

Honest scope
------------
* This is a Linux-only sandbox. On Windows/macOS the local runner reports itself unavailable.
* It is process/namespace isolation, not a container or VM. Sibling sandbox work directories are
  visible by name while they exist, and kernel-level escapes are out of scope. For hostile,
  multi-tenant production use, prefer Judge0 (see ``judge0_service``) or a container runtime.
* If the namespace sandbox cannot be established on a host, the runner FAILS CLOSED (reports
  unavailable). A rlimit-only mode exists for local development and must be enabled explicitly
  with ``CODE_RUNNER_ALLOW_UNSAFE_LOCAL=true``; it is never allowed when ``APP_ENV=production``.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:  # pragma: no cover - platform dependent
    import resource  # noqa: F401
    _HAS_RESOURCE = True
except ImportError:  # Windows
    _HAS_RESOURCE = False

SUPPORTED_LANGUAGES = ("python", "java", "c")

BACKEND_ROOT = Path(__file__).resolve().parents[2]

# Verdict strings (also persisted in CodingSubmission.verdict)
ACCEPTED = "Accepted"
WRONG_ANSWER = "Wrong Answer"
COMPILATION_ERROR = "Compilation Error"
SYNTAX_ERROR = "Syntax Error"
RUNTIME_ERROR = "Runtime Error"
TIME_LIMIT = "Time Limit Exceeded"
MEMORY_LIMIT = "Memory Limit Exceeded"
OUTPUT_LIMIT = "Output Limit Exceeded"


class RunnerUnavailable(Exception):
    """The sandbox cannot execute code right now. Never converted into a fake result."""


@dataclass
class Limits:
    time_seconds: float = 2.0
    memory_mb: int = 256
    output_bytes: int = 256 * 1024
    max_source_bytes: int = 80_000


@dataclass
class ProcResult:
    status: str  # ok | timeout | memory | output | signal | internal
    exit_code: Optional[int]
    stdout: str
    stderr: str
    wall_ms: int


# --------------------------------------------------------------------------------------
# Launcher: runs as a child python process, applies limits, then execs the target command.
# --------------------------------------------------------------------------------------
_LAUNCHER = r"""
import json, os, resource, sys
cfg = json.loads(sys.argv[1])
cmd = sys.argv[2:]
for name, value in cfg["rlimits"].items():
    try:
        resource.setrlimit(getattr(resource, name), (value, value))
    except (ValueError, OSError):
        pass
os.umask(0o077)
if cfg.get("drop_privileges") and os.geteuid() == 0:
    os.setgroups([])
    os.setgid(65534)
    os.setuid(65534)
os.execvp(cmd[0], cmd)
"""

# Runs inside the new namespaces (as mapped root of the user namespace): hides sensitive
# directories, then execs the real command. Any failure aborts with exit status 97 so the
# runner can fail closed instead of running code with the sandbox half-built.
_NS_SCRIPT = r"""
set -e
while [ "$1" != "--" ]; do
  d="$1"; shift
  if [ -d "$d" ]; then mount -t tmpfs -o size=4k,mode=0555 tmpfs "$d" || exit 97; fi
done
shift
exec "$@"
"""

_state_lock = threading.Lock()
_probe_cache: Dict[str, Any] = {}
_semaphore: Optional[threading.BoundedSemaphore] = None


def _env_flag(name: str, default: bool = False) -> bool:
    return os.getenv(name, "true" if default else "false").strip().lower() in ("1", "true", "yes", "on")


def _is_production() -> bool:
    return os.getenv("APP_ENV", "development").strip().lower() in ("production", "prod")


def _max_concurrent() -> int:
    try:
        return max(1, int(os.getenv("CODE_RUNNER_MAX_CONCURRENT", "3")))
    except ValueError:
        return 3


def _get_semaphore() -> threading.BoundedSemaphore:
    global _semaphore
    with _state_lock:
        if _semaphore is None:
            _semaphore = threading.BoundedSemaphore(_max_concurrent())
        return _semaphore


def _hidden_dirs() -> List[str]:
    dirs = [str(BACKEND_ROOT)]
    home = os.path.expanduser("~")
    if home and home != "/" and os.path.isdir(home):
        dirs.append(home)
    return dirs


def _is_under(path: str, parents: Sequence[str]) -> bool:
    p = os.path.realpath(path)
    return any(p == os.path.realpath(d) or p.startswith(os.path.realpath(d) + os.sep) for d in parents)


def _find_tool(candidates: Sequence[str]) -> Optional[str]:
    """First existing executable that is NOT inside a directory we hide from the sandbox."""
    hidden = _hidden_dirs()
    for name in candidates:
        path = name if os.path.isabs(name) else shutil.which(name)
        if path and os.access(path, os.X_OK) and not _is_under(path, hidden):
            return path
    return None


def _python_path() -> Optional[str]:
    return _find_tool(["/usr/bin/python3", "python3", "/usr/local/bin/python3"])


def _java_tools() -> Dict[str, Optional[List[str]]]:
    java = _find_tool(["java"])
    javac = _find_tool(["javac"])
    compile_cmd: Optional[List[str]] = None
    if javac:
        compile_cmd = [javac]
    elif java:
        # JRE launcher + the jdk.compiler module == javac (verified by _probe)
        try:
            mods = subprocess.run([java, "--list-modules"], capture_output=True, text=True, timeout=15).stdout
        except (OSError, subprocess.SubprocessError):
            mods = ""
        if "jdk.compiler" in mods:
            compile_cmd = [java]
    return {"java": [java] if java else None, "compile": compile_cmd, "via_module": not javac}


def _gcc_path() -> Optional[str]:
    return _find_tool(["gcc", "cc"])


def _namespace_prefix() -> Optional[List[str]]:
    unshare = shutil.which("unshare")
    if not unshare or not sys.platform.startswith("linux"):
        return None
    return [unshare, "--user", "--map-root-user", "--net", "--mount", "--pid", "--fork", "--mount-proc"]


def _probe_namespaces() -> Dict[str, Any]:
    """Verify the namespace sandbox really works on this host (cached)."""
    prefix = _namespace_prefix()
    if prefix is None:
        return {"ok": False, "reason": "Linux 'unshare' is not available on this host."}
    work = tempfile.mkdtemp(prefix="sf_probe_")
    os.chmod(work, 0o777)
    try:
        sh = shutil.which("sh") or "/bin/sh"
        # Inside the sandbox: only the loopback interface may exist, and the backend dir must be empty.
        script = (
            # /proc/net/dev reflects the *current* network namespace (/sys/class/net would show the host's).
            'n=$(tail -n +3 /proc/net/dev | grep -v "^ *lo:" | wc -l); '
            '[ "$n" = "0" ] || exit 91; '
            f'[ -z "$(ls -A {BACKEND_ROOT} 2>/dev/null)" ] || exit 92; exit 0'
        )
        cmd = prefix + [sh, "-c", _NS_SCRIPT, "sh", *_hidden_dirs(), "--", sh, "-c", script]
        proc = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=20)
        if proc.returncode == 0:
            return {"ok": True, "reason": ""}
        reasons = {
            91: "network namespace still exposes a network interface",
            92: "backend directory was not hidden inside the sandbox",
            97: "could not mount tmpfs to hide sensitive directories",
        }
        detail = reasons.get(proc.returncode) or (proc.stderr or "").strip()[:200] or f"exit {proc.returncode}"
        return {"ok": False, "reason": f"Namespace sandbox could not be established: {detail}"}
    except (OSError, subprocess.SubprocessError) as exc:
        return {"ok": False, "reason": f"Namespace sandbox probe failed: {exc}"}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _sandbox_mode() -> Dict[str, Any]:
    """Return {'mode': 'namespaces'|'unsafe-rlimits'|'unavailable', 'reason': str} (cached)."""
    with _state_lock:
        cached = _probe_cache.get("mode")
    if cached:
        return cached
    if not _HAS_RESOURCE or not sys.platform.startswith("linux"):
        result = {"mode": "unavailable", "reason": "The local sandbox requires Linux. Use WSL2, Docker or Judge0."}
    else:
        probe = _probe_namespaces()
        if probe["ok"]:
            result = {"mode": "namespaces", "reason": ""}
        elif _env_flag("CODE_RUNNER_ALLOW_UNSAFE_LOCAL") and not _is_production():
            result = {
                "mode": "unsafe-rlimits",
                "reason": probe["reason"] + " Running with resource limits only (development override).",
            }
        else:
            result = {
                "mode": "unavailable",
                "reason": probe["reason"]
                + " Refusing to run untrusted code without isolation. Configure Judge0, or set "
                "CODE_RUNNER_ALLOW_UNSAFE_LOCAL=true for local development only.",
            }
    with _state_lock:
        _probe_cache["mode"] = result
    return result


def reset_probe_cache() -> None:
    """Test hook."""
    with _state_lock:
        _probe_cache.clear()


def runner_status() -> Dict[str, Any]:
    """Describe what can really run on this host. Used by the UI to show honest availability."""
    sandbox = _sandbox_mode()
    languages: Dict[str, Dict[str, Any]] = {}
    py = _python_path()
    languages["python"] = {
        "available": bool(py) and sandbox["mode"] != "unavailable",
        "reason": "" if py else "No system python3 found outside the application directory.",
    }
    jt = _java_tools()
    languages["java"] = {
        "available": bool(jt["java"] and jt["compile"]) and sandbox["mode"] != "unavailable",
        "reason": "" if (jt["java"] and jt["compile"]) else "Java runtime/compiler (JDK or jdk.compiler module) not found.",
    }
    gcc = _gcc_path()
    languages["c"] = {
        "available": bool(gcc) and sandbox["mode"] != "unavailable",
        "reason": "" if gcc else "gcc not found.",
    }
    for info in languages.values():
        if sandbox["mode"] == "unavailable" and not info["reason"]:
            info["reason"] = sandbox["reason"]
    return {
        "provider": "local-sandbox",
        "isolation": sandbox["mode"],
        "isolation_note": sandbox["reason"],
        "network_isolated": sandbox["mode"] == "namespaces",
        "filesystem_hidden": sandbox["mode"] == "namespaces",
        "languages": languages,
        "available": any(v["available"] for v in languages.values()),
    }


# --------------------------------------------------------------------------------------
# Process execution
# --------------------------------------------------------------------------------------
def _rlimits(language: str, limits: Limits, compiling: bool) -> Dict[str, int]:
    cpu = int(limits.time_seconds * (4 if compiling else 1)) + 2
    rl: Dict[str, int] = {
        "RLIMIT_CPU": cpu + (10 if language == "java" else 0),
        "RLIMIT_FSIZE": max(limits.output_bytes * 4, 1_048_576),
        "RLIMIT_NOFILE": 256,
        "RLIMIT_CORE": 0,
    }
    if language != "java":
        # The JVM reserves a large virtual address space, so the heap is bounded with -Xmx instead.
        rl["RLIMIT_AS"] = (limits.memory_mb * (4 if compiling else 1) + 64) * 1024 * 1024
        rl["RLIMIT_NPROC"] = 512
    return rl


def _run_process(
    language: str,
    real_cmd: List[str],
    workdir: str,
    stdin_text: str,
    limits: Limits,
    wall_seconds: float,
    compiling: bool = False,
) -> ProcResult:
    sandbox = _sandbox_mode()
    if sandbox["mode"] == "unavailable":
        raise RunnerUnavailable(sandbox["reason"])

    cfg = {"rlimits": _rlimits(language, limits, compiling), "drop_privileges": True}
    cmd: List[str] = [sys.executable, "-I", "-c", _LAUNCHER, json.dumps(cfg)]
    if sandbox["mode"] == "namespaces":
        prefix = _namespace_prefix() or []
        sh = shutil.which("sh") or "/bin/sh"
        cmd += prefix + [sh, "-c", _NS_SCRIPT, "sh", *_hidden_dirs(), "--", *real_cmd]
    else:
        cmd += real_cmd

    in_path = os.path.join(workdir, ".stdin")
    out_path = os.path.join(workdir, ".stdout")
    err_path = os.path.join(workdir, ".stderr")
    with open(in_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(stdin_text or "")

    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "HOME": workdir,
        "TMPDIR": workdir,
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
    }  # deliberately NOT inheriting the server environment (no secrets leak into student code)

    started = time.perf_counter()
    status = "ok"
    with open(in_path, "rb") as fin, open(out_path, "wb") as fout, open(err_path, "wb") as ferr:
        try:
            proc = subprocess.Popen(
                cmd, cwd=workdir, stdin=fin, stdout=fout, stderr=ferr, env=env, start_new_session=True,
            )
        except OSError as exc:
            raise RunnerUnavailable(f"Could not start sandbox process: {exc}") from exc
        try:
            proc.wait(timeout=wall_seconds)
        except subprocess.TimeoutExpired:
            status = "timeout"
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
            proc.wait()
    wall_ms = int((time.perf_counter() - started) * 1000)
    exit_code = proc.returncode

    def _read(path: str) -> str:
        try:
            with open(path, "rb") as fh:
                return fh.read(limits.output_bytes + 1).decode("utf-8", errors="replace")
        except OSError:
            return ""

    stdout, stderr = _read(out_path), _read(err_path)

    if status == "ok":
        if exit_code == 97:
            raise RunnerUnavailable("Sandbox setup failed on this host; refusing to run code unisolated.")
        if exit_code is not None and exit_code < 0:
            sig = -exit_code
            if sig == signal.SIGXCPU or sig == signal.SIGKILL and wall_ms >= limits.time_seconds * 1000:
                status = "timeout"
            elif sig == signal.SIGXFSZ:
                status = "output"
            else:
                status = "signal"
        elif len(stdout) > limits.output_bytes:
            status = "output"
        elif (
            "MemoryError" in stderr
            or "java.lang.OutOfMemoryError" in stderr
            or "Cannot allocate memory" in stderr
        ):
            status = "memory"
    return ProcResult(status, exit_code, stdout[: limits.output_bytes], stderr[:16_000], wall_ms)


# --------------------------------------------------------------------------------------
# Language drivers
# --------------------------------------------------------------------------------------
@dataclass
class Compiled:
    ok: bool
    verdict: str = ""
    diagnostics: str = ""
    run_cmd: List[str] = field(default_factory=list)


def _compile(language: str, source: str, workdir: str, limits: Limits) -> Compiled:
    if language == "python":
        py = _python_path()
        if not py:
            raise RunnerUnavailable("python3 is not available to the sandbox.")
        Path(workdir, "main.py").write_text(source, encoding="utf-8")
        res = _run_process("python", [py, "-I", "-B", "-m", "py_compile", "main.py"], workdir, "", limits, 15, True)
        if res.exit_code != 0:
            return Compiled(False, SYNTAX_ERROR, (res.stderr or res.stdout).strip())
        return Compiled(True, run_cmd=[py, "-I", "-B", "main.py"])

    if language == "java":
        tools = _java_tools()
        if not (tools["java"] and tools["compile"]):
            raise RunnerUnavailable("No Java runtime/compiler available to the sandbox.")
        Path(workdir, "Main.java").write_text(source, encoding="utf-8")
        jvm_flags = ["-Xmx256m", "-XX:+UseSerialGC", "-XX:-UsePerfData"]
        javac_args = ["-encoding", "UTF-8", "-proc:none", "-d", workdir, "Main.java"]
        if tools["via_module"]:
            # JRE launcher + jdk.compiler module (no javac binary installed): JVM flags go before -m.
            cmd = tools["compile"] + jvm_flags + ["-m", "jdk.compiler/com.sun.tools.javac.Main"] + javac_args
        else:
            cmd = tools["compile"] + [f"-J{f}" for f in jvm_flags] + javac_args
        res = _run_process("java", cmd, workdir, "", limits, 60, True)
        if res.exit_code != 0:
            return Compiled(False, COMPILATION_ERROR, (res.stderr or res.stdout).strip())
        run_cmd = tools["java"] + [
            f"-Xmx{limits.memory_mb}m", "-Xss16m", "-XX:+UseSerialGC", "-XX:-UsePerfData",
            "-XX:TieredStopAtLevel=1", "-Xshare:auto", "-cp", workdir, "Main",
        ]
        return Compiled(True, run_cmd=run_cmd)

    if language == "c":
        gcc = _gcc_path()
        if not gcc:
            raise RunnerUnavailable("gcc is not available to the sandbox.")
        Path(workdir, "main.c").write_text(source, encoding="utf-8")
        res = _run_process("c", [gcc, "-O2", "-std=c11", "-o", "main", "main.c", "-lm"], workdir, "", limits, 60, True)
        if res.exit_code != 0:
            return Compiled(False, COMPILATION_ERROR, (res.stderr or res.stdout).strip())
        return Compiled(True, run_cmd=[os.path.join(workdir, "main")])

    raise ValueError(f"Unsupported language: {language}")


def _wall_seconds(language: str, limits: Limits) -> float:
    # Wall-clock allowance = CPU limit + interpreter/VM start-up allowance (JVM start-up is slow).
    return limits.time_seconds + (2.0 if language == "java" else 0.75)


def normalize_output(text: Optional[str]) -> str:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in text.strip().split("\n")).strip()


def outputs_match(actual: Optional[str], expected: Optional[str]) -> bool:
    return normalize_output(actual) == normalize_output(expected)


def _classify_run(language: str, res: ProcResult) -> Optional[str]:
    """Return a verdict string if the run itself failed, else None."""
    if res.status == "timeout":
        return TIME_LIMIT
    if res.status == "memory":
        return MEMORY_LIMIT
    if res.status == "output":
        return OUTPUT_LIMIT
    if res.status == "signal":
        return RUNTIME_ERROR
    if res.exit_code not in (0, None):
        return RUNTIME_ERROR
    return None


def _validate_request(language: str, source: str, limits: Limits) -> str:
    lang = (language or "").strip().lower()
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Language must be one of: {', '.join(SUPPORTED_LANGUAGES)}.")
    if not source or not source.strip():
        raise ValueError("Source code is required.")
    if len(source.encode("utf-8")) > limits.max_source_bytes:
        raise ValueError("Source code exceeds the size limit.")
    return lang


class RunnerBusy(Exception):
    pass


def _acquire() -> None:
    if not _get_semaphore().acquire(timeout=5):
        raise RunnerBusy("The code runner is busy. Please try again in a few seconds.")


def run_once(language: str, source: str, stdin_text: str = "", limits: Optional[Limits] = None) -> Dict[str, Any]:
    """Compile (if needed) and run once with free-form input. No pass/fail judgement."""
    limits = limits or Limits()
    lang = _validate_request(language, source, limits)
    _acquire()
    workdir = tempfile.mkdtemp(prefix="sf_run_")
    try:
        os.chmod(workdir, 0o777)  # the unprivileged sandbox uid must be able to write here
        compiled = _compile(lang, source, workdir, limits)
        if not compiled.ok:
            return {"verdict": compiled.verdict, "compile_output": compiled.diagnostics, "stdout": "",
                    "stderr": "", "exit_code": None, "time_ms": None}
        res = _run_process(lang, compiled.run_cmd, workdir, stdin_text, limits, _wall_seconds(lang, limits))
        verdict = _classify_run(lang, res)
        return {
            "verdict": verdict or "Completed",
            "compile_output": "",
            "stdout": res.stdout,
            "stderr": res.stderr,
            "exit_code": res.exit_code,
            "time_ms": res.wall_ms,
        }
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
        _get_semaphore().release()


def judge(
    language: str,
    source: str,
    tests: Sequence[Dict[str, Any]],
    limits: Optional[Limits] = None,
) -> Dict[str, Any]:
    """Run ``source`` against ``tests`` ({stdin, expected, hidden}). Compile once, run each test.

    Hidden tests never expose their input, expected output, or the program's output.
    """
    limits = limits or Limits()
    lang = _validate_request(language, source, limits)
    if not tests:
        raise ValueError("This problem has no test cases.")
    _acquire()
    workdir = tempfile.mkdtemp(prefix="sf_judge_")
    try:
        os.chmod(workdir, 0o777)
        compiled = _compile(lang, source, workdir, limits)
        if not compiled.ok:
            return {"verdict": compiled.verdict, "compile_output": compiled.diagnostics, "passed": 0,
                    "total": len(tests), "results": [], "max_time_ms": None}
        results: List[Dict[str, Any]] = []
        passed = 0
        max_time = 0
        final_verdict = ACCEPTED
        for idx, case in enumerate(tests, start=1):
            hidden = bool(case.get("hidden"))
            res = _run_process(lang, compiled.run_cmd, workdir, case.get("stdin", ""), limits,
                               _wall_seconds(lang, limits))
            max_time = max(max_time, res.wall_ms)
            failure = _classify_run(lang, res)
            ok = failure is None and outputs_match(res.stdout, case.get("expected", ""))
            verdict = ACCEPTED if ok else (failure or WRONG_ANSWER)
            entry: Dict[str, Any] = {"index": idx, "hidden": hidden, "passed": ok, "verdict": verdict,
                                     "time_ms": res.wall_ms}
            if not hidden:
                entry.update({"input": case.get("stdin", ""), "expected": case.get("expected", ""),
                              "actual": res.stdout})
            if not hidden and failure in (RUNTIME_ERROR, MEMORY_LIMIT, OUTPUT_LIMIT) and res.stderr:
                # Diagnostics come from the student's own program (stack trace). They are withheld for
                # hidden tests because an exception message can echo the hidden input.
                entry["stderr"] = res.stderr
            results.append(entry)
            if ok:
                passed += 1
                continue
            if final_verdict == ACCEPTED:
                final_verdict = verdict
            if failure in (TIME_LIMIT, MEMORY_LIMIT, OUTPUT_LIMIT, RUNTIME_ERROR):
                break  # repeating a crash/timeout on every remaining test just burns CPU
        return {"verdict": final_verdict, "compile_output": "", "passed": passed, "total": len(tests),
                "results": results, "max_time_ms": max_time}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
        _get_semaphore().release()
