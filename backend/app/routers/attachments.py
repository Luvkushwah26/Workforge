"""V1 attachment contracts backed by the shared V2 storage service."""
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.permissions import effective_permissions, require_permission
from app.config import settings
from app.database import get_db
from app.models.attachment import Attachment
from app.models.documents import Document
from app.models.task import Task
from app.models.user import User
from app.schemas.attachment import AttachmentOut
from app.services.customers import get_record
from app.services.documents import authorize_entity, retire_document, upload_document
from app.services.events import activity
from app.services.storage import ALLOWED_EXTENSIONS, download_file, safe_path

router = APIRouter(tags=["attachments"])
UPLOAD_DIR = Path(settings.upload_dir)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/tasks/{task_id}/attachments", response_model=List[AttachmentOut])
def list_attachments(task_id: int, offset: int = Query(0, ge=0), limit: int | None = Query(None, ge=1, le=100), db: Session = Depends(get_db), current_user: User = Depends(require_permission("tasks.view"))):
    get_record(db, Task, task_id)
    query = select(Attachment).where(Attachment.task_id == task_id).order_by(Attachment.id).offset(offset)
    if limit is not None:
        query = query.limit(limit)
    return db.scalars(query).all()


@router.post("/tasks/{task_id}/attachments", response_model=AttachmentOut, status_code=201)
async def upload_attachment(task_id: int, file: UploadFile, db: Session = Depends(get_db), current_user: User = Depends(require_permission("tasks.view"))):
    document = await upload_document(db, current_user, file, "task", task_id, directory=UPLOAD_DIR)
    return db.get(Attachment, document.legacy_attachment_id)


@router.get("/attachments/{attachment_id}/download")
def download_attachment(attachment_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("tasks.view"))):
    row = get_record(db, Attachment, attachment_id)
    get_record(db, Task, row.task_id)
    return download_file(row.stored_filename, row.original_filename, row.file_type, UPLOAD_DIR)


@router.delete("/attachments/{attachment_id}", status_code=204)
def delete_attachment(attachment_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permission("tasks.view"))):
    row = get_record(db, Attachment, attachment_id, lock=True)
    if row.uploaded_by != current_user.id and "tasks.manage" not in effective_permissions(db, current_user):
        raise HTTPException(403, "You cannot delete this attachment")
    document = db.scalar(select(Document).where(Document.legacy_attachment_id == row.id).with_for_update())
    if document:
        retire_document(db, current_user, document)
    else:
        # A legacy importer may have inserted an attachment after the migration.
        db.add(Document(entity_type="task", entity_id=row.task_id, title=row.original_filename,
            original_filename=row.original_filename, stored_filename=row.stored_filename,
            content_type=row.file_type, size=row.file_size, uploaded_by=row.uploaded_by,
            created_at=row.created_at, deleted_at=datetime.now(timezone.utc)))
        activity(db, current_user, "task", row.task_id, "attachment.removed", attachment_id=row.id)
        db.delete(row)
    db.commit()


@router.get("/uploads/{stored_filename:path}")
def legacy_upload_url(stored_filename: str, db: Session = Depends(get_db), current_user: User = Depends(require_permission("tasks.view"))):
    """Retain legacy paths, but require authentication and a matching DB record."""
    safe_path(stored_filename, UPLOAD_DIR)
    legacy = db.scalar(select(Attachment).where(Attachment.stored_filename == stored_filename))
    if legacy:
        authorize_entity(db, current_user, "task", legacy.task_id)
        return download_file(legacy.stored_filename, legacy.original_filename, legacy.file_type, UPLOAD_DIR)
    row = db.scalar(select(Document).where(Document.stored_filename == stored_filename, Document.deleted_at.is_(None)))
    if row is None:
        raise HTTPException(404, "Attachment not found")
    authorize_entity(db, current_user, row.entity_type, row.entity_id)
    return download_file(row.stored_filename, row.original_filename, row.content_type, UPLOAD_DIR)
