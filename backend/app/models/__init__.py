"""
Import every model here so a single `import app.models` registers all
tables on Base.metadata. Alembic uses these definitions for drift checks.
"""
from app.models.attachment import Attachment
from app.models.category import Category
from app.models.comment import Comment
from app.models.project import Project
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User, UserRole
from app.models import platform  # noqa: F401
from app.models import task_v2  # noqa: F401
from app.models import customers  # noqa: F401
from app.models import support, documents  # noqa: F401
from app.models import finance  # noqa: F401
from app.models import team, resources  # noqa: F401
from app.models import operations  # noqa: F401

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
