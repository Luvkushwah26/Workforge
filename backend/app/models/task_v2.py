from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint, func

from app.database import Base


class ChecklistItem(Base):
    __tablename__ = "task_checklist_items"
    id = Column(Integer, primary_key=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(300), nullable=False)
    completed = Column(Boolean, nullable=False, default=False)
    position = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class TaskDependency(Base):
    __tablename__ = "task_dependencies"
    __table_args__ = (CheckConstraint("task_id <> depends_on_id", name="ck_task_dependency_not_self"),)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    depends_on_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True, index=True)


class TaskWatcher(Base):
    __tablename__ = "task_watchers"
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class Tag(Base):
    __tablename__ = "task_tags"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, unique=True)


class TaskTag(Base):
    __tablename__ = "task_tag_links"
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("task_tags.id", ondelete="CASCADE"), primary_key=True)


class TaskTemplate(Base):
    __tablename__ = "task_templates"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False, unique=True)
    tasks = Column(JSON, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SavedTaskFilter(Base):
    __tablename__ = "saved_task_filters"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_saved_task_filter_name"),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    filters = Column(JSON, nullable=False)


class TaskRecurrence(Base):
    __tablename__ = "task_recurrences"
    id = Column(Integer, primary_key=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, unique=True)
    frequency = Column(String(12), nullable=False)
    interval = Column(Integer, nullable=False, default=1)
    next_at = Column(DateTime(timezone=True), nullable=False, index=True)
    enabled = Column(Boolean, nullable=False, default=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    anchor_day = Column(Integer, nullable=False)
    __table_args__ = (CheckConstraint("interval > 0 AND interval <= 365", name="ck_recurrence_interval"),)


class TaskOccurrence(Base):
    __tablename__ = "task_occurrences"
    id = Column(Integer, primary_key=True)
    recurrence_id = Column(Integer, ForeignKey("task_recurrences.id", ondelete="CASCADE"), nullable=False)
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="SET NULL"))
    __table_args__ = (UniqueConstraint("recurrence_id", "scheduled_at", name="uq_task_occurrence"),)
