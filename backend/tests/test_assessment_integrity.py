"""Scoring must be computed against the full question set, never just what the client chose to send."""
import uuid

import pytest
from sqlalchemy import func

from app.models import AssessmentQuestion, UserXPLog


def seed_questions(db, category, difficulty, n=5):
    existing = db.query(AssessmentQuestion).filter_by(category=category, difficulty=difficulty).count()
    for i in range(existing, n):
        db.add(AssessmentQuestion(
            category=category, difficulty=difficulty, question_type="multiple_choice",
            question_text=f"{category}-{difficulty}-Q{i}?", options=["A", "B", "C", "D"], correct_answer="A",
            topic_tag="Basics" if i % 2 == 0 else "Advanced Topics", explanation="because", code_starter=None,
        ))
    db.commit()
    return db.query(AssessmentQuestion).filter_by(category=category, difficulty=difficulty).order_by(AssessmentQuestion.id).all()


@pytest.fixture
def ctx(client, create_test_user, db_session):
    uid = uuid.uuid4().hex[:10]
    user, token = create_test_user(f"as_{uid}", f"as_{uid}@college.edu")
    client.cookies.set("sf_session", token)
    return client, user, db_session


def submit(client, qs, answers, category="Python", difficulty="Beginner"):
    return client.post("/api/v1/assessments/submit", json={
        "category": category, "difficulty": difficulty, "time_taken_seconds": 60,
        "answers": [{"question_id": q.id, "selected_answer": a} for q, a in answers],
    })


def xp(db, user):
    return db.query(func.coalesce(func.sum(UserXPLog.xp_amount), 0)).filter(UserXPLog.user_id == user.id).scalar()


def test_one_correct_answer_is_not_100_percent(ctx):
    client, user, db = ctx
    qs = seed_questions(db, "Python", "Beginner")
    res = submit(client, qs, [(qs[0], qs[0].correct_answer)]).json()
    assert res["max_score"] == len(qs)
    assert res["percentage"] == round(100 / len(qs), 1)
    assert res["verification_status"] != "Strong evidence"


def test_all_correct_is_100_and_wrong_is_0(ctx):
    client, _, db = ctx
    qs = seed_questions(db, "SQL", "Beginner")
    assert submit(client, qs, [(q, q.correct_answer) for q in qs], "SQL").json()["percentage"] == 100.0
    assert submit(client, qs, [(q, "definitely-wrong-answer") for q in qs], "SQL").json()["percentage"] == 0.0


def test_empty_submission_rejected_and_not_saved(ctx):
    client, _, db = ctx
    seed_questions(db, "DSA", "Beginner")
    res = client.post("/api/v1/assessments/submit", json={"category": "DSA", "difficulty": "Beginner",
                                                          "time_taken_seconds": 5, "answers": []})
    assert res.status_code == 400
    assert client.get("/api/v1/assessments/history").json()["total_taken"] == 0


def test_questions_from_another_assessment_rejected(ctx):
    client, _, db = ctx
    py = seed_questions(db, "Python", "Beginner")
    sq = seed_questions(db, "OOP", "Advanced")
    res = submit(client, py, [(sq[0], "A")], "Python", "Beginner")
    assert res.status_code == 400


@pytest.mark.parametrize("cat,diff", [("Nope", "Beginner"), ("Python", "zzz")])
def test_invalid_category_or_difficulty_is_400(ctx, cat, diff):
    client, _, _ = ctx
    assert client.get("/api/v1/assessments/start", params={"category": cat, "difficulty": diff}).status_code == 400


def test_start_is_case_insensitive_and_returns_exact_set(ctx):
    client, _, db = ctx
    seed_questions(db, "Web", "Intermediate")
    data = client.get("/api/v1/assessments/start", params={"category": "web", "difficulty": "intermediate"}).json()
    assert data["category"] == "Web" and data["difficulty"] == "Intermediate"
    assert all(q["category"] == "Web" and q["difficulty"] == "Intermediate" for q in data["questions"])
    assert not any("correct" in k for k in data["questions"][0])


def test_retake_is_recorded_but_does_not_farm_xp(ctx):
    client, user, db = ctx
    qs = seed_questions(db, "DBMS", "Beginner")
    answers = [(q, q.correct_answer) for q in qs]
    submit(client, qs, answers, "DBMS")
    after_first = xp(db, user)
    assert after_first > 0
    submit(client, qs, answers, "DBMS")
    assert xp(db, user) == after_first
    assert client.get("/api/v1/assessments/history").json()["total_taken"] == 2
