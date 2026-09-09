from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile
from sqlalchemy import cast, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.permissions import effective_permissions, require_permission
from app.database import get_db
from app.models.documents import Document, DocumentCategory
from app.models.user import User
from app.schemas.customers import Page
from app.schemas.documents import DocumentCategoryInput, DocumentCategoryOut, DocumentEntity, DocumentInput, DocumentOut
from app.services.customers import get_record, page
from app.services.documents import READ_PERMISSIONS, authorize_entity, authorized_document, retire_document, upload_document, validate_category
from app.services.events import activity, audit
from app.services.storage import download_file
from app.services.visibility import restrict_entities

router = APIRouter(tags=["documents"])


@router.get("/document-categories", response_model=Page[DocumentCategoryOut])
def categories(search: str = Query("", max_length=100), offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return page(db, select(DocumentCategory).where(DocumentCategory.name.ilike(f"%{search}%")).order_by(DocumentCategory.name), offset, limit)


@router.post("/document-categories", response_model=DocumentCategoryOut, status_code=201)
def add_category(payload: DocumentCategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("documents.manage"))):
    if db.scalar(select(DocumentCategory.id).where(DocumentCategory.name == payload.name)):
        raise HTTPException(409, "Category name already exists")
    row = DocumentCategory(name=payload.name)
    db.add(row)
    db.flush()
    audit(db, user, "document.category.created", "document_category", row.id)
    db.commit()
    return row


@router.get("/documents", response_model=Page[DocumentOut])
def documents(entity_type: DocumentEntity | None = None, entity_id: int | None = None, category_id: int | None = None,
              search: str = Query("", max_length=200), tag: str | None = Query(None, max_length=60), offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100),
              db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    permissions = effective_permissions(db, user)
    allowed = [entity for entity, permission in READ_PERMISSIONS.items() if permission in permissions]
    query = select(Document).where(Document.entity_type.in_(allowed), Document.deleted_at.is_(None), Document.title.ilike(f"%{search}%"))
    query = restrict_entities(query, Document.entity_type, Document.entity_id, user, permissions, private_employee=True)
    if entity_type:
        if entity_id is not None or entity_type == "company":
            authorize_entity(db, user, entity_type, entity_id)
        query = query.where(Document.entity_type == entity_type)
    if entity_id is not None:
        query = query.where(Document.entity_id == entity_id)
    if category_id:
        query = query.where(Document.category_id == category_id)
    if tag:
        query = query.where(cast(Document.tags, JSONB).contains([tag.strip().lower()]))
    return page(db, query.order_by(Document.created_at.desc(), Document.id.desc()), offset, limit)


@router.put("/document-categories/{category_id}", response_model=DocumentCategoryOut)
def edit_category(category_id: int, payload: DocumentCategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("documents.manage"))):
    row = get_record(db, DocumentCategory, category_id, lock=True)
    if db.scalar(select(DocumentCategory.id).where(DocumentCategory.name == payload.name, DocumentCategory.id != category_id)):
        raise HTTPException(409, "Category name already exists")
    row.name = payload.name
    audit(db, user, "document.category.updated", "document_category", row.id)
    db.commit()
    return row


@router.post("/documents", response_model=DocumentOut, status_code=201)
async def upload(file: UploadFile, entity_type: DocumentEntity = Form(...), entity_id: int | None = Form(None), category_id: int | None = Form(None), is_internal: bool = Form(True), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return await upload_document(db, user, file, entity_type, entity_id, category_id, is_internal=is_internal)


@router.get("/documents/{document_id}", response_model=DocumentOut)
def detail(document_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return authorized_document(db, user, document_id)


@router.get("/documents/{document_id}/download")
def download(document_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = authorized_document(db, user, document_id)
    return download_file(row.stored_filename, row.original_filename, row.content_type)


@router.put("/documents/{document_id}", response_model=DocumentOut)
def edit(document_id: int, payload: DocumentInput, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = authorized_document(db, user, document_id, write=True, deleting=True)
    validate_category(db, payload.category_id)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    activity(db, user, row.entity_type if row.entity_type != "company" else "document", row.entity_id or row.id, "document.updated", document_id=row.id)
    db.commit()
    return row


@router.delete("/documents/{document_id}", status_code=204)
def remove(document_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = authorized_document(db, user, document_id, write=True, deleting=True)
    retire_document(db, user, row)
    db.commit()
