from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import cast, or_, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from app.auth.permissions import effective_permissions, ensure_permission, require_permission
from app.database import get_db
from app.models.resources import Asset, AssetCategory, KnowledgeArticle, KnowledgeCategory, TicketKnowledge
from app.models.support import SupportTicket
from app.models.user import User
from app.schemas.customers import Page
from app.schemas.resources import ArticleInput, ArticleLink, ArticleOut, AssetInput, AssetOut, CategoryInput, CategoryOut
from app.services.customers import get_record, page
from app.services.events import audit
from app.services.resources import article_access, article_visibility, save_article, save_asset, unique_catalog_name
from app.services.support import ticket_event

router = APIRouter(tags=["knowledge and assets"])


def catalog(db, model, search, active, offset, limit):
    query = select(model).where(model.name.ilike(f"%{search}%"))
    if active is not None:
        query = query.where(model.is_active == active)
    return page(db, query.order_by(model.name, model.id), offset, limit)


def save_category(db, user, model, payload, record_id=None):
    unique_catalog_name(db, model, payload.name, record_id)
    row = get_record(db, model, record_id, lock=True) if record_id else model()
    if not record_id:
        db.add(row)
    row.name, row.is_active = payload.name, payload.is_active
    db.flush()
    audit(db, user, "catalog.saved", model.__tablename__, row.id)
    db.commit()
    return row


@router.get("/knowledge/categories", response_model=Page[CategoryOut])
def knowledge_categories(search: str = Query("", max_length=100), active: bool | None = True, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("knowledge.view"))):
    return catalog(db, KnowledgeCategory, search, active, offset, limit)


@router.post("/knowledge/categories", response_model=CategoryOut, status_code=201)
def add_knowledge_category(payload: CategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("knowledge.manage"))):
    return save_category(db, user, KnowledgeCategory, payload)


@router.get("/knowledge/categories/{category_id}", response_model=CategoryOut)
def knowledge_category(category_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("knowledge.view"))):
    return get_record(db, KnowledgeCategory, category_id)


@router.put("/knowledge/categories/{category_id}", response_model=CategoryOut)
def edit_knowledge_category(category_id: int, payload: CategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("knowledge.manage"))):
    return save_category(db, user, KnowledgeCategory, payload, category_id)


@router.get("/knowledge/articles", response_model=Page[ArticleOut])
def articles(search: str = Query("", max_length=200), category_id: int | None = None, status: Literal["draft", "published", "archived"] | None = None, tag: str | None = Query(None, max_length=60), offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("knowledge.view"))):
    query = select(KnowledgeArticle).where(article_visibility(user, effective_permissions(db, user)), KnowledgeArticle.title.ilike(f"%{search}%"))
    if category_id:
        query = query.where(KnowledgeArticle.category_id == category_id)
    if status:
        query = query.where(KnowledgeArticle.status == status)
    if tag:
        query = query.where(cast(KnowledgeArticle.tags, JSONB).contains([tag.strip().lower()]))
    return page(db, query.order_by(KnowledgeArticle.updated_at.desc(), KnowledgeArticle.id.desc()), offset, limit)


@router.post("/knowledge/articles", response_model=ArticleOut, status_code=201)
def add_article(payload: ArticleInput, db: Session = Depends(get_db), user: User = Depends(require_permission("knowledge.manage"))):
    row = save_article(db, user, payload)
    db.commit()
    return row


@router.get("/knowledge/articles/{article_id}", response_model=ArticleOut)
def article(article_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("knowledge.view"))):
    return article_access(db, user, get_record(db, KnowledgeArticle, article_id))


@router.put("/knowledge/articles/{article_id}", response_model=ArticleOut)
def edit_article(article_id: int, payload: ArticleInput, db: Session = Depends(get_db), user: User = Depends(require_permission("knowledge.manage"))):
    row = save_article(db, user, payload, get_record(db, KnowledgeArticle, article_id, lock=True))
    db.commit()
    return row


@router.get("/support/tickets/{ticket_id}/knowledge", response_model=Page[ArticleOut])
def ticket_articles(ticket_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("support.view"))):
    ensure_permission(db, user, "knowledge.view")
    get_record(db, SupportTicket, ticket_id)
    query = select(KnowledgeArticle).join(TicketKnowledge, TicketKnowledge.article_id == KnowledgeArticle.id).where(TicketKnowledge.ticket_id == ticket_id, article_visibility(user, effective_permissions(db, user)))
    return page(db, query.order_by(TicketKnowledge.id.desc()), offset, limit)


@router.post("/support/tickets/{ticket_id}/knowledge", response_model=ArticleOut)
def link_article(ticket_id: int, payload: ArticleLink, db: Session = Depends(get_db), user: User = Depends(require_permission("support.reply"))):
    ensure_permission(db, user, "support.view")
    ticket = get_record(db, SupportTicket, ticket_id, lock=True)
    row = article_access(db, user, get_record(db, KnowledgeArticle, payload.article_id))
    if row.status != "published":
        raise HTTPException(422, "Only published articles can be linked to support tickets")
    if not db.scalar(select(TicketKnowledge.id).where(TicketKnowledge.ticket_id == ticket_id, TicketKnowledge.article_id == row.id)):
        db.add(TicketKnowledge(ticket_id=ticket_id, article_id=row.id, linked_by=user.id))
        ticket_event(db, user, ticket, "knowledge.linked", article_id=row.id)
    db.commit()
    return row


@router.delete("/support/tickets/{ticket_id}/knowledge/{article_id}")
def unlink_article(ticket_id: int, article_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("support.reply"))):
    ensure_permission(db, user, "support.view")
    ticket = get_record(db, SupportTicket, ticket_id, lock=True)
    article_access(db, user, get_record(db, KnowledgeArticle, article_id))
    row = db.scalar(select(TicketKnowledge).where(TicketKnowledge.ticket_id == ticket_id, TicketKnowledge.article_id == article_id))
    if row:
        db.delete(row)
        ticket_event(db, user, ticket, "knowledge.unlinked", article_id=article_id)
    db.commit()
    return {"ok": True}


@router.get("/asset-categories", response_model=Page[CategoryOut])
def asset_categories(search: str = Query("", max_length=100), active: bool | None = True, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("assets.view"))):
    return catalog(db, AssetCategory, search, active, offset, limit)


@router.post("/asset-categories", response_model=CategoryOut, status_code=201)
def add_asset_category(payload: CategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("assets.manage"))):
    return save_category(db, user, AssetCategory, payload)


@router.get("/asset-categories/{category_id}", response_model=CategoryOut)
def asset_category(category_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("assets.view"))):
    return get_record(db, AssetCategory, category_id)


@router.put("/asset-categories/{category_id}", response_model=CategoryOut)
def edit_asset_category(category_id: int, payload: CategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("assets.manage"))):
    return save_category(db, user, AssetCategory, payload, category_id)


@router.get("/assets", response_model=Page[AssetOut])
def assets(search: str = Query("", max_length=200), category_id: int | None = None, employee_id: int | None = None, client_id: int | None = None, status: Literal["active", "in_stock", "maintenance", "retired", "lost"] | None = None, expiry_before: date | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("assets.view"))):
    query = select(Asset).where(or_(Asset.name.ilike(f"%{search}%"), Asset.code.ilike(f"%{search}%"), Asset.reference.ilike(f"%{search}%")))
    for column, value in ((Asset.category_id, category_id), (Asset.employee_id, employee_id), (Asset.client_id, client_id), (Asset.status, status)):
        if value is not None:
            query = query.where(column == value)
    if expiry_before:
        query = query.where(Asset.expiry_date <= expiry_before)
    return page(db, query.order_by(Asset.id.desc()), offset, limit)


@router.post("/assets", response_model=AssetOut, status_code=201)
def add_asset(payload: AssetInput, db: Session = Depends(get_db), user: User = Depends(require_permission("assets.manage"))):
    row = save_asset(db, user, payload)
    db.commit()
    return row


@router.get("/assets/{asset_id}", response_model=AssetOut)
def asset(asset_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("assets.view"))):
    return get_record(db, Asset, asset_id)


@router.put("/assets/{asset_id}", response_model=AssetOut)
def edit_asset(asset_id: int, payload: AssetInput, db: Session = Depends(get_db), user: User = Depends(require_permission("assets.manage"))):
    row = save_asset(db, user, payload, get_record(db, Asset, asset_id, lock=True))
    db.commit()
    return row
