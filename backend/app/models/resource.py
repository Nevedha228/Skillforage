from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database.database import Base


class UserLearningResource(Base):
    __tablename__ = "user_learning_resources"
    __table_args__ = (
        UniqueConstraint("user_id", "resource_key", name="uq_user_learning_resource"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resource_key = Column(String(400), nullable=False)
    skill = Column(String(120), nullable=False, default="")
    title = Column(String(300), nullable=False)
    url = Column(String(800), nullable=False)
    channel = Column(String(200), nullable=True)
    source = Column(String(40), nullable=False, default="youtube")
    is_saved = Column(Boolean, default=False, nullable=False)
    is_completed = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    last_accessed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User")
