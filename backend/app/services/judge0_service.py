import time
from typing import Any, Dict, Optional

import requests
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.rate_limit import enforce_rate_limit

LANGUAGE_IDS = {
    "python": 71,
    "java": 62,
    "c": 50,
}

ALLOWED_LANGUAGES = set(LANGUAGE_IDS.keys())


class CompilerUnavailable(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def compiler_configured() -> bool:
    return bool(settings.JUDGE0_URL or settings.JUDGE0_API_KEY)


def compiler_status() -> Dict[str, Any]:
    return {
        "available": compiler_configured(),
        "provider": "judge0" if compiler_configured() else None,
        "message": (
            "Judge0 is configured."
            if compiler_configured()
            else "Code execution is unavailable. Set JUDGE0_URL or JUDGE0_API_KEY. Student code is never executed inside the FastAPI process."
        ),
    }


def _base_url() -> str:
    if settings.JUDGE0_URL:
        return settings.JUDGE0_URL.rstrip("/")
    if settings.JUDGE0_API_KEY:
        return f"https://{settings.JUDGE0_RAPIDAPI_HOST}"
    raise CompilerUnavailable(
        "No sandboxed compiler is configured. Set JUDGE0_URL for a self-hosted Judge0 instance "
        "or JUDGE0_API_KEY for Judge0 CE on RapidAPI. Results are not simulated."
    )


def _headers() -> Dict[str, str]:
    headers = {"Content-Type": "application/json"}

    if settings.JUDGE0_API_KEY:
        headers["X-Auth-Token"] = settings.JUDGE0_API_KEY

    return headers


def execute_source(
    language: str,
    source_code: str,
    stdin: str = "",
    cpu_time_limit: float = 2.0,
    memory_limit: int = 128000,
) -> Dict[str, Any]:
    lang = (language or "").strip().lower()
    if lang not in ALLOWED_LANGUAGES:
        raise HTTPException(status_code=400, detail="Language must be python, java, or c.")
    if not source_code or not source_code.strip():
        raise HTTPException(status_code=400, detail="Source code is required.")
    if len(source_code) > 80_000:
        raise HTTPException(status_code=400, detail="Source code exceeds the 80KB size limit.")

    url = _base_url()
    payload = {
        "language_id": LANGUAGE_IDS[lang],
        "source_code": source_code,
        "stdin": stdin or "",
        "cpu_time_limit": min(max(cpu_time_limit, 0.5), 5.0),
        "memory_limit": min(max(memory_limit, 32000), 256000),
        "redirect_stderr_to_stdout": False,
    }
    try:
        create = requests.post(
            f"{url}/submissions",
            params={"base64_encoded": "false", "wait": "false"},
            json=payload,
            headers=_headers(),
            timeout=15,
        )
    except requests.RequestException as exc:
        raise CompilerUnavailable(f"Compiler service is unreachable: {exc}") from exc

    if create.status_code not in (200, 201):
        raise CompilerUnavailable(
            f"Compiler service rejected the submission (HTTP {create.status_code}). No fabricated result was returned."
        )

    token = (create.json() or {}).get("token")
    if not token:
        raise CompilerUnavailable("Compiler service did not return an execution token.")

    result: Dict[str, Any] = {}
    for _ in range(20):
        time.sleep(0.4)
        try:
            poll = requests.get(
                f"{url}/submissions/{token}",
                params={"base64_encoded": "false", "fields": "*"},
                headers=_headers(),
                timeout=15,
            )
        except requests.RequestException as exc:
            raise CompilerUnavailable(f"Compiler polling failed: {exc}") from exc
        if poll.status_code != 200:
            raise CompilerUnavailable(f"Compiler polling returned HTTP {poll.status_code}.")
        result = poll.json()
        status_id = (result.get("status") or {}).get("id")
        if status_id and status_id not in (1, 2):  # In Queue, Processing
            break
    else:
        raise CompilerUnavailable("Compiler timed out waiting for a sandboxed result.")

    status_obj = result.get("status") or {}
    return {
        "status_id": status_obj.get("id"),
        "status": status_obj.get("description") or "Unknown",
        "stdout": result.get("stdout") or "",
        "stderr": result.get("stderr") or "",
        "compile_output": result.get("compile_output") or "",
        "time": result.get("time"),
        "memory": result.get("memory"),
        "exit_code": result.get("exit_code"),
        "token": token,
    }


def compare_output(actual: Optional[str], expected: str) -> bool:
    def norm(value: Optional[str]) -> str:
        text = (value or "").replace("\r\n", "\n").strip()
        lines = [line.rstrip() for line in text.split("\n")]
        return "\n".join(lines).strip()

    return norm(actual) == norm(expected)
