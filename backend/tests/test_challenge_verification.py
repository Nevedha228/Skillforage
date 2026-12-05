"""XP must only be awarded when a submission is actually verified.

Regression for: 6 of 8 seeded challenges paid out full XP for any text of 3+ characters because
only `keywords`/`keyword_check` rules were honoured and every other rule was silently ignored.
"""
import uuid

import pytest
from sqlalchemy import func

from app.models import Challenge, UserXPLog
from app.api.v1.challenges import verify_submission


def make_challenge(db, rules, xp=50, ctype="quiz"):
    ch = Challenge(
        title=f"t-{uuid.uuid4().hex[:6]}", challenge_type="daily", skill_category="SQL",
        description="d", hints=[], xp_reward=xp, solution_type=ctype, verification_rules=rules, is_active=True,
    )
    db.add(ch)
    db.commit()
    db.refresh(ch)
    return ch


@pytest.fixture
def authed(client, create_test_user):
    uid = uuid.uuid4().hex[:10]
    user, token = create_test_user(f"ch_{uid}", f"ch_{uid}@college.edu")
    client.cookies.set("sf_session", token)
    return client, user


def xp_of(db, user):
    return db.query(func.coalesce(func.sum(UserXPLog.xp_amount), 0)).filter(UserXPLog.user_id == user.id).scalar()


def submit(client, ch, text):
    return client.post(f"/api/v1/challenges/{ch.id}/submit", json={"submission_text": text}).json()


def test_garbage_text_earns_nothing_when_challenge_has_no_rules(authed, db_session):
    client, user = authed
    ch = make_challenge(db_session, {})
    res = submit(client, ch, "abc")
    assert res["is_valid"] is False and res["xp_awarded"] == 0
    assert xp_of(db_session, user) == 0


def test_code_challenge_requiring_execution_never_auto_passes(authed, db_session):
    client, user = authed
    ch = make_challenge(db_session, {"test_inputs": ["a"], "expected": ["a"]}, ctype="code")
    res = submit(client, ch, "def solve(s): return s")
    assert res["is_valid"] is False and res["xp_awarded"] == 0
    assert "code execution" in res["message"].lower()
    assert xp_of(db_session, user) == 0


def test_keyword_challenge_pays_once(authed, db_session):
    client, user = authed
    ch = make_challenge(db_session, {"keyword_check": ["GROUP BY", "HAVING"]}, xp=50)
    assert submit(client, ch, "SELECT 1")["is_valid"] is False
    ok = submit(client, ch, "SELECT d, AVG(s) FROM t GROUP BY d HAVING AVG(s) > 1")
    assert ok["is_valid"] is True and ok["xp_awarded"] == 50
    again = submit(client, ch, "SELECT d FROM t GROUP BY d HAVING 1=1")
    assert again["xp_awarded"] == 0
    assert xp_of(db_session, user) == 50


def test_window_function_rule(authed, db_session):
    client, _ = authed
    ch = make_challenge(db_session, {"window_function": "DENSE_RANK"}, xp=120)
    assert submit(client, ch, "SELECT * FROM t ORDER BY salary DESC LIMIT 1 OFFSET 2")["is_valid"] is False
    assert submit(client, ch, "SELECT DENSE_RANK() OVER (ORDER BY salary DESC) r FROM t")["xp_awarded"] == 120


@pytest.mark.parametrize("answer,ok", [("0.8", True), ("80%", True), ("80", True), ("0.5", False), ("no idea", False)])
def test_numeric_answer_rule(answer, ok):
    verified, _ = verify_submission({"expected": 0.8}, answer)
    assert (verified is True) is ok
