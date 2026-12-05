import secrets
import time
from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.core.deps import get_current_user
from app.models import User, RecruiterSession
from app.schemas.recruiter import (
    RecruiterStartRequest,
    RecruiterMessageRequest,
    RecruiterMessageResponse,
    RecruiterSessionResponse,
    RecruiterSessionListItem,
    CandidateContextPreviewResponse,
    AddGapToRoadmapRequest,
    AddGapToRoadmapResponse,
)
from app.services.recruiter_service import (
    RECRUITER_DISCLAIMER,
    gather_candidate_context,
    get_initial_recruiter_message,
    evaluate_candidate_answer,
    generate_curated_next_question,
    call_live_llm_if_available,
    generate_session_report,
    add_skill_gap_to_roadmap,
)

router = APIRouter(prefix="/recruiter", tags=["AI Recruiter"])


@router.get("/context-preview", response_model=CandidateContextPreviewResponse)
def get_candidate_context_preview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns candidate context data from resume, assessments, and projects for pre-interview review."""
    ctx = gather_candidate_context(
        current_user.id,
        db,
        {"use_resume": True, "use_assessments": True, "use_projects": True, "use_career_goal": True}
    )
    return CandidateContextPreviewResponse(
        has_resume=bool(ctx.get("resume_skills") or ctx.get("resume_projects")),
        resume_skills=ctx.get("resume_skills", []),
        resume_projects=ctx.get("resume_projects", []),
        resume_education=ctx.get("resume_education"),
        target_role=ctx.get("target_role"),
        degree=current_user.degree,
        year=current_user.year,
        branch=current_user.branch,
        assessment_highlights=ctx.get("assessment_highlights", []),
        user_projects=ctx.get("user_projects", []),
    )


@router.post("/sessions", response_model=RecruiterSessionResponse)
def create_recruiter_session(
    req: RecruiterStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Creates a new AI recruiter session, initializes candidate context, and posts the opening recruiter greeting."""
    context_opts = req.context_options.dict() if req.context_options else {
        "use_resume": True, "use_assessments": True, "use_projects": True, "use_career_goal": True
    }
    candidate_ctx = gather_candidate_context(current_user.id, db, context_opts)

    session_token = f"sf-rec-{secrets.token_hex(12)}"
    role = (req.target_role or candidate_ctx.get("target_role") or "Software Engineer").strip()
    mode = (req.mode or "hr").strip().lower()

    # Create the opening recruiter welcome and question
    welcome_text = get_initial_recruiter_message(mode, role, candidate_ctx, req.job_description)

    initial_messages = [
        {
            "id": f"msg-{int(time.time() * 1000)}-0",
            "sender": "recruiter",
            "text": welcome_text,
            "timestamp": datetime.utcnow().isoformat(),
            "turn_number": 0,
            "evaluation": None,
        }
    ]

    record = RecruiterSession(
        user_id=current_user.id,
        session_id=session_token,
        mode=mode,
        target_role=role,
        difficulty=req.difficulty or "Intermediate",
        job_description=req.job_description,
        status="in_progress",
        context_options=context_opts,
        candidate_context=candidate_ctx,
        messages=initial_messages,
        current_turn=0,
        max_turns=6,
        ai_provider="curated_recruiter_engine",
        communication_score=0.0,
        technical_score=0.0,
        overall_score=0.0,
        report={},
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return _format_session_response(record)


@router.post("/sessions/{session_id}/messages", response_model=RecruiterMessageResponse)
def post_candidate_message(
    session_id: str,
    req: RecruiterMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Processes candidate's message, evaluates communication/technical quality, and returns the recruiter's next response."""
    session_record = db.query(RecruiterSession).filter(
        RecruiterSession.session_id == session_id,
        RecruiterSession.user_id == current_user.id
    ).first()

    if not session_record:
        # Also check by numeric id if passed
        if session_id.isdigit():
            session_record = db.query(RecruiterSession).filter(
                RecruiterSession.id == int(session_id),
                RecruiterSession.user_id == current_user.id
            ).first()

    if not session_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recruiter session not found or access denied."
        )

    if session_record.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This interview session has already ended. Please view the report or start a new session."
        )

    # 1. Micro-evaluate candidate's answer
    turn = session_record.current_turn + 1
    eval_result = evaluate_candidate_answer(
        answer=req.message,
        question=session_record.messages[-1]["text"] if session_record.messages else "",
        mode=session_record.mode,
        target_role=session_record.target_role,
        turn=turn
    )

    # 2. Append candidate message to history
    candidate_msg = {
        "id": f"msg-{int(time.time() * 1000)}-c",
        "sender": "candidate",
        "text": req.message.strip(),
        "timestamp": datetime.utcnow().isoformat(),
        "turn_number": turn,
        "evaluation": eval_result,
        "is_audio": bool(req.is_audio),
    }
    messages = list(session_record.messages or [])
    messages.append(candidate_msg)
    session_record.current_turn = turn

    # 3. Check if interview should conclude
    is_last_turn = turn >= session_record.max_turns
    provider_used = "curated_recruiter_engine"

    if is_last_turn:
        # Wrap up message
        closing_text = (
            f"Thank you for sharing your experience! That concludes our interview practice session for {session_record.target_role}. "
            f"I have analyzed your responses, communication style, and technical depth. "
            f"Click 'View Full Recruiter Report' below to explore your comprehensive score breakdown, demonstrated strengths, growth areas, and personalized SkillForage learning recommendations!"
        )
        recruiter_text = closing_text
        session_record.status = "completed"
    else:
        # 4. Generate next question (try live LLM first, fallback to stateful curated engine)
        llm_response = call_live_llm_if_available(session_record, req.message, eval_result)
        if llm_response:
            recruiter_text, provider_used = llm_response
        else:
            recruiter_text, topic_tag = generate_curated_next_question(session_record, req.message, eval_result)
            provider_used = "curated_recruiter_engine"

    session_record.ai_provider = provider_used

    # 5. Append recruiter message to history
    recruiter_msg_id = f"msg-{int(time.time() * 1000)}-r"
    recruiter_msg = {
        "id": recruiter_msg_id,
        "sender": "recruiter",
        "text": recruiter_text,
        "timestamp": datetime.utcnow().isoformat(),
        "turn_number": turn,
        "evaluation": None,
    }
    messages.append(recruiter_msg)
    session_record.messages = messages

    # If completed, generate final report right away
    if is_last_turn:
        report = generate_session_report(session_record, db)
        session_record.report = report
        session_record.communication_score = report.get("communication_score", 0.0)
        session_record.technical_score = report.get("technical_score", 0.0)
        session_record.overall_score = report.get("overall_readiness_score", 0.0)

    db.commit()
    db.refresh(session_record)

    progress_percent = int((min(turn, session_record.max_turns) / session_record.max_turns) * 100)

    return RecruiterMessageResponse(
        session_id=session_record.session_id,
        message_id=recruiter_msg_id,
        sender="recruiter",
        text=recruiter_text,
        timestamp=recruiter_msg["timestamp"],
        current_turn=turn,
        max_turns=session_record.max_turns,
        progress_percent=progress_percent,
        session_status=session_record.status,
        evaluation=eval_result,
        ai_provider=provider_used,
        disclaimer=RECRUITER_DISCLAIMER,
    )


@router.get("/sessions", response_model=List[RecruiterSessionListItem])
def list_recruiter_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists all previous recruiter interview sessions for the authenticated user."""
    sessions = db.query(RecruiterSession).filter(
        RecruiterSession.user_id == current_user.id
    ).order_by(RecruiterSession.created_at.desc()).all()

    return [
        RecruiterSessionListItem(
            id=s.id,
            session_id=s.session_id,
            mode=s.mode,
            target_role=s.target_role,
            difficulty=s.difficulty,
            status=s.status,
            message_count=len(s.messages or []),
            communication_score=s.communication_score,
            technical_score=s.technical_score,
            overall_score=s.overall_score,
            created_at=s.created_at.isoformat(),
        )
        for s in sessions
    ]


@router.get("/sessions/{session_id}", response_model=RecruiterSessionResponse)
def get_recruiter_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves full conversation history, status, and report for a specific session."""
    session_record = db.query(RecruiterSession).filter(
        RecruiterSession.session_id == session_id,
        RecruiterSession.user_id == current_user.id
    ).first()

    if not session_record and session_id.isdigit():
        session_record = db.query(RecruiterSession).filter(
            RecruiterSession.id == int(session_id),
            RecruiterSession.user_id == current_user.id
        ).first()

    if not session_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recruiter session not found."
        )

    return _format_session_response(session_record)


@router.post("/sessions/{session_id}/end", response_model=RecruiterSessionResponse)
def end_recruiter_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Concludes the interview session early, evaluates all answers, and generates the final structured report."""
    session_record = db.query(RecruiterSession).filter(
        RecruiterSession.session_id == session_id,
        RecruiterSession.user_id == current_user.id
    ).first()

    if not session_record and session_id.isdigit():
        session_record = db.query(RecruiterSession).filter(
            RecruiterSession.id == int(session_id),
            RecruiterSession.user_id == current_user.id
        ).first()

    if not session_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recruiter session not found."
        )

    session_record.status = "completed"
    report = generate_session_report(session_record, db)
    session_record.report = report
    session_record.communication_score = report.get("communication_score", 0.0)
    session_record.technical_score = report.get("technical_score", 0.0)
    session_record.overall_score = report.get("overall_readiness_score", 0.0)

    db.commit()
    db.refresh(session_record)

    return _format_session_response(session_record)


@router.delete("/sessions/{session_id}")
def delete_recruiter_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a recruiter session for user data privacy control."""
    session_record = db.query(RecruiterSession).filter(
        RecruiterSession.session_id == session_id,
        RecruiterSession.user_id == current_user.id
    ).first()

    if not session_record and session_id.isdigit():
        session_record = db.query(RecruiterSession).filter(
            RecruiterSession.id == int(session_id),
            RecruiterSession.user_id == current_user.id
        ).first()

    if not session_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recruiter session not found."
        )

    db.delete(session_record)
    db.commit()
    return {"success": True, "message": "Recruiter session deleted successfully."}


@router.post("/sessions/{session_id}/add-roadmap-gap", response_model=AddGapToRoadmapResponse)
def add_gap_to_user_roadmap(
    session_id: str,
    req: AddGapToRoadmapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Connects identified interview gap directly to the student's active roadmap."""
    success, msg = add_skill_gap_to_roadmap(current_user.id, req.skill_name, db)
    return AddGapToRoadmapResponse(
        success=success,
        message=msg,
        skill_name=req.skill_name
    )


def _format_session_response(session: RecruiterSession) -> RecruiterSessionResponse:
    return RecruiterSessionResponse(
        id=session.id,
        session_id=session.session_id,
        mode=session.mode,
        target_role=session.target_role,
        difficulty=session.difficulty,
        job_description=session.job_description,
        status=session.status,
        context_options=session.context_options or {},
        candidate_context=session.candidate_context or {},
        messages=session.messages or [],
        current_turn=session.current_turn,
        max_turns=session.max_turns,
        ai_provider=session.ai_provider,
        communication_score=session.communication_score,
        technical_score=session.technical_score,
        overall_score=session.overall_score,
        report=session.report or {},
        created_at=session.created_at.isoformat(),
        updated_at=session.updated_at.isoformat(),
        disclaimer=RECRUITER_DISCLAIMER,
    )
