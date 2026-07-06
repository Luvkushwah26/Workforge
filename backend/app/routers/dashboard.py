from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import and_, nullslast
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.schemas.dashboard import DashboardResponse, DashboardStats, RecentActivityItem

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    now = datetime.now(timezone.utc)
    my_tasks_query = db.query(Task).filter(Task.assigned_to == current_user.id)

    my_tasks_count = my_tasks_query.count()
    pending_count = my_tasks_query.filter(Task.status != TaskStatus.done).count()
    completed_count = my_tasks_query.filter(Task.status == TaskStatus.done).count()
    overdue_count = my_tasks_query.filter(
        and_(Task.deadline.isnot(None), Task.deadline < now, Task.status != TaskStatus.done)
    ).count()

    my_open_tasks = (
        my_tasks_query.filter(Task.status != TaskStatus.done)
        .order_by(nullslast(Task.deadline.asc()))
        .limit(10)
        .all()
    )

    recent_activity = (
        db.query(Task).order_by(Task.updated_at.desc()).limit(10).all()
    )

    return DashboardResponse(
        stats=DashboardStats(
            my_tasks=my_tasks_count,
            pending_tasks=pending_count,
            completed_tasks=completed_count,
            overdue_tasks=overdue_count,
        ),
        my_open_tasks=my_open_tasks,
        recent_activity=[
            RecentActivityItem(
                id=t.id,
                title=t.title,
                status=t.status.value,
                updated_at=t.updated_at.isoformat(),
            )
            for t in recent_activity
        ],
    )
