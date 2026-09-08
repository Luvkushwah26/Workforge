from fastapi import HTTPException
from sqlalchemy import select, text

from app.auth.permissions import effective_permissions, ensure_permission
from app.models.category import Category
from app.models.customers import Client
from app.models.project import Project
from app.models.task import Task, TaskStatus
from app.models.task_v2 import TaskDependency
from app.models.user import User
from app.services.events import activity, notify


def validate_references(db, rows):
    """Validate the whole batch before writing; report zero-based row/field locations."""
    errors = []
    for field, model in (("project_id", Project), ("category_id", Category), ("assigned_to", User), ("client_id", Client)):
        ids = {row.get(field) for row in rows if row.get(field) is not None}
        query = select(model.id).where(model.id.in_(ids))
        if model is User:
            query = query.where(User.is_active == 1)
        if model is Client:
            query = query.where(Client.status != "archived")
        valid = set(db.scalars(query).all()) if ids else set()
        for index, row in enumerate(rows):
            if row.get(field) is not None and row[field] not in valid:
                errors.append({"loc": ["body", "tasks", index, field], "msg": "Referenced record does not exist or is inactive", "type": "value_error"})
    if errors:
        raise HTTPException(422, errors)


def check_edit(db, user, task, action="edit"):
    ensure_permission(db, user, f"tasks.{action}")
    privileged = "tasks.manage" in effective_permissions(db, user)
    allowed = task.created_by == user.id or (action == "edit" and task.assigned_to == user.id)
    if not privileged and not allowed:
        raise HTTPException(403, f"You cannot {action} this task")


def record_task(db, user, task, action, changed=None):
    event = activity(db, user, "task", task.id, action, title=task.title,
                     status=task.status, changed=changed or {})
    if task.assigned_to and (action == "created" or "assigned_to" in (changed or {})):
        notify(db, task.assigned_to, "task.assignment", "Task assigned", task.title,
               "task", task.id, f"task.assignment:{event.id}")


def create_many(db, user, rows):
    ensure_permission(db, user, "tasks.create")
    validate_references(db, rows)
    if any(row.get("assigned_to") for row in rows):
        ensure_permission(db, user, "tasks.assign")
    if any(row.get("client_id") for row in rows):
        ensure_permission(db, user, "clients.view")
    tasks = []
    for row in rows:
        task = Task(**row, created_by=user.id)
        db.add(task)
        db.flush()
        record_task(db, user, task, "created")
        tasks.append(task)
    return tasks


def update_one(db, user, task, changes):
    if "status" in changes:
        db.execute(text("SELECT pg_advisory_xact_lock(82002001)"))
        db.refresh(task)
    check_edit(db, user, task)
    validate_references(db, [changes])
    changed = {key: value for key, value in changes.items() if getattr(task, key) != value}
    if "assigned_to" in changed:
        ensure_permission(db, user, "tasks.assign")
    if "client_id" in changed:
        ensure_permission(db, user, "clients.view")
    if changes.get("status") == TaskStatus.done:
        blocked = db.scalar(select(Task.id).join(TaskDependency, TaskDependency.depends_on_id == Task.id).where(
            TaskDependency.task_id == task.id, Task.status != TaskStatus.done).limit(1))
        if blocked:
            raise HTTPException(409, "Complete dependency tasks before marking this task done")
    for key, value in changes.items():
        setattr(task, key, value)
    if changed:
        record_task(db, user, task, "updated", changed)
    return task
