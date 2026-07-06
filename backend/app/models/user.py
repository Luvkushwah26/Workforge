import enum

from sqlalchemy import Column, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class UserRole(str, enum.Enum):
    admin = "admin"
    manager = "manager"
    member = "member"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    username = Column(String(60), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.member)
    profile_picture = Column(String(500), nullable=True)
    is_active = Column(Integer, default=1)  # simple 1/0 flag, keeps SQLite -> Postgres trivial
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Tasks this user created vs. tasks assigned to them are different relationships,
    # so each needs its own foreign_keys hint on the Task side.
    created_tasks = relationship(
        "Task", back_populates="creator", foreign_keys="Task.created_by"
    )
    assigned_tasks = relationship(
        "Task", back_populates="assignee", foreign_keys="Task.assigned_to"
    )
    comments = relationship("Comment", back_populates="author")
    attachments = relationship("Attachment", back_populates="uploader")
