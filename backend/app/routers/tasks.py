from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, aliased

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.project import Project
from app.models.task import Task
from app.models.user import User, UserRole
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/", response_model=List[TaskOut])
def list_tasks(
    project_id: Optional[int] = None,
    category_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    priority: Optional[str] = None,
    assigned_to: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if priority:
        query = query.filter(Task.priority == priority)
    if assigned_to:
        query = query.filter(Task.assigned_to == assigned_to)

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

    return query.order_by(Task.created_at.desc()).all()


@router.post("/", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = Task(**payload.model_dump(), created_by=current_user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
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
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    is_owner_or_privileged = (
        current_user.role in (UserRole.admin, UserRole.manager)
        or task.created_by == current_user.id
        or task.assigned_to == current_user.id
    )
    if not is_owner_or_privileged:
        raise HTTPException(status_code=403, detail="You cannot edit this task")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    can_delete = current_user.role in (UserRole.admin, UserRole.manager) or (
        task.created_by == current_user.id
    )
    if not can_delete:
        raise HTTPException(status_code=403, detail="You cannot delete this task")

    db.delete(task)
    db.commit()
