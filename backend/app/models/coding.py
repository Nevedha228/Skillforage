from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, JSON, Text, UniqueConstraint, Float
from sqlalchemy.orm import relationship
from app.database.database import Base


class CodingProblem(Base):
    __tablename__ = "coding_problems"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    difficulty = Column(String(40), nullable=False, index=True)
    topic = Column(String(100), nullable=False, index=True)
    tags = Column(JSON, nullable=False, default=list)
    statement = Column(Text, nullable=False)
    input_format = Column(Text, nullable=False, default="")
    output_format = Column(Text, nullable=False, default="")
    constraints_text = Column(Text, nullable=False, default="")
    sample_io = Column(JSON, nullable=False, default=list)
    explanation = Column(Text, nullable=False, default="")
    hints = Column(JSON, nullable=False, default=list)
    solution_explanation = Column(Text, nullable=False, default="")
    starter_code = Column(JSON, nullable=False, default=dict)
    test_cases = Column(JSON, nullable=False, default=list)
    languages = Column(JSON, nullable=False, default=list)
    xp_reward = Column(Integer, default=10, nullable=False)
    time_limit_seconds = Column(Float, default=2.0, nullable=False)
    memory_limit_kb = Column(Integer, default=128000, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    problem_id = Column(Integer, ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False, index=True)
    language = Column(String(20), nullable=False)
    source_code = Column(Text, nullable=False)
    verdict = Column(String(40), nullable=False)
    passed_count = Column(Integer, default=0, nullable=False)
    total_count = Column(Integer, default=0, nullable=False)
    stdout = Column(Text, nullable=True)
    stderr = Column(Text, nullable=True)
    compile_output = Column(Text, nullable=True)
    execution_time = Column(Float, nullable=True)
    memory_kb = Column(Integer, nullable=True)
    test_results = Column(JSON, nullable=False, default=list)
    is_practice = Column(Boolean, default=False, nullable=False)
    xp_awarded = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User")
    problem = relationship("CodingProblem")


class CodeDraft(Base):
    __tablename__ = "code_drafts"
    __table_args__ = (UniqueConstraint("user_id", "problem_id", "language", name="uq_code_draft"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    problem_id = Column(Integer, ForeignKey("coding_problems.id", ondelete="CASCADE"), nullable=False, index=True)
    language = Column(String(20), nullable=False)
    source_code = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
