"""Every reference solution must pass every test of its problem (validates test data AND runner)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import code_runner as cr  # noqa: E402
from app.services.coding_catalog import all_problems, starter_for, DIFFICULTY_ORDER  # noqa: E402

STATUS = cr.runner_status()


def _need(lang):
    if not STATUS["languages"][lang]["available"]:
        try:
            import pytest
            pytest.skip(f"{lang} sandbox unavailable")
        except ImportError:
            raise RuntimeError(f"SKIP {lang}")


def test_catalog_structure():
    slugs = [p["slug"] for p in all_problems()]
    assert len(slugs) == len(set(slugs)) >= 20
    for p in all_problems():
        assert p["difficulty"] in DIFFICULTY_ORDER, p["slug"]
        assert p["sample_io"] and any(not t["hidden"] for t in p["test_cases"]), p["slug"]
        assert any(t["hidden"] for t in p["test_cases"]), f"{p['slug']} needs hidden tests"
        for lang in p["languages"]:
            assert lang in p["starter_code"], (p["slug"], lang)
            assert p["starter_code"][lang].strip() != starter_for(lang).strip()


def _verify(lang):
    _need(lang)
    bad = []
    for p in all_problems():
        if lang not in p["languages"]:
            continue
        r = cr.judge(lang, p["starter_code"][lang], p["test_cases"])
        if r["verdict"] != cr.ACCEPTED:
            bad.append((p["slug"], r["verdict"], r["passed"], r["total"]))
    assert not bad, bad


def test_reference_solutions_python():
    _verify("python")


def test_reference_solutions_java():
    _verify("java")


def test_reference_solutions_c():
    _verify("c")


def test_sample_outputs_are_actually_produced_by_reference_solutions():
    _need("python")
    for p in all_problems():
        s = p["sample_io"][0]
        r = cr.run_once("python", p["starter_code"]["python"], s["input"])
        assert cr.outputs_match(r["stdout"], s["output"]), (p["slug"], r["stdout"], s["output"])
