"""Judge0 adapter tests with a FAKE executor (no Judge0 server was available when writing these).

They prove the status mapping and the 'never accept without comparing output' rule; they do not
prove connectivity to a real Judge0 instance.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import code_runner as cr  # noqa: E402
from app.services.judge0_judge import judge_with_judge0, run_with_judge0  # noqa: E402

TESTS = [{"stdin": "1 2\n", "expected": "3\n", "hidden": False}, {"stdin": "5 5\n", "expected": "10\n", "hidden": True}]


def fake(outputs):
    it = iter(outputs)
    def _exec(language, source, stdin="", cpu_time_limit=2, memory_limit=128000):
        return next(it)
    return _exec


def ok(stdout):
    return {"status_id": 3, "status": "Accepted", "stdout": stdout, "stderr": "", "compile_output": "", "time": "0.01", "exit_code": 0}


def test_accepted_requires_matching_output_not_judge0_status():
    # Judge0 says status 3 for BOTH, but the second output is wrong => must be Wrong Answer.
    r = judge_with_judge0(fake([ok("3\n"), ok("11\n")]), "python", "x", TESTS, 2.0, 128000)
    assert r["verdict"] == cr.WRONG_ANSWER and r["passed"] == 1
    assert "actual" not in r["results"][1]  # hidden


def test_all_pass_is_accepted():
    r = judge_with_judge0(fake([ok("3\n"), ok("10")]), "python", "x", TESTS, 2.0, 128000)
    assert r["verdict"] == cr.ACCEPTED and r["passed"] == r["total"] == 2


def test_compile_error_maps_with_real_diagnostics():
    ce = {"status_id": 6, "status": "Compilation Error", "stdout": "", "stderr": "", "compile_output": "Main.java:3: error: ';' expected", "time": None, "exit_code": None}
    r = judge_with_judge0(fake([ce]), "java", "x", TESTS, 2.0, 128000)
    assert r["verdict"] == cr.COMPILATION_ERROR and "';' expected" in r["compile_output"]


def test_python_syntax_error_detected_from_nzec():
    se = {"status_id": 11, "status": "Runtime Error (NZEC)", "stdout": "", "stderr": "  File \"main.py\", line 1\nSyntaxError: invalid syntax", "compile_output": "", "time": "0.01", "exit_code": 1}
    r = judge_with_judge0(fake([se]), "python", "x", TESTS, 2.0, 128000)
    assert r["verdict"] == cr.SYNTAX_ERROR


def test_tle_and_runtime_error_stop_early():
    tle = {"status_id": 5, "status": "Time Limit Exceeded", "stdout": "", "stderr": "", "compile_output": "", "time": "2.0", "exit_code": None}
    r = judge_with_judge0(fake([tle]), "python", "x", TESTS, 2.0, 128000)
    assert r["verdict"] == cr.TIME_LIMIT and len(r["results"]) == 1


def test_internal_error_is_unavailable_not_a_fake_verdict():
    bad = {"status_id": 13, "status": "Internal Error", "stdout": "", "stderr": "", "compile_output": "", "time": None, "exit_code": None}
    try:
        judge_with_judge0(fake([bad]), "python", "x", TESTS, 2.0, 128000)
    except cr.RunnerUnavailable:
        return
    raise AssertionError("expected RunnerUnavailable")


def test_run_once_passthrough():
    r = run_with_judge0(fake([ok("hello\n")]), "python", "x", "", 2.0, 128000)
    assert r["verdict"] == "Completed" and r["stdout"] == "hello\n"
