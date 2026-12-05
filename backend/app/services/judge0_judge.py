"""Turn Judge0 per-run results into the same verdict structure the local runner produces.

Kept free of framework imports so it can be unit-tested with a fake executor. The executor is
``judge0_service.execute_source`` in production.
"""
from typing import Any, Callable, Dict, List, Sequence

from app.services import code_runner as cr


def _verdict_for(language: str, result: Dict[str, Any]) -> str:
    """Map a Judge0 status to a verdict, or '' when the program ran to completion."""
    sid = result.get("status_id")
    stderr = result.get("stderr") or ""
    if sid in (3, 4):
        return ""
    if sid == 5:
        return cr.TIME_LIMIT
    if sid == 6:
        return cr.COMPILATION_ERROR
    if sid in (7, 8, 9, 10, 11, 12):
        if language == "python" and "SyntaxError" in stderr:
            return cr.SYNTAX_ERROR
        if "MemoryError" in stderr or "OutOfMemoryError" in stderr:
            return cr.MEMORY_LIMIT
        return cr.RUNTIME_ERROR
    raise cr.RunnerUnavailable(f"Compiler service returned an unusable status ({result.get('status')}).")


def judge_with_judge0(
    execute: Callable[..., Dict[str, Any]],
    language: str,
    source: str,
    tests: Sequence[Dict[str, Any]],
    time_seconds: float,
    memory_kb: int,
) -> Dict[str, Any]:
    results: List[Dict[str, Any]] = []
    passed = 0
    final = cr.ACCEPTED
    max_time = 0
    for idx, case in enumerate(tests, start=1):
        hidden = bool(case.get("hidden"))
        raw = execute(language, source, stdin=case.get("stdin", ""), cpu_time_limit=time_seconds, memory_limit=memory_kb)
        failure = _verdict_for(language, raw)
        if failure in (cr.COMPILATION_ERROR, cr.SYNTAX_ERROR) and idx == 1:
            diag = (raw.get("compile_output") or raw.get("stderr") or "").strip()
            return {"verdict": failure, "compile_output": diag, "passed": 0, "total": len(tests),
                    "results": [], "max_time_ms": None}
        t_ms = int(float(raw.get("time") or 0) * 1000)
        max_time = max(max_time, t_ms)
        ok = not failure and cr.outputs_match(raw.get("stdout"), case.get("expected", ""))
        verdict = cr.ACCEPTED if ok else (failure or cr.WRONG_ANSWER)
        entry: Dict[str, Any] = {"index": idx, "hidden": hidden, "passed": ok, "verdict": verdict, "time_ms": t_ms}
        if not hidden:
            entry.update({"input": case.get("stdin", ""), "expected": case.get("expected", ""),
                          "actual": raw.get("stdout") or ""})
            if failure == cr.RUNTIME_ERROR and raw.get("stderr"):
                entry["stderr"] = raw["stderr"]
        results.append(entry)
        if ok:
            passed += 1
            continue
        if final == cr.ACCEPTED:
            final = verdict
        if failure:
            break
    return {"verdict": final, "compile_output": "", "passed": passed, "total": len(tests),
            "results": results, "max_time_ms": max_time}


def run_with_judge0(execute: Callable[..., Dict[str, Any]], language: str, source: str, stdin: str,
                    time_seconds: float, memory_kb: int) -> Dict[str, Any]:
    raw = execute(language, source, stdin=stdin, cpu_time_limit=time_seconds, memory_limit=memory_kb)
    failure = _verdict_for(language, raw)
    compile_like = failure in (cr.COMPILATION_ERROR, cr.SYNTAX_ERROR)
    return {
        "verdict": failure or "Completed",
        "compile_output": (raw.get("compile_output") or raw.get("stderr") or "") if compile_like else "",
        "stdout": raw.get("stdout") or "",
        "stderr": "" if compile_like else (raw.get("stderr") or ""),
        "exit_code": raw.get("exit_code"),
        "time_ms": int(float(raw.get("time") or 0) * 1000),
    }
