from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.database.database import Base

class RecruiterSession(Base):
    __tablename__ = "recruiter_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(String(64), unique=True, nullable=False, index=True)
    mode = Column(String(50), nullable=False, default="hr")  # hr, technical, project, resume, job_specific, screening
    target_role = Column(String(100), nullable=False, default="Software Engineer")
    difficulty = Column(String(50), nullable=False, default="Intermediate")  # Beginner, Intermediate, Advanced
    job_description = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="in_progress")  # in_progress, completed, ended
    
    # Candidate context toggles and frozen snapshot
    context_options = Column(JSON, nullable=False, default=dict)
    candidate_context = Column(JSON, nullable=False, default=dict)
    
    # Message conversation history
    # Each item: {"id": str, "sender": "recruiter"|"candidate", "text": str, "timestamp": str, "evaluation": dict, "turn_number": int, "is_audio": bool}
    messages = Column(JSON, nullable=False, default=list)
    
    # Progress tracking
    current_turn = Column(Integer, nullable=False, default=0)
    max_turns = Column(Integer, nullable=False, default=6)
    ai_provider = Column(String(50), nullable=False, default="curated_recruiter_engine")
    
    # Overall evaluations
    communication_score = Column(Float, nullable=False, default=0.0)
    technical_score = Column(Float, nullable=True, default=0.0)
    overall_score = Column(Float, nullable=False, default=0.0)
    
    # Structured end-of-session report
    report = Column(JSON, nullable=False, default=dict)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="recruiter_sessions")
