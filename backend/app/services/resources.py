from fastapi import HTTPException
from sqlalchemy import func, or_, select, text, true
from app.auth.permissions import effective_permissions, ensure_permission
from app.models.resources import Asset, AssetCategory, KnowledgeArticle, KnowledgeCategory, asset_number
from app.models.team import Employee
from app.schemas.resources import AssetInput
from app.services.customers import editable_client, get_record
from app.services.events import activity, audit
from app.services.team import employee_active


def unique_catalog_name(db, model, name, exclude=None):
    db.execute(text("SELECT pg_advisory_xact_lock(782702)"))
    query = select(model.id).where(func.lower(model.name) == name.lower())
    if exclude:
        query = query.where(model.id != exclude)
    if db.scalar(query):
        raise HTTPException(409, "Catalog name already exists")


def article_visibility(user, permissions):
    return true() if "knowledge.manage" in permissions else or_(KnowledgeArticle.status == "published", KnowledgeArticle.author_id == user.id)


def article_access(db, user, row):
    ensure_permission(db, user, "knowledge.view")
    if row.status != "published" and row.author_id != user.id and "knowledge.manage" not in effective_permissions(db, user):
        raise HTTPException(403, "This article is not published")
    return row


def save_article(db, user, payload, row=None):
    category = get_record(db, KnowledgeCategory, payload.category_id)
    if not category.is_active and (row is None or row.category_id != category.id):
        raise HTTPException(422, "Choose an active knowledge category")
    action = "updated" if row else "created"
    before = {"status": row.status, "title": row.title} if row else None
    if row is None:
        row = KnowledgeArticle(author_id=user.id)
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.flush()
    activity(db, user, "knowledge_article", row.id, action, status=row.status)
    audit(db, user, f"knowledge.{action}", "knowledge_article", row.id, before=before, status=row.status)
    return row


def save_asset(db, user, payload, row=None):
    category = get_record(db, AssetCategory, payload.category_id)
    if not category.is_active and (row is None or row.category_id != category.id):
        raise HTTPException(422, "Choose an active asset category")
    if payload.employee_id and (row is None or row.employee_id != payload.employee_id):
        employee_active(get_record(db, Employee, payload.employee_id, lock=True))
    if payload.client_id and (row is None or row.client_id != payload.client_id):
        editable_client(db, payload.client_id)
    before = AssetInput.model_validate(row).model_dump(mode="json") if row else None
    if row is None:
        row = Asset(code=f"AS-{db.scalar(asset_number.next_value()):05d}", created_by=user.id)
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.flush()
    activity(db, user, "asset", row.id, "updated" if before else "created", employee_id=row.employee_id, client_id=row.client_id, status=row.status,
             previous_employee_id=before["employee_id"] if before else None, previous_client_id=before["client_id"] if before else None)
    audit(db, user, "asset.saved", "asset", row.id, before=before, after=payload.model_dump(mode="json"))
    return row
