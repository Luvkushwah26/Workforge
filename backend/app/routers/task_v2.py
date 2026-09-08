from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload

from app.auth.permissions import require_permission
from app.database import get_db
from app.models.task import Task, TaskStatus
from app.models.task_v2 import ChecklistItem, SavedTaskFilter, Tag, TaskDependency, TaskRecurrence, TaskTag, TaskTemplate, TaskWatcher
from app.models.user import User
from app.schemas.task import TaskOut
from app.schemas.task_v2 import BulkAction, BulkTasks, ChecklistUpdate, DependencyInput, FilterInput, RecurrenceInput, TagsInput, TemplateInput
from app.services.events import activity
from app.services.tasks import check_edit, create_many, update_one

router = APIRouter(tags=["tasks-v2"])


def task_or_404(db, task_id):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


@router.post("/tasks/bulk", response_model=list[TaskOut], status_code=201)
def bulk_tasks(payload: BulkTasks, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.create"))):
    tasks = create_many(db, user, [row.model_dump() for row in payload.tasks])
    db.commit()
    return tasks


@router.patch("/tasks/bulk", response_model=list[TaskOut])
def bulk_action(payload: BulkAction, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.edit"))):
    if "status" in payload.model_fields_set:
        db.execute(text("SELECT pg_advisory_xact_lock(82002001)"))
    ids = sorted(set(payload.ids))
    tasks = db.scalars(select(Task).where(Task.id.in_(ids)).order_by(Task.id).with_for_update()).all()
    if len(tasks) != len(ids):
        raise HTTPException(404, "One or more tasks do not exist; no changes saved")
    changes = payload.model_dump(exclude_unset=True, exclude={"ids"})
    for task in tasks:
        update_one(db, user, task, changes)
    db.commit()
    return tasks


@router.get("/task-tags")
def tags(search: str = Query("", max_length=50), db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.view"))):
    return db.scalars(select(Tag).where(Tag.name.ilike(f"%{search}%")).order_by(Tag.name).limit(100)).all()


@router.get("/task-filters")
def filters(db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.view"))):
    return db.scalars(select(SavedTaskFilter).where(SavedTaskFilter.user_id == user.id).order_by(SavedTaskFilter.name).limit(100)).all()


@router.post("/task-filters", status_code=201)
def save_filter(payload: FilterInput, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.view"))):
    row = db.scalar(select(SavedTaskFilter).where(SavedTaskFilter.user_id == user.id, SavedTaskFilter.name == payload.name))
    if not row:
        row = SavedTaskFilter(user_id=user.id, name=payload.name)
        db.add(row)
    row.filters = payload.filters
    db.commit()
    db.refresh(row)
    return row


@router.delete("/task-filters/{filter_id}", status_code=204)
def delete_filter(filter_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.view"))):
    row = db.get(SavedTaskFilter, filter_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Filter not found")
    db.delete(row)
    db.commit()


@router.get("/task-templates")
def templates(db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.view"))):
    return db.scalars(select(TaskTemplate).order_by(TaskTemplate.name).limit(100)).all()


@router.post("/task-templates", status_code=201)
def save_template(payload: TemplateInput, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.create"))):
    if db.scalar(select(TaskTemplate.id).where(TaskTemplate.name == payload.name)):
        raise HTTPException(409, "Template name already exists")
    row = TaskTemplate(name=payload.name, tasks=jsonable_encoder(payload.tasks), created_by=user.id)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/tasks/{task_id}/details")
def details(task_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.view"))):
    task_or_404(db, task_id)
    items = db.scalars(select(ChecklistItem).where(ChecklistItem.task_id == task_id).order_by(ChecklistItem.position)).all()
    return {"checklist": items, "progress": {"completed": sum(i.completed for i in items), "total": len(items)},
            "dependencies": db.scalars(select(Task).join(TaskDependency, TaskDependency.depends_on_id == Task.id).where(TaskDependency.task_id == task_id)).all(),
            "watchers": db.scalars(select(TaskWatcher.user_id).where(TaskWatcher.task_id == task_id)).all(),
            "tags": db.scalars(select(Tag).join(TaskTag).where(TaskTag.task_id == task_id)).all(),
            "recurrence": db.scalar(select(TaskRecurrence).where(TaskRecurrence.task_id == task_id))}


@router.put("/tasks/{task_id}/checklist")
def checklist(task_id: int, payload: ChecklistUpdate, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.edit"))):
    task = db.scalar(select(Task).where(Task.id == task_id).with_for_update())
    if not task:
        raise HTTPException(404, "Task not found")
    check_edit(db, user, task)
    db.query(ChecklistItem).filter(ChecklistItem.task_id == task_id).delete()
    for position, item in enumerate(payload.items):
        db.add(ChecklistItem(task_id=task_id, position=position, **item.model_dump()))
    activity(db, user, "task", task_id, "checklist.updated", count=len(payload.items))
    db.commit()
    return {"ok": True}


@router.post("/tasks/{task_id}/dependencies", status_code=201)
def dependency(task_id: int, payload: DependencyInput, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.edit"))):
    db.execute(text("SELECT pg_advisory_xact_lock(82002001)"))
    task = task_or_404(db, task_id)
    blocker = task_or_404(db, payload.depends_on_id)
    check_edit(db, user, task)
    if task_id == payload.depends_on_id:
        raise HTTPException(422, "A task cannot depend on itself")
    if task.status == TaskStatus.done and blocker.status != TaskStatus.done:
        raise HTTPException(409, "A completed task cannot depend on an unfinished task")
    graph = select(TaskDependency.depends_on_id.label("id")).where(TaskDependency.task_id == payload.depends_on_id).cte(recursive=True)
    graph = graph.union(select(TaskDependency.depends_on_id).join(graph, TaskDependency.task_id == graph.c.id))
    if db.scalar(select(graph.c.id).where(graph.c.id == task_id).limit(1)):
        raise HTTPException(409, "Dependency would create a cycle")
    db.execute(insert(TaskDependency).values(task_id=task_id, depends_on_id=payload.depends_on_id).on_conflict_do_nothing())
    activity(db, user, "task", task_id, "dependency.added", depends_on_id=payload.depends_on_id)
    db.commit()
    return {"ok": True}


@router.delete("/tasks/{task_id}/dependencies/{dependency_id}", status_code=204)
def remove_dependency(task_id: int, dependency_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.edit"))):
    check_edit(db, user, task_or_404(db, task_id))
    db.execute(text("SELECT pg_advisory_xact_lock(82002001)"))
    db.query(TaskDependency).filter(TaskDependency.task_id == task_id, TaskDependency.depends_on_id == dependency_id).delete()
    activity(db, user, "task", task_id, "dependency.removed", depends_on_id=dependency_id)
    db.commit()


@router.put("/tasks/{task_id}/watch")
def watch(task_id: int, enabled: bool = True, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.view"))):
    task_or_404(db, task_id)
    if enabled:
        db.execute(insert(TaskWatcher).values(task_id=task_id, user_id=user.id).on_conflict_do_nothing())
    else:
        db.query(TaskWatcher).filter(TaskWatcher.task_id == task_id, TaskWatcher.user_id == user.id).delete()
    db.commit()
    return {"watching": enabled}


@router.put("/tasks/{task_id}/tags")
def set_tags(task_id: int, payload: TagsInput, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.edit"))):
    check_edit(db, user, task_or_404(db, task_id))
    names = sorted({name.strip().lower() for name in payload.names})
    if any(not name or len(name) > 50 for name in names):
        raise HTTPException(422, "Tags must contain 1–50 characters")
    db.query(TaskTag).filter(TaskTag.task_id == task_id).delete()
    for name in names:
        db.execute(insert(Tag).values(name=name).on_conflict_do_nothing())
        tag_id = db.scalar(select(Tag.id).where(Tag.name == name))
        db.add(TaskTag(task_id=task_id, tag_id=tag_id))
    activity(db, user, "task", task_id, "tags.updated", tags=names)
    db.commit()
    return {"ok": True}


@router.put("/tasks/{task_id}/recurrence")
def recurrence(task_id: int, payload: RecurrenceInput, db: Session = Depends(get_db), user: User = Depends(require_permission("tasks.edit"))):
    check_edit(db, user, task_or_404(db, task_id))
    row = db.scalar(select(TaskRecurrence).where(TaskRecurrence.task_id == task_id).with_for_update())
    if row is None:
        row = TaskRecurrence(task_id=task_id, created_by=user.id)
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.anchor_day = payload.next_at.day
    activity(db, user, "task", task_id, "recurrence.updated", **payload.model_dump())
    db.commit()
    db.refresh(row)
    return row
