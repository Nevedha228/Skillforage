from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database.database import Base

class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token = Column(String(64), nullable=True, index=True)
    target_role = Column(String(50), nullable=False)
    interview_type = Column(String(50), nullable=False)  # technical, behavioral, sql, programming, project, hr
    difficulty = Column(String(50), nullable=False)
    mode = Column(String(20), default="text", nullable=True)
    preferred_language = Column(String(40), nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    status = Column(String(30), default="in_progress", nullable=True)
    questions_and_answers = Column(JSON, nullable=False, default=list)
    rubric_scores = Column(JSON, nullable=False, default=dict)
    communication_scores = Column(JSON, nullable=True)
    feedback = Column(JSON, nullable=False, default=dict)
    time_taken_seconds = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="interviews")
