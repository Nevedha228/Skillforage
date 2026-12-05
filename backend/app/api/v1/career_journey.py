from datetime import datetime
from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.deps import get_current_user
from app.database.database import get_db
from app.models import (
    User, CareerRole, UserCareerJourney, UserAssessment, UserRoadmap,
    UserProject, ProjectTemplate, UserLearningProgress, Lesson,
    InterviewSession, UserXPLog
)
from app.core.xp import total_user_xp
from app.services.rewards_service import LEVELS

router = APIRouter(prefix="/career-journey", tags=["Career Journey & Motivation"])


def _pct(numerator: float, denominator: float) -> float:
    return round(max(0.0, min(100.0, numerator / denominator * 100)), 1) if denominator else 0.0


def build_journey(user: User, db: Session) -> dict[str, Any]:
    role = db.query(CareerRole).filter(CareerRole.id == user.target_role).first() if user.target_role else None
    role_title = role.title if role else (user.target_role or "Choose a target role")
    required = role.required_skills if role and isinstance(role.required_skills, dict) else {}
    required_names = [str(k) for k in required.keys()]
    assessments = db.query(UserAssessment).filter(UserAssessment.user_id == user.id).order_by(UserAssessment.created_at.desc()).all()
    latest_by_skill = {}
    for a in assessments:
        key = a.category.strip().lower()
        if key not in latest_by_skill:
            latest_by_skill[key] = float(a.percentage or 0)
    skill_scores = []
    skill_details = []
    for name in required_names:
        score = latest_by_skill.get(name.strip().lower())
        skill_details.append({"skill": name, "score": score, "has_evidence": score is not None})
        if score is not None:
            skill_scores.append(score)
    # Skill readiness is evidence-only: no assessment means no assumed proficiency.
    skill_readiness = round(sum(skill_scores) / len(required_names), 1) if skill_scores and required_names else 0.0
    assessed_required = len(skill_scores)

    roadmap = db.query(UserRoadmap).filter(
        UserRoadmap.user_id == user.id,
        UserRoadmap.target_role == user.target_role
    ).order_by(UserRoadmap.updated_at.desc()).first() if user.target_role else None
    roadmap_progress = 0.0
    if roadmap:
        all_ids = [str(t.get("id")) for phase in (roadmap.phases or []) for t in phase.get("tasks", []) if t.get("id") is not None]
        done = set(str(x) for x in (roadmap.completed_task_ids or []))
        roadmap_progress = _pct(len(done.intersection(all_ids)), len(all_ids))

    projects = db.query(UserProject).filter(UserProject.user_id == user.id).all()
    relevant_projects = []
    for p in projects:
        template = db.query(ProjectTemplate).filter(ProjectTemplate.id == p.template_id).first() if p.template_id else None
        if template and user.target_role and template.target_role == user.target_role:
            relevant_projects.append(p)
    project_progress = round(sum(float(p.progress_percent or 0) for p in relevant_projects) / len(relevant_projects), 1) if relevant_projects else 0.0

    interviews = db.query(InterviewSession).filter(
        InterviewSession.user_id == user.id,
        InterviewSession.target_role == (user.target_role or "")
    ).all() if user.target_role else []
    completed_interviews = [i for i in interviews if (i.status or "").lower() in {"completed", "submitted", "finished"} or bool(i.feedback)]
    interview_scores = []
    for i in completed_interviews:
        rubric = i.rubric_scores or {}
        if isinstance(rubric.get("total_percentage"), (int, float)):
            interview_scores.append(max(0.0, min(100.0, float(rubric["total_percentage"]))))
        else:
            nums = [float(v) for v in rubric.values() if isinstance(v, (int, float))]
            if nums:
                interview_scores.append(max(0.0, min(100.0, sum(nums) / len(nums))))
            elif i.feedback:
                interview_scores.append(60.0)  # completed interview with feedback is evidence of practice, not a high score claim
    interview_readiness = round(sum(interview_scores) / len(interview_scores), 1) if interview_scores else 0.0

    # Weighted readiness: components with no evidence remain zero, so the score cannot inflate from missing data.
    readiness = round(skill_readiness * .35 + roadmap_progress * .25 + project_progress * .25 + interview_readiness * .15, 1)
    learning_rows = db.query(UserLearningProgress).filter(UserLearningProgress.user_id == user.id).all()
    completed_learning = sum(1 for x in learning_rows if x.is_completed and x.quiz_passed)
    total_learning_catalog = db.query(Lesson).count()
    learning_progress = _pct(completed_learning, total_learning_catalog)

    xp = int(total_user_xp(db, user.id))
    level, low, high, level_title = LEVELS[0]
    for row in LEVELS:
        if xp >= row[1]:
            level, low, high, level_title = row
    level_progress = _pct(xp - low, high - low) if high > low else 100.0

    if not user.target_role:
        next_action = {"title": "Choose your target role", "detail": "Review role responsibilities and confirm the career you want to work toward.", "route": "/careers", "xp": 0}
    elif assessed_required < len(required_names):
        missing = next((x for x in skill_details if not x["has_evidence"]), None)
        next_action = {"title": f"Assess {missing['skill'] if missing else 'a core skill'}", "detail": "Build a baseline with a scored assessment. Your readiness changes only when there is evidence.", "route": "/assessments", "xp": 30}
    elif roadmap_progress < 100:
        next_action = {"title": "Continue your role roadmap", "detail": "Complete the next unlocked topic and its verification step.", "route": "/roadmap", "xp": 40}
    elif project_progress < 100:
        next_action = {"title": "Build a portfolio project", "detail": "Make progress on a project aligned with your selected role.", "route": "/projects", "xp": 100}
    elif interview_readiness < 100:
        next_action = {"title": "Practice a mock interview", "detail": "Practice explaining your decisions and review your feedback.", "route": "/interviews", "xp": 30}
    else:
        next_action = {"title": "Refresh your evidence", "detail": "Revisit assessments and keep your portfolio aligned with the market.", "route": "/market", "xp": 20}

    journey_history = db.query(UserCareerJourney).filter(UserCareerJourney.user_id == user.id).order_by(UserCareerJourney.last_selected_at.desc()).all()
    return {
        "target_role": user.target_role,
        "target_role_title": role_title,
        "has_target_role": bool(user.target_role),
        "readiness_percentage": readiness,
        "components": {
            "skill_readiness": skill_readiness,
            "roadmap_progress": roadmap_progress,
            "project_progress": project_progress,
            "interview_readiness": interview_readiness,
            "learning_progress": learning_progress,
        },
        "weights": {"skills": 35, "roadmap": 25, "projects": 25, "interviews": 15},
        "skill_evidence": skill_details,
        "evidence_counts": {"assessed_required_skills": assessed_required, "required_skills": len(required_names), "completed_lessons": completed_learning, "relevant_projects": len(relevant_projects), "completed_interviews": len(completed_interviews)},
        "xp": xp,
        "level": level,
        "level_title": level_title,
        "level_progress_percentage": level_progress,
        "next_level_xp": high,
        "next_action": next_action,
        "milestones": [
            {"id": "foundation", "title": "Foundation Builder", "complete": assessed_required > 0},
            {"id": "roadmap", "title": "Roadmap Explorer", "complete": bool(roadmap and roadmap_progress >= 25)},
            {"id": "practical", "title": "Project Developer", "complete": bool(relevant_projects and project_progress >= 25)},
            {"id": "interview", "title": "Interview Contender", "complete": bool(completed_interviews)},
            {"id": "readiness", "title": "Career Readiness Champion", "complete": readiness >= 80},
        ],
        "role_history": [{"role_id": j.role_id, "role_title": j.role_title, "last_selected_at": j.last_selected_at.isoformat(), "readiness_snapshot": j.readiness_snapshot, "xp_snapshot": j.xp_snapshot} for j in journey_history],
        "disclaimer": "Career readiness is an internal preparation indicator based on recorded evidence, not a job guarantee. Missing evidence contributes 0 rather than assumed proficiency.",
        "updated_at": datetime.utcnow().isoformat(),
    }


@router.get("")
def get_career_journey(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return build_journey(current_user, db)


@router.get("/missions")
def get_daily_missions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    journey = build_journey(current_user, db)
    action = journey["next_action"]
    return {"date": datetime.utcnow().strftime("%Y-%m-%d"), "missions": [
        {"id": "next_evidence", "title": action["title"], "description": action["detail"], "route": action["route"], "xp_reward": action["xp"], "status": "recommended"},
        {"id": "learn_one", "title": "Complete one learning check", "description": "Finish a lesson and pass its quiz to record verified learning progress.", "route": "/learning", "xp_reward": 35, "status": "recommended"},
        {"id": "practice", "title": "Practice for your target role", "description": f"Use role-aligned practice for {journey['target_role_title']}.", "route": "/coding", "xp_reward": 25, "status": "recommended"},
    ]}
