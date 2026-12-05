from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class DashboardStats(BaseModel):
    is_empty_state: bool
    username: str
    year: int
    degree: str
    branch: str
    target_role: Optional[str] = None
    target_role_title: Optional[str] = None

    # Real persisted metrics
    total_assessments_taken: int
    average_assessment_score: float
    total_verified_skills: int
    roadmap_progress_percentage: float
    total_xp: int
    current_streak_days: int
    total_projects_count: int
    interviews_practiced_count: int
    lessons_completed: int = 0
    coding_solved: int = 0
    resume_analyzed: bool = False
    career_readiness: float = 0.0
    continue_items: List[Dict[str, Any]] = []
    recommendations: List[Dict[str, Any]] = []
    feature_catalog: List[Dict[str, Any]] = []
    current_level: int = 1
    level_title: str = "Novice Explorer"

    # Guidance & recommendations
    onboarding_checklist: List[Dict[str, Any]]
    suggested_next_action: Dict[str, str]
    recent_activities: List[Dict[str, Any]]
