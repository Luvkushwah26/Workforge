from datetime import datetime, timezone
from sqlalchemy import func, select

from app.models.platform import Notification
from app.models.task import Task
from app.models.task_v2 import TaskRecurrence
from app.services.events import notify
from app.services.recurrence import generate_due_tasks


def test_bulk_update_rolls_back_earlier_rows_on_permission_failure(client, db, headers, users, project):
    first = client.post("/tasks/", headers=headers["member"], json={"title": "Member task", "project_id": project.id}).json()
    second = client.post("/tasks/", headers=headers["admin"], json={"title": "Admin task", "project_id": project.id}).json()
    response = client.patch("/tasks/bulk", headers=headers["member"], json={"ids": [first["id"], second["id"]], "priority": "high"})
    assert response.status_code == 403
    db.expire_all()
    assert db.get(Task, first["id"]).priority.value == "medium"


def test_recurrence_worker_is_idempotent_for_same_due_time(client, db, headers, users, project):
    task = client.post("/tasks/", headers=headers["admin"], json={"title": "Recurring", "project_id": project.id}).json()
    due = datetime(2026, 1, 1, 10, tzinfo=timezone.utc)
    db.add(TaskRecurrence(task_id=task["id"], frequency="daily", interval=1, next_at=due, created_by=users["admin"].id, anchor_day=1))
    db.commit()
    assert generate_due_tasks(db, due) == 1
    db.commit()
    assert generate_due_tasks(db, due) == 0
    assert db.scalar(select(func.count(Task.id))) == 2


def test_notification_deduplication_and_ownership(client, db, headers, users):
    for _ in range(2):
        notify(db, users["member"].id, "task.assignment", "Assigned", "Task", "task", 123, "same-event")
    db.commit()
    assert db.scalar(select(func.count(Notification.id))) == 1
    notification_id = db.scalar(select(Notification.id))
    assert client.post(f"/notifications/{notification_id}/read", headers=headers["manager"]).status_code == 404
    assert client.post(f"/notifications/{notification_id}/read", headers=headers["member"]).status_code == 200
