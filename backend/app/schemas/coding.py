from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

MAX_SOURCE_CHARS = 80_000


class CodeRunRequest(BaseModel):
    language: str = Field(min_length=1, max_length=20)
    source_code: str = Field(min_length=1, max_length=MAX_SOURCE_CHARS)
    stdin: Optional[str] = Field(default=None, max_length=20_000)  # None => run the visible sample tests


class CodeSubmitRequest(BaseModel):
    language: str = Field(min_length=1, max_length=20)
    source_code: str = Field(min_length=1, max_length=MAX_SOURCE_CHARS)


class DraftRequest(BaseModel):
    language: str = Field(min_length=1, max_length=20)
    source_code: str = Field(max_length=MAX_SOURCE_CHARS)


class ProblemListItem(BaseModel):
    slug: str
    title: str
    difficulty: str
    topic: str
    tags: List[str]
    languages: List[str]
    xp_reward: int
    solved: bool
    attempted: bool


class ProblemListResponse(BaseModel):
    problems: List[ProblemListItem]
    topics: List[str]
    difficulties: List[str]
    difficulty_definitions: Dict[str, str]


class ProblemDetail(BaseModel):
    slug: str
    title: str
    difficulty: str
    topic: str
    tags: List[str]
    statement: str
    input_format: str
    output_format: str
    constraints_text: str
    sample_io: List[Dict[str, Any]]
    hints: List[str]
    languages: List[str]
    starter_code: Dict[str, str]
    drafts: Dict[str, str]
    xp_reward: int
    time_limit_seconds: float
    memory_limit_mb: int
    solved: bool
    solution_explanation: Optional[str] = None  # only revealed once the user has an Accepted submission


class RunResponse(BaseModel):
    mode: str  # "samples" | "custom_input"
    verdict: str
    compile_output: str = ""
    stdout: str = ""
    stderr: str = ""
    exit_code: Optional[int] = None
    time_ms: Optional[int] = None
    passed: Optional[int] = None
    total: Optional[int] = None
    results: List[Dict[str, Any]] = []


class SubmitResponse(BaseModel):
    submission_id: int
    verdict: str
    accepted: bool
    compile_output: str
    passed: int
    total: int
    results: List[Dict[str, Any]]
    max_time_ms: Optional[int]
    xp_awarded: int
    first_solve: bool
    total_user_xp: int
    solution_explanation: Optional[str] = None


class SubmissionItem(BaseModel):
    id: int
    language: str
    verdict: str
    passed_count: int
    total_count: int
    execution_time: Optional[float]
    xp_awarded: int
    created_at: datetime
    source_code: str
    compile_output: Optional[str] = None


class RunnerStatusResponse(BaseModel):
    available: bool
    backend: Optional[str]
    isolation: Optional[str]
    network_isolated: bool
    languages: Dict[str, Dict[str, Any]]
    message: str
