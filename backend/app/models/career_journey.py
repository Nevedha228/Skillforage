from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database.database import Base


class UserCareerJourney(Base):
    """One durable journey record per user and target role; switching roles never erases prior journeys."""
    __tablename__ = "user_career_journeys"
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_user_career_journey_role"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role_id = Column(String(100), nullable=False, index=True)
    role_title = Column(String(150), nullable=False)
    first_selected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_selected_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    readiness_snapshot = Column(Float, default=0.0, nullable=False)
    xp_snapshot = Column(Integer, default=0, nullable=False)
    user = relationship("User")
