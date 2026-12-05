"""Facade that picks the execution backend honestly: local sandbox, Judge0, or unavailable.

CODE_RUNNER_MODE: auto (default) | local | judge0 | off
"""
import os
from typing import Any, Dict, Sequence

from app.services import code_runner as cr
from app.services.judge0_judge import judge_with_judge0, run_with_judge0

RunnerUnavailable = cr.RunnerUnavailable
RunnerBusy = cr.RunnerBusy


def _mode() -> str:
    return os.getenv("CODE_RUNNER_MODE", "auto").strip().lower()


def _judge0_configured() -> bool:
    return bool(os.getenv("JUDGE0_URL") or os.getenv("JUDGE0_API_KEY"))


def _limits(time_seconds: float, memory_kb: int) -> cr.Limits:
    return cr.Limits(time_seconds=time_seconds, memory_mb=max(64, int(memory_kb) // 1000))


def status() -> Dict[str, Any]:
    mode = _mode()
    local = cr.runner_status() if mode in ("auto", "local") else None
    languages: Dict[str, Dict[str, Any]] = {}
    backend = None
    note = ""
    if mode == "off":
        note = "Code execution is disabled by CODE_RUNNER_MODE=off."
    elif local and local["available"]:
        backend, languages = "local-sandbox", local["languages"]
        if local["isolation"] != "namespaces":
            note = local["isolation_note"]
    elif mode in ("auto", "judge0") and _judge0_configured():
        backend = "judge0"
        languages = {lang: {"available": True, "reason": ""} for lang in ("python", "java", "c")}
        note = "Using the configured Judge0 service (reachability is only known when code is submitted)."
    else:
        note = (local["isolation_note"] if local else "") or (
            "No code execution backend is configured. Set JUDGE0_URL / JUDGE0_API_KEY, or run the backend on Linux "
            "with namespace support."
        )
        languages = local["languages"] if local else {}
    return {
        "available": backend is not None,
        "backend": backend,
        "isolation": (local or {}).get("isolation") if backend == "local-sandbox" else ("remote" if backend else None),
        "network_isolated": bool((local or {}).get("network_isolated")) if backend == "local-sandbox" else bool(backend),
        "languages": languages,
        "message": note,
    }


def _use_judge0() -> bool:
    mode = _mode()
    if mode == "off":
        raise RunnerUnavailable("Code execution is disabled on this server.")
    if mode in ("auto", "local"):
        if cr.runner_status()["available"]:
            return False
        if mode == "local" or not _judge0_configured():
            raise RunnerUnavailable(cr.runner_status()["isolation_note"] or "Local code runner is unavailable.")
    if not _judge0_configured():
        raise RunnerUnavailable("Judge0 is not configured.")
    return True


def _judge0_execute():
    from app.services.judge0_service import execute_source, CompilerUnavailable  # imports fastapi/requests

    def run(*args, **kwargs):
        try:
            return execute_source(*args, **kwargs)
        except CompilerUnavailable as exc:
            raise RunnerUnavailable(exc.message) from exc

    return run


def judge(language: str, source: str, tests: Sequence[Dict[str, Any]], time_seconds: float, memory_kb: int) -> Dict[str, Any]:
    if _use_judge0():
        return judge_with_judge0(_judge0_execute(), language, source, tests, time_seconds, memory_kb)
    return cr.judge(language, source, tests, _limits(time_seconds, memory_kb))


def run_once(language: str, source: str, stdin: str, time_seconds: float, memory_kb: int) -> Dict[str, Any]:
    if _use_judge0():
        return run_with_judge0(_judge0_execute(), language, source, stdin, time_seconds, memory_kb)
    return cr.run_once(language, source, stdin, _limits(time_seconds, memory_kb))
