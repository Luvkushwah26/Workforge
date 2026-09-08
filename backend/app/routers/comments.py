from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.permissions import require_permission
from app.services.events import activity, notify
from app.models.task_v2 import TaskWatcher
from app.database import get_db
from app.models.comment import Comment
from app.models.task import Task
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentOut

router = APIRouter(prefix="/tasks", tags=["comments"])


@router.get("/{task_id}/comments", response_model=List[CommentOut])
def list_comments(
    task_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("tasks.view"))
):
    if not db.query(Task).filter(Task.id == task_id).first():
        raise HTTPException(status_code=404, detail="Task not found")
    return (
        db.query(Comment)
        .filter(Comment.task_id == task_id)
        .order_by(Comment.created_at.asc())
        .all()
    )


@router.post("/{task_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    task_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("tasks.view")),
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    comment = Comment(task_id=task_id, user_id=current_user.id, content=payload.content)
    db.add(comment)
    db.flush()
    activity(db, current_user, "task", task_id, "comment.added", comment_id=comment.id)
    recipients = {task.created_by, task.assigned_to} | {r.user_id for r in db.query(TaskWatcher).filter(TaskWatcher.task_id == task_id)}
    for recipient in recipients - {None, current_user.id}:
        notify(db, recipient, "task.comment", "New task comment", task.title,
               "task", task_id, f"task.comment:{comment.id}")
    db.commit()
    db.refresh(comment)
    return comment
