"""
Import every model here so a single `import app.models` registers all
tables on Base.metadata. main.py relies on this for create_all().
"""
from app.models.attachment import Attachment
from app.models.category import Category
from app.models.comment import Comment
from app.models.project import Project
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User, UserRole

__all__ = [
    "User",
    "UserRole",
    "Project",
    "Category",
    "Task",
    "TaskStatus",
    "TaskPriority",
    "Comment",
    "Attachment",
]
