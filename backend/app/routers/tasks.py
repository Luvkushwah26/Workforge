from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, aliased, selectinload

from app.auth.dependencies import get_current_user
from app.auth.permissions import require_permission
from app.services.tasks import create_many, update_one, check_edit
from app.services.events import activity
from app.services.documents import retain_deleted_task_documents
from app.database import get_db
from app.models.project import Project
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User, UserRole
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/", response_model=List[TaskOut])
def list_tasks(
    response: Response,
    project_id: Optional[int] = None,
    category_id: Optional[int] = None,
    client_id: Optional[int] = None,
    status_filter: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    assigned_to: Optional[int] = None,
    tag: Optional[str] = Query(None, max_length=50),
    search: Optional[str] = Query(None, max_length=200),
    offset: int = Query(0, ge=0),
    limit: Optional[int] = Query(None, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("tasks.view")),
):
    """
    All filters are optional and combine with AND. `search` matches
    task title, project name, or assignee name (case-insensitive).
    """
    query = db.query(Task)

    if project_id:
        query = query.filter(Task.project_id == project_id)
    if category_id:
        query = query.filter(Task.category_id == category_id)
    if client_id:
        query = query.filter(Task.client_id == client_id)
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if priority:
        query = query.filter(Task.priority == priority)
    if assigned_to:
        query = query.filter(Task.assigned_to == assigned_to)
    if isinstance(tag, str) and tag.strip():
        from app.models.task_v2 import Tag, TaskTag
        query = query.filter(Task.id.in_(select(TaskTag.task_id).join(Tag).where(Tag.name == tag.strip().lower())))

    if search:
        like = f"%{search}%"
        assignee = aliased(User)
        query = query.join(Project, Task.project_id == Project.id).outerjoin(
            assignee, Task.assigned_to == assignee.id
        )
        query = query.filter(
            or_(
                Task.title.ilike(like),
                Project.name.ilike(like),
                assignee.name.ilike(like),
            )
        )

    response.headers["X-Total-Count"] = str(query.count())
    query = query.options(selectinload(Task.assignee), selectinload(Task.creator),
                         selectinload(Task.project), selectinload(Task.category)).order_by(
                             Task.created_at.desc(), Task.id.desc()).offset(offset)
    if limit is not None:
        query = query.limit(limit)
    return query.all()


@router.post("/", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("tasks.create")),
):
    task = create_many(db, current_user, [payload.model_dump()])[0]
    db.commit()
    db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("tasks.view"))
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.put("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("tasks.edit")),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    update_one(db, current_user, task, payload.model_dump(exclude_unset=True))
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("tasks.delete")),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    check_edit(db, current_user, task, "delete")
    activity(db, current_user, "task", task.id, "deleted", title=task.title)
    retain_deleted_task_documents(db, task.id)
    db.delete(task)
    db.commit()
