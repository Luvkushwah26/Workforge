import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.config import settings
from app.database import get_db
from app.models.attachment import Attachment
from app.models.task import Task
from app.models.user import User
from app.schemas.attachment import AttachmentOut

router = APIRouter(tags=["attachments"])

# Keep this list intentionally narrow. Executable and script types are never
# allowed regardless of extension spoofing tricks, since uploads are shared
# across the whole team.
ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp",  # images
    ".pdf",  # pdf
    ".zip",  # zip
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt",  # documents
}

UPLOAD_DIR = Path(settings.upload_dir)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/tasks/{task_id}/attachments", response_model=List[AttachmentOut])
def list_attachments(
    task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    if not db.query(Task).filter(Task.id == task_id).first():
        raise HTTPException(status_code=404, detail="Task not found")
    return db.query(Attachment).filter(Attachment.task_id == task_id).all()


@router.post(
    "/tasks/{task_id}/attachments",
    response_model=AttachmentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    task_id: int,
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not db.query(Task).filter(Task.id == task_id).first():
        raise HTTPException(status_code=404, detail="Task not found")

    extension = Path(file.filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{extension}' is not allowed",
        )

    contents = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=400, detail=f"File exceeds the {settings.max_upload_mb} MB limit"
        )

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename
    file_path.write_bytes(contents)

    attachment = Attachment(
        task_id=task_id,
        uploaded_by=current_user.id,
        stored_filename=stored_filename,
        original_filename=file.filename,
        file_type=file.content_type,
        file_size=len(contents),
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.get("/attachments/{attachment_id}/download")
def download_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attachment = db.query(Attachment).filter(Attachment.id == attachment_id).first()
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    file_path = UPLOAD_DIR / attachment.stored_filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File is missing from storage")

    return FileResponse(
        path=file_path,
        filename=attachment.original_filename,
        media_type=attachment.file_type or "application/octet-stream",
    )


@router.delete("/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attachment = db.query(Attachment).filter(Attachment.id == attachment_id).first()
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    can_delete = current_user.role.value in ("admin", "manager") or (
        attachment.uploaded_by == current_user.id
    )
    if not can_delete:
        raise HTTPException(status_code=403, detail="You cannot delete this attachment")

    file_path = UPLOAD_DIR / attachment.stored_filename
    if file_path.exists():
        file_path.unlink()

    db.delete(attachment)
    db.commit()
