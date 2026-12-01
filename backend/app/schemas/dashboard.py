from typing import List

from pydantic import BaseModel

from app.schemas.task import TaskOut


class DashboardStats(BaseModel):
    my_tasks: int
    pending_tasks: int
    completed_tasks: int
    overdue_tasks: int


class RecentActivityItem(BaseModel):
    id: int
    event_id: int | None = None
    action: str | None = None
    title: str
    status: str
    updated_at: str


class DashboardResponse(BaseModel):
    stats: DashboardStats
    my_open_tasks: List[TaskOut]
    recent_activity: List[RecentActivityItem]
