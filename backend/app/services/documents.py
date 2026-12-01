from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select

from app.auth.permissions import effective_permissions, ensure_permission
from app.models.attachment import Attachment
from app.models.customers import Client
from app.models.documents import Document, DocumentCategory
from app.models.finance import Invoice, Expense
from app.models.team import Employee
from app.models.resources import Asset, KnowledgeArticle
from app.models.project import Project
from app.models.support import SupportTicket
from app.models.task import Task
from app.services.customers import get_record
from app.services.events import activity, audit
from app.services.storage import store_upload

# New modules extend this registry with their real models and access rules.
ENTITY_MODELS = {"task": Task, "client": Client, "support_ticket": SupportTicket, "project": Project, "invoice": Invoice, "expense": Expense, "employee": Employee, "knowledge_article": KnowledgeArticle, "asset": Asset}
READ_PERMISSIONS = {"company": "documents.view", "task": "tasks.view", "client": "clients.view", "support_ticket": "support.view", "project": "projects.view", "invoice": "billing.view", "expense": "expenses.view", "employee": "employees.view", "knowledge_article": "knowledge.view", "asset": "assets.view"}
WRITE_PERMISSIONS = {"company": "documents.manage", "task": "tasks.view", "client": "clients.edit", "support_ticket": "support.reply", "project": "projects.edit", "invoice": "billing.manage", "expense": "expenses.manage", "employee": "employees.manage", "knowledge_article": "knowledge.manage", "asset": "assets.manage"}


def authorize_entity(db, user, entity_type, entity_id, *, write=False):
    permission = (WRITE_PERMISSIONS if write else READ_PERMISSIONS).get(entity_type)
    if not permission:
        raise HTTPException(422, "Unsupported document entity")
    ensure_permission(db, user, permission)
    if entity_type == "company":
        if entity_id is not None:
            raise HTTPException(422, "Company documents have no entity ID")
        return None
    model = ENTITY_MODELS.get(entity_type)
    if model is None:
        raise HTTPException(422, "This document module is not available yet")
    if entity_id is None:
        raise HTTPException(422, "An entity ID is required")
    row = get_record(db, model, entity_id)
    if entity_type == "employee" and row.user_id != user.id and "employees.manage" not in effective_permissions(db, user):
        raise HTTPException(403, "Employee documents are limited to the employee and HR administrators")
    if entity_type == "knowledge_article":
        from app.services.resources import article_access
        article_access(db, user, row)
    if write and entity_type == "client" and row.status == "archived":
        raise HTTPException(409, "Restore this client before changing documents")
    return row


def authorized_document(db, user, document_id, *, write=False, deleting=False):
    row = get_record(db, Document, document_id, lock=write)
    if row.deleted_at:
        raise HTTPException(404, "Document not found")
    authorize_entity(db, user, row.entity_type, row.entity_id, write=write)
    if deleting and row.entity_type == "task":
        permissions = effective_permissions(db, user)
        if row.uploaded_by != user.id and "tasks.manage" not in permissions:
            raise HTTPException(403, "Only the uploader or a task manager may remove this attachment")
    if deleting and row.entity_type == "support_ticket" and row.uploaded_by != user.id:
        ensure_permission(db, user, "support.assign")
    return row


def validate_category(db, category_id):
    if category_id is not None and not db.get(DocumentCategory, category_id):
        raise HTTPException(422, "Document category not found")


async def upload_document(db, user, file, entity_type, entity_id, category_id=None, *, is_internal=True, external=False, directory=None):
    if not external:
        authorize_entity(db, user, entity_type, entity_id, write=True)
    validate_category(db, category_id)
    values, path = await store_upload(file, directory)
    try:
        row = Document(**values, title=values["original_filename"], uploaded_by=user.id if user else None,
                       entity_type=entity_type, entity_id=entity_id, category_id=category_id, is_internal=is_internal)
        if entity_type == "task":
            legacy = Attachment(task_id=entity_id, uploaded_by=user.id, stored_filename=values["stored_filename"],
                original_filename=values["original_filename"], file_type=values["content_type"], file_size=values["size"])
            db.add(legacy)
            db.flush()
            row.legacy_attachment_id = legacy.id
        db.add(row)
        db.flush()
        activity(db, user, entity_type if entity_type != "company" else "document", entity_id or row.id,
                 "document.uploaded", document_id=row.id, is_internal=is_internal)
        if entity_type == "support_ticket":
            from app.services.support import ticket_event
            ticket = get_record(db, SupportTicket, entity_id)
            ticket_event(db, user, ticket, "attachment", document_id=row.id, is_internal=is_internal)
        db.commit()
        db.refresh(row)
        return row
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise


def retire_document(db, user, row):
    # Retain storage metadata for recovery. No file is erased by routine deletion.
    row.deleted_at = datetime.now(timezone.utc)
    activity(db, user, row.entity_type if row.entity_type != "company" else "document", row.entity_id or row.id, "document.removed", document_id=row.id)
    audit(db, user, "document.removed", "document", row.id)
    if row.legacy_attachment_id:
        legacy = db.get(Attachment, row.legacy_attachment_id)
        row.legacy_attachment_id = None
        db.flush()
        if legacy:
            db.delete(legacy)


def retain_deleted_task_documents(db, task_id):
    # Task deletion removes legacy rows via existing cascades; keep file inventory.
    rows = db.scalars(select(Document).where(Document.entity_type == "task", Document.entity_id == task_id, Document.deleted_at.is_(None))).all()
    for row in rows:
        row.deleted_at = datetime.now(timezone.utc)
        row.legacy_attachment_id = None
    db.flush()


def retain_deleted_project_documents(db, project_id):
    task_ids = select(Task.id).where(Task.project_id == project_id)
    from sqlalchemy import and_, or_
    rows = db.scalars(select(Document).where(Document.deleted_at.is_(None), or_(
        and_(Document.entity_type == "project", Document.entity_id == project_id),
        and_(Document.entity_type == "task", Document.entity_id.in_(task_ids))))).all()
    for row in rows:
        row.deleted_at = datetime.now(timezone.utc)
        row.legacy_attachment_id = None
    db.flush()
