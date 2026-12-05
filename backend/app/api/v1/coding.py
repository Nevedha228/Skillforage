"""Coding practice: problems, real sandboxed Run/Submit, drafts and submission history.

Rules enforced here (never delegated to the client):
  * Accepted is only ever returned by the execution backend after every test case passed.
  * XP is awarded once per user+problem, only for an Accepted submission.
  * If no execution backend works, the API answers 503 and records nothing (no fake results).
  * Hidden test inputs/outputs and reference solutions never leave the server.
"""
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.rate_limit import enforce_rate_limit
from app.core.xp import award_xp_once, total_user_xp
from app.database.database import get_db
from app.models import CodeDraft, CodingProblem, CodingSubmission, User
from app.schemas.coding import (
    CodeRunRequest, CodeSubmitRequest, DraftRequest, ProblemDetail, ProblemListItem, ProblemListResponse,
    RunnerStatusResponse, RunResponse, SubmissionItem, SubmitResponse,
)
from app.services import code_execution as ce
from app.services.code_runner import ACCEPTED
from app.services.coding_catalog import DIFFICULTY_DEFINITIONS, DIFFICULTY_ORDER, sync_catalog

router = APIRouter(prefix="/coding", tags=["Coding Practice"])


def _ensure_catalog(db: Session) -> None:
    from app.services.coding_catalog import all_problems
    if db.query(CodingProblem).count() < len(all_problems()):
        sync_catalog(db)


def _get_problem(db: Session, slug: str) -> CodingProblem:
    problem = db.query(CodingProblem).filter(CodingProblem.slug == slug, CodingProblem.is_active == True).first()  # noqa: E712
    if not problem:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Coding problem not found.")
    return problem


def _check_language(problem: CodingProblem, language: str) -> str:
    lang = (language or "").strip().lower()
    if lang not in (problem.languages or []):
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"This problem supports: {', '.join(problem.languages or [])}.")
    return lang


def _solved(db: Session, user_id: int, problem_id: int) -> bool:
    return db.query(CodingSubmission.id).filter(
        CodingSubmission.user_id == user_id, CodingSubmission.problem_id == problem_id,
        CodingSubmission.verdict == ACCEPTED,
    ).first() is not None


def _unavailable(exc: Exception) -> HTTPException:
    if isinstance(exc, ce.RunnerBusy):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    return HTTPException(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        f"Code execution is unavailable: {exc} Nothing was run, so no result or XP was recorded.",
    )


@router.get("/status", response_model=RunnerStatusResponse)
def runner_status(current_user: User = Depends(get_current_user)):
    return ce.status()


@router.get("/problems", response_model=ProblemListResponse)
def list_problems(
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_catalog(db)
    query = db.query(CodingProblem).filter(CodingProblem.is_active == True)  # noqa: E712
    if topic:
        query = query.filter(CodingProblem.topic == topic)
    if difficulty:
        query = query.filter(CodingProblem.difficulty == difficulty)
    problems = query.all()

    rows = db.query(CodingSubmission.problem_id, CodingSubmission.verdict).filter(
        CodingSubmission.user_id == current_user.id).all()
    attempted = {pid for pid, _ in rows}
    solved = {pid for pid, verdict in rows if verdict == ACCEPTED}

    def sort_key(p: CodingProblem):
        order = DIFFICULTY_ORDER.index(p.difficulty) if p.difficulty in DIFFICULTY_ORDER else 99
        return (order, p.id)

    items = [
        ProblemListItem(
            slug=p.slug, title=p.title, difficulty=p.difficulty, topic=p.topic, tags=p.tags or [],
            languages=p.languages or [], xp_reward=p.xp_reward, solved=p.id in solved, attempted=p.id in attempted,
        )
        for p in sorted(problems, key=sort_key)
    ]
    all_topics = sorted({t for (t,) in db.query(CodingProblem.topic).filter(CodingProblem.is_active == True).distinct()})  # noqa: E712
    return ProblemListResponse(problems=items, topics=all_topics, difficulties=DIFFICULTY_ORDER,
                               difficulty_definitions=DIFFICULTY_DEFINITIONS)


@router.get("/problems/{slug}", response_model=ProblemDetail)
def get_problem(slug: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _ensure_catalog(db)
    p = _get_problem(db, slug)
    drafts = {
        d.language: d.source_code
        for d in db.query(CodeDraft).filter(CodeDraft.user_id == current_user.id, CodeDraft.problem_id == p.id).all()
    }
    solved = _solved(db, current_user.id, p.id)
    return ProblemDetail(
        slug=p.slug, title=p.title, difficulty=p.difficulty, topic=p.topic, tags=p.tags or [],
        statement=p.statement, input_format=p.input_format, output_format=p.output_format,
        constraints_text=p.constraints_text, sample_io=p.sample_io or [], hints=p.hints or [],
        languages=p.languages or [], starter_code=p.starter_code or {}, drafts=drafts, xp_reward=p.xp_reward,
        time_limit_seconds=p.time_limit_seconds, memory_limit_mb=max(64, p.memory_limit_kb // 1000), solved=solved,
        solution_explanation=p.solution_explanation if solved else None,
    )


@router.post("/problems/{slug}/run", response_model=RunResponse)
def run_code(slug: str, req: CodeRunRequest, request: Request,
             current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Run against the visible samples (stdin omitted) or once with the caller's own input."""
    p = _get_problem(db, slug)
    lang = _check_language(p, req.language)
    enforce_rate_limit(request, f"code-run:{current_user.id}", max_hits=20, window_seconds=60)
    try:
        if req.stdin is not None:
            out = ce.run_once(lang, req.source_code, req.stdin, p.time_limit_seconds, p.memory_limit_kb)
            return RunResponse(mode="custom_input", **out)
        samples = [
            {"stdin": s.get("input", ""), "expected": s.get("output", ""), "hidden": False}
            for s in (p.sample_io or [])
        ]
        if not samples:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "This problem has no sample cases; provide stdin.")
        out = ce.judge(lang, req.source_code, samples, p.time_limit_seconds, p.memory_limit_kb)
        return RunResponse(mode="samples", verdict=out["verdict"], compile_output=out["compile_output"],
                           passed=out["passed"], total=out["total"], results=out["results"],
                           time_ms=out["max_time_ms"])
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except (ce.RunnerUnavailable, ce.RunnerBusy) as exc:
        raise _unavailable(exc)


@router.post("/problems/{slug}/submit", response_model=SubmitResponse)
def submit_code(slug: str, req: CodeSubmitRequest, request: Request,
                current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _get_problem(db, slug)
    lang = _check_language(p, req.language)
    enforce_rate_limit(request, f"code-submit:{current_user.id}", max_hits=10, window_seconds=60)
    try:
        out = ce.judge(lang, req.source_code, p.test_cases or [], p.time_limit_seconds, p.memory_limit_kb)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except (ce.RunnerUnavailable, ce.RunnerBusy) as exc:
        raise _unavailable(exc)

    accepted = out["verdict"] == ACCEPTED and out["passed"] == out["total"] and out["total"] > 0
    submission = CodingSubmission(
        user_id=current_user.id, problem_id=p.id, language=lang, source_code=req.source_code,
        verdict=out["verdict"], passed_count=out["passed"], total_count=out["total"],
        compile_output=(out["compile_output"] or None),
        execution_time=(out["max_time_ms"] / 1000.0 if out["max_time_ms"] is not None else None),
        test_results=out["results"], is_practice=False, xp_awarded=0,
    )
    db.add(submission)
    db.commit()  # the attempt is always recorded, independent of the XP step below
    db.refresh(submission)

    xp = 0
    if accepted:
        # One payment per user+problem (award_xp_once + unique constraint). XP and the submission's
        # xp_awarded are written in one transaction; if a concurrent duplicate request wins the unique
        # constraint we roll back, retry once, and report 0 XP rather than crash or double-pay.
        for _ in range(2):
            try:
                xp = award_xp_once(db, current_user.id, "coding_problem", f"coding_{p.id}", p.xp_reward)
                submission.xp_awarded = xp
                db.commit()
                break
            except IntegrityError:
                db.rollback()
                xp = 0
        db.refresh(submission)

    return SubmitResponse(
        submission_id=submission.id, verdict=out["verdict"], accepted=accepted,
        compile_output=out["compile_output"], passed=out["passed"], total=out["total"], results=out["results"],
        max_time_ms=out["max_time_ms"], xp_awarded=xp, first_solve=xp > 0,
        total_user_xp=total_user_xp(db, current_user.id),
        solution_explanation=p.solution_explanation if accepted else None,
    )


@router.get("/problems/{slug}/submissions", response_model=List[SubmissionItem])
def submission_history(slug: str, limit: int = Query(20, ge=1, le=100),
                       current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _get_problem(db, slug)
    rows = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == current_user.id, CodingSubmission.problem_id == p.id)
        .order_by(CodingSubmission.id.desc()).limit(limit).all()
    )
    return [
        SubmissionItem(id=r.id, language=r.language, verdict=r.verdict, passed_count=r.passed_count,
                       total_count=r.total_count, execution_time=r.execution_time, xp_awarded=r.xp_awarded,
                       created_at=r.created_at, source_code=r.source_code, compile_output=r.compile_output)
        for r in rows
    ]


@router.put("/problems/{slug}/draft")
def save_draft(slug: str, req: DraftRequest, current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    p = _get_problem(db, slug)
    lang = _check_language(p, req.language)
    draft = db.query(CodeDraft).filter(CodeDraft.user_id == current_user.id, CodeDraft.problem_id == p.id,
                                       CodeDraft.language == lang).first()
    if draft:
        draft.source_code = req.source_code
    else:
        db.add(CodeDraft(user_id=current_user.id, problem_id=p.id, language=lang, source_code=req.source_code))
    try:
        db.commit()
    except IntegrityError:  # concurrent first save of the same draft: the other write wins
        db.rollback()
    return {"saved": True}
