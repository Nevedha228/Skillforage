from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class RecruiterContextOptions(BaseModel):
    use_resume: bool = True
    use_assessments: bool = True
    use_projects: bool = True
    use_career_goal: bool = True

class RecruiterStartRequest(BaseModel):
    mode: str = Field(default="hr", description="hr, technical, project, resume, job_specific, screening")
    target_role: Optional[str] = "Software Engineer"
    difficulty: Optional[str] = "Intermediate"
    job_description: Optional[str] = None
    context_options: Optional[RecruiterContextOptions] = None

class RecruiterMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    is_audio: Optional[bool] = False

class MicroEvaluation(BaseModel):
    communication_score: float = 0.0
    technical_score: Optional[float] = None
    what_went_well: str = ""
    missing_aspects: str = ""
    improvement_tip: str = ""
    sample_strong_response: Optional[str] = None
    identified_skills: List[str] = []

class RecruiterMessageResponse(BaseModel):
    session_id: str
    message_id: str
    sender: str = "recruiter"
    text: str
    timestamp: str
    current_turn: int
    max_turns: int
    progress_percent: int
    session_status: str  # in_progress, completed
    evaluation: Optional[Dict[str, Any]] = None
    ai_provider: str = "curated_recruiter_engine"
    disclaimer: str

class RecruiterSessionResponse(BaseModel):
    id: int
    session_id: str
    mode: str
    target_role: str
    difficulty: str
    job_description: Optional[str] = None
    status: str
    context_options: Dict[str, Any]
    candidate_context: Dict[str, Any]
    messages: List[Dict[str, Any]]
    current_turn: int
    max_turns: int
    ai_provider: str
    communication_score: float
    technical_score: Optional[float]
    overall_score: float
    report: Dict[str, Any]
    created_at: str
    updated_at: str
    disclaimer: str

class RecruiterSessionListItem(BaseModel):
    id: int
    session_id: str
    mode: str
    target_role: str
    difficulty: str
    status: str
    message_count: int
    communication_score: float
    technical_score: Optional[float]
    overall_score: float
    created_at: str

class CandidateContextPreviewResponse(BaseModel):
    has_resume: bool
    resume_skills: List[str]
    resume_projects: List[Dict[str, Any]]
    resume_education: Optional[str]
    target_role: Optional[str]
    degree: Optional[str]
    year: Optional[int]
    branch: Optional[str]
    assessment_highlights: List[Dict[str, Any]]
    user_projects: List[Dict[str, Any]]

class AddGapToRoadmapRequest(BaseModel):
    skill_name: str
    notes: Optional[str] = None

class AddGapToRoadmapResponse(BaseModel):
    success: bool
    message: str
    skill_name: str
