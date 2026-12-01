import calendar
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from fastapi import HTTPException
from app.services.events import activity

from app.auth.permissions import effective_permissions
from app.models.task import Task
from app.models.task_v2 import TaskOccurrence, TaskRecurrence
from app.models.user import User
from app.schemas.task import TaskCreate
from app.services.tasks import create_many


def next_occurrence(current, frequency, interval, anchor_day):
    if frequency == "monthly":
        month_index = current.year * 12 + current.month - 1 + interval
        year, month = divmod(month_index, 12)
        return current.replace(year=year, month=month + 1, day=min(anchor_day, calendar.monthrange(year, month + 1)[1]))
    return current + timedelta(days=interval * (7 if frequency == "weekly" else 1))


def generate_due_tasks(db, now=None):
    """One occurrence per due rule per run; locked and unique across concurrent workers."""
    now = now or datetime.now(timezone.utc)
    rules = db.scalars(select(TaskRecurrence).where(TaskRecurrence.enabled.is_(True), TaskRecurrence.next_at <= now)
                       .order_by(TaskRecurrence.next_at).limit(100).with_for_update(skip_locked=True)).all()
    count = 0
    for rule in rules:
        owner = db.get(User, rule.created_by)
        task = db.get(Task, rule.task_id)
        if not owner or not owner.is_active or "tasks.create" not in effective_permissions(db, owner):
            rule.enabled = False
            continue
        created = False
        try:
            # A stale/invalid source rule must not roll back unrelated operational reminders.
            with db.begin_nested():
                exists = db.scalar(select(TaskOccurrence.id).where(TaskOccurrence.recurrence_id == rule.id, TaskOccurrence.scheduled_at == rule.next_at))
                if not exists:
                    fields = {field: getattr(task, field) for field in TaskCreate.model_fields}
                    fields.update(status="todo", deadline=rule.next_at)
                    generated = create_many(db, owner, [fields])[0]
                    db.add(TaskOccurrence(recurrence_id=rule.id, scheduled_at=rule.next_at, task_id=generated.id))
                    created = True
                rule.next_at = next_occurrence(rule.next_at, rule.frequency, rule.interval, rule.anchor_day)
        except (HTTPException, ValueError, OverflowError) as failure:
            rule.enabled = False
            activity(db, owner, "task", task.id, "recurrence.paused", recurrence_id=rule.id, reason_code=type(failure).__name__)
        else:
            count += int(created)
    return count
