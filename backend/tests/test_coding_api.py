"""API tests for /coding. NOTE: written alongside the runner; see README for how to run the suite."""
import uuid

import pytest
from sqlalchemy import func

from app.models import CodingSubmission, UserXPLog
from app.services import code_execution as ce
from app.services import code_runner as cr

SOLVE_PY = "a, b = map(int, input().split())\nprint(a + b)\n"
RUNNER_OK = cr.runner_status()["languages"]["python"]["available"]


@pytest.fixture
def authed(client, create_test_user):
    uid = uuid.uuid4().hex[:10]
    user, token = create_test_user(f"cd_{uid}", f"cd_{uid}@college.edu")
    client.cookies.set("sf_session", token)
    return client, user


def xp_of(db, user):
    return db.query(func.coalesce(func.sum(UserXPLog.xp_amount), 0)).filter(UserXPLog.user_id == user.id).scalar()


def fake_judge(verdict, passed, total):
    def _judge(language, source, tests, time_seconds, memory_kb):
        return {"verdict": verdict, "compile_output": "", "passed": passed, "total": total,
                "results": [{"index": 1, "hidden": False, "passed": passed == total, "verdict": verdict, "time_ms": 5}],
                "max_time_ms": 5}
    return _judge


def test_requires_login(client):
    client.cookies.clear()
    assert client.get("/api/v1/coding/problems").status_code == 401
    assert client.post("/api/v1/coding/problems/sum-two-integers/submit",
                       json={"language": "python", "source_code": "print(1)"}).status_code == 401


def test_catalog_lists_required_topics_and_difficulties(authed):
    client, _ = authed
    data = client.get("/api/v1/coding/problems").json()
    topics = " | ".join(data["topics"]).lower()
    for needed in ("recursion", "hashing", "linked lists", "trees", "graphs", "object-oriented", "loops"):
        assert needed in topics, needed
    assert {p["difficulty"] for p in data["problems"]} == {"Basic", "Easy", "Medium", "Hard", "Advanced"}


def test_detail_never_exposes_hidden_tests_or_solutions(authed):
    client, _ = authed
    body = client.get("/api/v1/coding/problems/sum-two-integers").json()
    text = str(body)
    assert "test_cases" not in body and "350" not in text  # hidden expected output
    assert body["starter_code"]["python"].strip().startswith("#")  # empty template, not the solution
    assert "map(int, input().split())" not in body["starter_code"]["python"]
    assert body["solution_explanation"] is None  # revealed only after solving


def test_unsupported_language_rejected(authed):
    client, _ = authed
    r = client.post("/api/v1/coding/problems/sum-two-integers/submit", json={"language": "ruby", "source_code": "puts 1"})
    assert r.status_code == 400


def test_runner_unavailable_returns_503_and_records_nothing(authed, db_session, monkeypatch):
    client, user = authed
    def boom(*a, **k):
        raise ce.RunnerUnavailable("no sandbox here.")
    monkeypatch.setattr(ce, "judge", boom)
    r = client.post("/api/v1/coding/problems/sum-two-integers/submit", json={"language": "python", "source_code": SOLVE_PY})
    assert r.status_code == 503 and "no sandbox here" in r.json()["detail"]
    assert db_session.query(CodingSubmission).filter_by(user_id=user.id).count() == 0
    assert xp_of(db_session, user) == 0


def test_xp_only_for_accepted_and_only_once(authed, db_session, monkeypatch):
    client, user = authed
    url = "/api/v1/coding/problems/sum-two-integers/submit"
    body = {"language": "python", "source_code": SOLVE_PY}

    monkeypatch.setattr(ce, "judge", fake_judge("Wrong Answer", 1, 4))
    r = client.post(url, json=body).json()
    assert not r["accepted"] and r["xp_awarded"] == 0 and xp_of(db_session, user) == 0

    monkeypatch.setattr(ce, "judge", fake_judge("Accepted", 4, 4))
    first = client.post(url, json=body).json()
    assert first["accepted"] and first["xp_awarded"] == 10 and first["first_solve"]
    again = client.post(url, json=body).json()
    assert again["accepted"] and again["xp_awarded"] == 0 and not again["first_solve"]
    assert xp_of(db_session, user) == 10
    assert db_session.query(CodingSubmission).filter_by(user_id=user.id).count() == 3  # history preserved


def test_partial_pass_is_never_accepted(authed, db_session, monkeypatch):
    client, user = authed
    monkeypatch.setattr(ce, "judge", fake_judge("Accepted", 3, 4))  # even a lying backend: passed < total
    r = client.post("/api/v1/coding/problems/sum-two-integers/submit", json={"language": "python", "source_code": SOLVE_PY}).json()
    assert not r["accepted"] and xp_of(db_session, user) == 0


def test_submissions_are_private_per_user(authed, client, create_test_user, monkeypatch):
    client_a, _ = authed
    monkeypatch.setattr(ce, "judge", fake_judge("Accepted", 4, 4))
    client_a.post("/api/v1/coding/problems/sum-two-integers/submit", json={"language": "python", "source_code": SOLVE_PY})
    assert len(client_a.get("/api/v1/coding/problems/sum-two-integers/submissions").json()) == 1
    uid = uuid.uuid4().hex[:10]
    _, token_b = create_test_user(f"cdb_{uid}", f"cdb_{uid}@college.edu")
    client.cookies.set("sf_session", token_b)
    assert client.get("/api/v1/coding/problems/sum-two-integers/submissions").json() == []
    detail = client.get("/api/v1/coding/problems/sum-two-integers").json()
    assert detail["solved"] is False and detail["solution_explanation"] is None


@pytest.mark.skipif(not RUNNER_OK, reason="local sandbox unavailable on this host")
def test_end_to_end_real_execution(authed, db_session):
    client, user = authed
    url = "/api/v1/coding/problems/sum-two-integers"
    bad = client.post(f"{url}/submit", json={"language": "python", "source_code": "print(0)"}).json()
    assert bad["verdict"] == "Wrong Answer" and bad["xp_awarded"] == 0
    syn = client.post(f"{url}/submit", json={"language": "python", "source_code": "print("}).json()
    assert syn["verdict"] == "Syntax Error" and "SyntaxError" in syn["compile_output"]
    run = client.post(f"{url}/run", json={"language": "python", "source_code": SOLVE_PY, "stdin": "20 22\n"}).json()
    assert run["stdout"].strip() == "42"
    ok = client.post(f"{url}/submit", json={"language": "python", "source_code": SOLVE_PY}).json()
    assert ok["accepted"] and ok["xp_awarded"] == 10 and ok["solution_explanation"]
    hidden = [x for x in ok["results"] if x["hidden"]]
    assert hidden and not ({"input", "expected", "actual"} & set(hidden[0]))
