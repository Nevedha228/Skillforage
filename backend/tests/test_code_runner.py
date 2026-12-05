"""Tests for the sandboxed code runner. These execute real code (no mocks).

They skip themselves when the host cannot provide the namespace sandbox (e.g. Windows/macOS),
because the runner deliberately refuses to run untrusted code without isolation.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import code_runner as cr  # noqa: E402

try:
    import pytest
except ImportError:  # allow running with plain python (see scripts/run_plain_tests.py)
    pytest = None

STATUS = cr.runner_status()


def _need(lang):
    if not STATUS["languages"][lang]["available"]:
        reason = STATUS["languages"][lang]["reason"] or STATUS["isolation_note"]
        if pytest:
            pytest.skip(f"{lang} sandbox unavailable: {reason}")
        raise RuntimeError(f"SKIP {lang}: {reason}")


ADD_PY = "a, b = map(int, input().split())\nprint(a + b)\n"
ADD_TESTS = [
    {"stdin": "3 5\n", "expected": "8\n", "hidden": False},
    {"stdin": "100 250\n", "expected": "350\n", "hidden": True},
]


def test_output_comparison_ignores_trailing_whitespace_only():
    assert cr.outputs_match("8\n", "8")
    assert cr.outputs_match("a  \r\nb\r\n", "a\nb")
    assert not cr.outputs_match("8 9", "8\n9")
    assert not cr.outputs_match("08", "8")


def test_python_accepted():
    _need("python")
    r = cr.judge("python", ADD_PY, ADD_TESTS)
    assert r["verdict"] == cr.ACCEPTED and r["passed"] == 2 and r["total"] == 2


def test_python_wrong_answer_is_not_accepted():
    _need("python")
    r = cr.judge("python", "a, b = map(int, input().split())\nprint(a - b)\n", ADD_TESTS)
    assert r["verdict"] == cr.WRONG_ANSWER and r["passed"] == 0


def test_hidden_tests_do_not_leak_input_expected_or_actual():
    _need("python")
    r = cr.judge("python", "a, b = map(int, input().split())\nprint(a - b)\n", ADD_TESTS)
    hidden = [x for x in r["results"] if x["hidden"]][0]
    assert not hidden["passed"]
    assert not ({"input", "expected", "actual", "stderr"} & set(hidden))


def test_python_syntax_error_reports_real_diagnostic():
    _need("python")
    r = cr.judge("python", "print('hi'\n", ADD_TESTS)
    assert r["verdict"] == cr.SYNTAX_ERROR and "SyntaxError" in r["compile_output"]
    assert r["passed"] == 0 and r["results"] == []


def test_python_runtime_error_has_traceback():
    _need("python")
    r = cr.judge("python", "print(1 // 0)\n", [{"stdin": "", "expected": "1", "hidden": False}])
    assert r["verdict"] == cr.RUNTIME_ERROR
    assert "ZeroDivisionError" in r["results"][0]["stderr"]


def test_python_time_limit():
    _need("python")
    r = cr.judge("python", "while True:\n    pass\n", [{"stdin": "", "expected": "", "hidden": False}],
                 cr.Limits(time_seconds=1.0))
    assert r["verdict"] == cr.TIME_LIMIT


def test_python_memory_limit():
    _need("python")
    r = cr.judge("python", "x = bytearray(2 * 1024 * 1024 * 1024)\nprint(len(x))\n",
                 [{"stdin": "", "expected": "", "hidden": False}], cr.Limits(memory_mb=128))
    assert r["verdict"] == cr.MEMORY_LIMIT


def test_python_output_flood_is_capped():
    _need("python")
    r = cr.run_once("python", "import sys\nwhile True:\n    sys.stdout.write('x' * 65536)\n", "",
                    cr.Limits(time_seconds=2.0))
    assert r["verdict"] in (cr.OUTPUT_LIMIT, cr.TIME_LIMIT)
    assert len(r["stdout"]) <= cr.Limits().output_bytes


def test_empty_and_unsupported_input_rejected_not_faked():
    for lang, src in (("python", "   "), ("ruby", "puts 1")):
        try:
            cr.judge(lang, src, ADD_TESTS)
        except ValueError:
            continue
        raise AssertionError("expected ValueError")


# ---- sandbox escape attempts -----------------------------------------------------------
def test_sandbox_has_no_network():
    _need("python")
    code = (
        "import socket\n"
        "try:\n"
        "    socket.create_connection(('1.1.1.1', 80), timeout=2)\n"
        "    print('CONNECTED')\n"
        "except OSError as e:\n"
        "    print('BLOCKED')\n"
    )
    r = cr.run_once("python", code)
    assert r["stdout"].strip() == "BLOCKED", r


def test_sandbox_cannot_read_backend_env_or_databases():
    _need("python")
    env_file = cr.BACKEND_ROOT / ".env"
    code = (
        "import os\n"
        f"p = {str(cr.BACKEND_ROOT)!r}\n"
        "print(sorted(os.listdir(p)))\n"
        f"print(os.path.exists({str(env_file)!r}))\n"
    )
    r = cr.run_once("python", code)
    assert r["stdout"].splitlines() == ["[]", "False"], r


def test_server_environment_is_not_inherited():
    _need("python")
    os.environ["SF_TEST_SECRET"] = "super-secret-value"
    try:
        r = cr.run_once("python", "import os\nprint(os.environ.get('SF_TEST_SECRET', 'ABSENT'))\n")
    finally:
        del os.environ["SF_TEST_SECRET"]
    assert r["stdout"].strip() == "ABSENT"


def test_cannot_see_server_processes():
    _need("python")
    code = "import os\nprint(len([d for d in os.listdir('/proc') if d.isdigit()]))\n"
    r = cr.run_once("python", code)
    assert int(r["stdout"].strip()) <= 3, r  # only the sandbox's own processes


def test_fork_bomb_is_contained():
    _need("python")
    code = "import os\nwhile True:\n    os.fork()\n"
    r = cr.run_once("python", code, "", cr.Limits(time_seconds=1.0))
    assert r["verdict"] in (cr.TIME_LIMIT, cr.RUNTIME_ERROR, cr.MEMORY_LIMIT)
    # and the host is still healthy afterwards
    again = cr.judge("python", ADD_PY, ADD_TESTS)
    assert again["verdict"] == cr.ACCEPTED


# ---- Java ------------------------------------------------------------------------------
JAVA_ADD = """import java.util.*;
public class Main {
  public static void main(String[] args) {
    Scanner sc = new Scanner(System.in);
    System.out.println(sc.nextInt() + sc.nextInt());
  }
}
"""


def test_java_accepted():
    _need("java")
    r = cr.judge("java", JAVA_ADD, ADD_TESTS)
    assert r["verdict"] == cr.ACCEPTED and r["passed"] == 2, r


def test_java_compilation_error_has_real_javac_output():
    _need("java")
    r = cr.judge("java", JAVA_ADD.replace("sc.nextInt() + sc.nextInt()", "sc.nextInt() + undefinedVar"), ADD_TESTS)
    assert r["verdict"] == cr.COMPILATION_ERROR
    assert "undefinedVar" in r["compile_output"] and "cannot find symbol" in r["compile_output"]


def test_java_runtime_exception():
    _need("java")
    src = 'public class Main { public static void main(String[] a) { int[] x = new int[1]; System.out.println(x[3]); } }'
    r = cr.judge("java", src, [{"stdin": "", "expected": "0", "hidden": False}])
    assert r["verdict"] == cr.RUNTIME_ERROR
    assert "ArrayIndexOutOfBoundsException" in r["results"][0]["stderr"]


def test_java_time_limit():
    _need("java")
    src = 'public class Main { public static void main(String[] a) { while (true) {} } }'
    r = cr.judge("java", src, [{"stdin": "", "expected": "", "hidden": False}], cr.Limits(time_seconds=1.0))
    assert r["verdict"] == cr.TIME_LIMIT


def test_java_memory_limit():
    _need("java")
    src = ('import java.util.*; public class Main { public static void main(String[] a) {'
           ' List<long[]> l = new ArrayList<>(); while (true) l.add(new long[10_000_000]); } }')
    r = cr.judge("java", src, [{"stdin": "", "expected": "", "hidden": False}], cr.Limits(memory_mb=64))
    assert r["verdict"] == cr.MEMORY_LIMIT, r


# ---- C ---------------------------------------------------------------------------------
def test_c_accepted_and_compile_error():
    _need("c")
    ok = '#include <stdio.h>\nint main(){int a,b;scanf("%d %d",&a,&b);printf("%d\\n",a+b);return 0;}\n'
    assert cr.judge("c", ok, ADD_TESTS)["verdict"] == cr.ACCEPTED
    bad = cr.judge("c", ok.replace("return 0;", "return missing;"), ADD_TESTS)
    assert bad["verdict"] == cr.COMPILATION_ERROR and "missing" in bad["compile_output"]
