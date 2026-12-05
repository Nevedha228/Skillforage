import random
import secrets
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.xp import award_xp_once
from app.models import InterviewSession
from app.schemas.interview import (
    InterviewFeedback,
    InterviewQuestion,
    InterviewStartResponse,
    InterviewSubmitRequest,
    InterviewSubmitResponse,
    RubricBreakdown,
)
from app.services.interview_bank import QUESTION_BANK, normalize_type
from app.services.youtube_service import search_skill_videos, youtube_search_url

INTERVIEW_DISCLAIMER = (
    "Practice feedback only. Scores are heuristic or model-assisted estimates of answer quality. "
    "They do not measure personality, honesty, intelligence, accent, or hiring outcomes."
)

FILLERS = [" um ", " uh ", " like ", " you know ", " basically ", " actually ", " idk ", " stuff ", " whatever "]


def _recent_question_ids(db: Session, user_id: int) -> set:
    recent = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user_id)
        .order_by(InterviewSession.created_at.desc())
        .limit(8)
        .all()
    )
    seen = set()
    for session in recent:
        for item in session.questions_and_answers or []:
            qid = item.get("question_id") or item.get("id")
            if qid is not None:
                seen.add(int(qid))
    return seen


def _pick_questions(interview_type: str, difficulty: str, count: int, exclude: set) -> List[InterviewQuestion]:
    bank = QUESTION_BANK.get(normalize_type(interview_type), QUESTION_BANK["technical"])
    unused = [q for q in bank if q.id not in exclude]
    pool = unused if len(unused) >= max(2, count) else list(bank)
    k = min(count, len(pool))
    picked = random.sample(pool, k=k)
    if difficulty.lower() == "beginner":
        picked = picked[: max(2, min(3, len(picked)))]
    elif difficulty.lower() == "advanced":
        picked = picked[: min(5, len(picked))]
    return picked


def _follow_up(answer_text: str, original: InterviewQuestion) -> Optional[str]:
    text = (answer_text or "").lower()
    if any(w in text for w in ["database", "sql", "schema", "table"]):
        return "Follow-up: how did you keep data integrity, and what query would you optimize first?"
    if any(w in text for w in ["api", "endpoint", "rest", "fastapi"]):
        return "Follow-up: how do you validate input and what status codes do you return on failure?"
    if any(w in text for w in ["react", "frontend", "ui"]):
        return "Follow-up: how did you manage state and empty or error views?"
    if any(w in text for w in ["thread", "lock", "concurrency"]):
        return "Follow-up: what shared state needed synchronization, and how did you test races?"
    if original.key_aspects:
        return f"Follow-up: go one level deeper on '{original.key_aspects[0]}' with a concrete example."
    return None


def start_interview_session(
    target_role: str,
    interview_type: str,
    difficulty: str,
    db: Optional[Session] = None,
    user_id: Optional[int] = None,
    mode: str = "text",
    preferred_language: Optional[str] = None,
    duration_minutes: Optional[int] = None,
) -> InterviewStartResponse:
    exclude = _recent_question_ids(db, user_id) if db is not None and user_id else set()
    questions = _pick_questions(interview_type, difficulty, 4, exclude)
    session_token = secrets.token_hex(8)

    if db is not None and user_id:
        record = InterviewSession(
            user_id=user_id,
            session_token=session_token,
            target_role=target_role,
            interview_type=interview_type,
            difficulty=difficulty,
            mode=mode or "text",
            preferred_language=preferred_language,
            duration_minutes=duration_minutes or len(questions) * 5,
            status="in_progress",
            questions_and_answers=[
                {
                    "question_id": q.id,
                    "question": q.question,
                    "category": q.category,
                    "key_aspects": q.key_aspects,
                    "answer_text": "",
                    "skipped": False,
                }
                for q in questions
            ],
            rubric_scores={},
            feedback={},
            time_taken_seconds=0,
            created_at=datetime.utcnow(),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        numeric_id = record.id
    else:
        numeric_id = None

    return InterviewStartResponse(
        session_id=str(numeric_id or session_token),
        target_role=target_role,
        interview_type=interview_type,
        difficulty=difficulty,
        questions=questions,
        time_limit_minutes=duration_minutes or len(questions) * 5,
        disclaimer=INTERVIEW_DISCLAIMER,
    )


def score_answer(question: str, answer_text: str, key_aspects: List[str]) -> Dict[str, float]:
    text = f" {(answer_text or '').strip().lower()} "
    words = [w for w in text.split() if w]
    word_count = len(words)
    if word_count >= 80:
        completeness = 90.0
    elif word_count >= 50:
        completeness = 75.0
    elif word_count >= 25:
        completeness = 55.0
    elif word_count >= 8:
        completeness = 40.0
    else:
        completeness = 20.0

    structure_tokens = ["first", "second", "situation", "task", "action", "result", "because", "therefore", "for example"]
    structure = 85.0 if any(tok in text for tok in structure_tokens) else 58.0
    avg_len = len(text) / max(word_count, 1)
    clarity = 82.0 if word_count >= 25 and avg_len < 12 else 62.0
    matched = [k for k in (key_aspects or []) if k.lower() in text]
    generic_tech = ["complexity", "tradeoff", "database", "api", "test", "index", "scale", "user"]
    matched += [k for k in generic_tech if k in text and k not in matched]
    approach = min(95.0, 48.0 + 9 * len(matched))
    correctness = min(95.0, 50.0 + 8 * len(matched) + (15 if word_count >= 50 else 0))
    filler_hits = sum(text.count(f) for f in FILLERS)
    filler_freq = filler_hits / max(word_count, 1)
    communication = max(35.0, 88.0 - filler_hits * 6)
    if word_count < 12:
        communication = min(communication, 45.0)
    conciseness = 80.0 if 40 <= word_count <= 180 else (60.0 if word_count < 40 else 70.0)
    examples = 80.0 if any(w in text for w in ["example", "project", "when i", "we built"]) else 55.0
    professional = 78.0 if not any(w in text for w in ["gonna", "yeah nah", "idk"]) else 60.0
    relevance = min(95.0, 50.0 + 12 * len(matched) + (10 if word_count >= 20 else 0))
    return {
        "correctness": round(correctness, 1),
        "clarity": round(clarity, 1),
        "completeness": round(completeness, 1),
        "approach": round(approach, 1),
        "structure": round(structure, 1),
        "communication": round(communication, 1),
        "relevance": round(relevance, 1),
        "conciseness": round(conciseness, 1),
        "examples": round(examples, 1),
        "professional_wording": round(professional, 1),
        "filler_rate": round(filler_freq, 3),
        "word_count": word_count,
    }


def evaluate_interview_rubric(req: InterviewSubmitRequest, user_id: int, db: Session) -> InterviewSubmitResponse:
    answers = req.answers
    total = max(len(answers), 1)
    buckets = {k: 0.0 for k in ["correctness", "clarity", "completeness", "approach", "structure", "communication"]}
    comm_detail = {k: 0.0 for k in ["relevance", "clarity", "structure", "completeness", "conciseness", "examples", "professional_wording"]}
    strengths, improvements, missing = [], [], []
    per_question = []

    for ans in answers:
        aspects = []
        for group in QUESTION_BANK.values():
            for q in group:
                if q.id == ans.question_id:
                    aspects = q.key_aspects
        scores = score_answer(ans.question, ans.answer_text, aspects)
        for k in buckets:
            buckets[k] += scores[k]
        for k in comm_detail:
            comm_detail[k] += scores[k]
        follow = _follow_up(ans.answer_text, InterviewQuestion(id=ans.question_id, question=ans.question, category="", key_aspects=aspects))
        improved = (
            "State the approach, mention constraints, give one example, then close with complexity or a measurable result."
        )
        per_question.append(
            {
                "question_id": ans.question_id,
                "question": ans.question,
                "answer_text": ans.answer_text,
                "scores": scores,
                "follow_up": follow,
                "improved_example": improved,
            }
        )
        if scores["correctness"] >= 75:
            strengths.append(f"Solid coverage on question {ans.question_id}.")
        if scores["completeness"] < 55:
            improvements.append(f"Question {ans.question_id} needs a fuller explanation with an example.")
        if scores["approach"] < 60:
            missing.append(f"Missing technical markers on question {ans.question_id}.")

    avg = {k: round(v / total, 1) for k, v in buckets.items()}
    comm_avg = {k: round(v / total, 1) for k, v in comm_detail.items()}
    communication_score = round(sum(comm_avg.values()) / max(len(comm_avg), 1), 1)
    technical_score = round((avg["correctness"] + avg["approach"]) / 2, 1)
    composite = round(
        avg["correctness"] * 0.28
        + avg["clarity"] * 0.12
        + avg["completeness"] * 0.12
        + avg["approach"] * 0.18
        + avg["structure"] * 0.12
        + communication_score * 0.18,
        1,
    )
    if not strengths:
        strengths = ["You completed the practice session and answered in your own words."]
    if not improvements:
        improvements = ["Add quantitative outcomes and name specific tools you used."]

    is_technical = normalize_type(req.interview_type) not in {"hr", "behavioral"}
    youtube = search_skill_videos("interview preparation" if not is_technical else req.interview_type, "Beginner", 3)

    # Scoring above is always the text heuristic in score_answer(); no LLM is called on this path,
    # so never report "ai_evaluated" merely because an API key is configured.
    llm_status = "heuristic_rubric_fallback"
    rubric_obj = RubricBreakdown(
        correctness=avg["correctness"],
        clarity=avg["clarity"],
        completeness=avg["completeness"],
        approach=avg["approach"],
        structure=avg["structure"],
        communication=communication_score,
        total_percentage=composite,
    )
    feedback_obj = InterviewFeedback(
        strengths=strengths[:4],
        areas_for_improvement=improvements[:4],
        recommendations=[
            "Use STAR for behavioral answers.",
            "Name complexity, constraints, and tests in technical answers.",
            f"Practice next at {'Advanced' if composite >= 75 else 'Intermediate'} difficulty.",
        ],
        llm_status=llm_status,
    )

    session_record = None
    if getattr(req, "session_id", None):
        try:
            sid = int(req.session_id)
            session_record = (
                db.query(InterviewSession)
                .filter(InterviewSession.id == sid, InterviewSession.user_id == user_id)
                .first()
            )
        except (TypeError, ValueError):
            session_record = (
                db.query(InterviewSession)
                .filter(InterviewSession.session_token == str(req.session_id), InterviewSession.user_id == user_id)
                .first()
            )

    extra_feedback = {
        **feedback_obj.model_dump(),
        "missing_concepts": missing[:5],
        "question_feedback": per_question,
        "suggested_youtube": youtube,
        "practice_questions": [q.question for q in _pick_questions(req.interview_type, "Intermediate", 3, set())],
        "next_level": "Advanced" if composite >= 75 else "Keep practicing at the current level, then increase difficulty.",
        "youtube_search": youtube_search_url(f"{req.interview_type} interview questions"),
    }

    if session_record:
        session_record.questions_and_answers = [a.model_dump() for a in req.answers]
        session_record.rubric_scores = {**rubric_obj.model_dump(), "technical_score": technical_score}
        session_record.communication_scores = comm_avg
        session_record.feedback = extra_feedback
        session_record.time_taken_seconds = req.time_taken_seconds
        session_record.status = "completed"
    else:
        session_record = InterviewSession(
            user_id=user_id,
            target_role=req.target_role,
            interview_type=req.interview_type,
            difficulty=req.difficulty,
            mode=getattr(req, "mode", None) or "text",
            status="completed",
            questions_and_answers=[a.model_dump() for a in req.answers],
            rubric_scores={**rubric_obj.model_dump(), "technical_score": technical_score},
            communication_scores=comm_avg,
            feedback=extra_feedback,
            time_taken_seconds=req.time_taken_seconds,
            created_at=datetime.utcnow(),
        )
        db.add(session_record)

    db.flush()
    award_xp_once(db, user_id, "interview_practice", f"interview_session_{session_record.id}", 75)
    db.commit()
    db.refresh(session_record)

    return InterviewSubmitResponse(
        id=session_record.id,
        target_role=req.target_role,
        interview_type=req.interview_type,
        difficulty=req.difficulty,
        time_taken_seconds=req.time_taken_seconds,
        rubric_scores=rubric_obj,
        feedback=feedback_obj,
        disclaimer=INTERVIEW_DISCLAIMER,
        created_at=session_record.created_at,
    )
