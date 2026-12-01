"""Bounded search and calendar projections; never serialize private entity fields."""
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from sqlalchemy import DateTime, String, cast, func, literal, or_, select, union_all

from app.config import settings
from app.models.customers import Client, FollowUp, Lead
from app.models.documents import Document
from app.models.finance import Invoice, Subscription
from app.models.project import Project
from app.models.resources import Asset, KnowledgeArticle
from app.models.support import SupportTicket
from app.models.task import Task
from app.models.team import Employee, LeaveRequest
from app.models.user import User
from app.services.documents import READ_PERMISSIONS
from app.services.finance import paid_expression
from app.services.resources import article_visibility
from app.services.visibility import restrict_entities

SEARCH_RESOURCES = {
    "task": (Task, "tasks.view", "Tasks", ["title"], "/tasks"),
    "project": (Project, "projects.view", "Projects", ["name"], "/projects"),
    "client": (Client, "clients.view", "Clients", ["name", "code"], "/clients"),
    "lead": (Lead, "crm.view", "Leads", ["name", "organization"], "/crm/leads"),
    "support_ticket": (SupportTicket, "support.view", "Support Tickets", ["subject", "number"], "/support"),
    "user": (User, None, "Users", ["name"], "/directory"),
    "employee": (Employee, "employees.view", "Employees", ["name", "code"], "/employees"),
    "invoice": (Invoice, "billing.view", "Invoices", ["number"], "/invoices"),
    "knowledge_article": (KnowledgeArticle, "knowledge.view", "Knowledge Articles", ["title"], "/knowledge"),
    "document": (Document, None, "Documents", ["title"], "/documents"),
}
CALENDAR_KINDS = {"task", "crm", "support", "subscription", "invoice", "leave", "asset"}


def escaped_prefix(value):
    return value.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def document_visibility(query, user, permissions):
    allowed = [kind for kind, permission in READ_PERMISSIONS.items() if permission in permissions]
    query = query.where(Document.deleted_at.is_(None), Document.entity_type.in_(allowed))
    return restrict_entities(query, Document.entity_type, Document.entity_id, user, permissions, private_employee=True)


def global_search(db, user, permissions, term, resource=None, offset=0, limit=5):
    term = term.strip()
    if not 2 <= len(term) <= 100:
        raise HTTPException(422, "Search requires 2–100 characters")
    if resource and resource not in SEARCH_RESOURCES:
        raise HTTPException(422, "Unknown search resource")
    groups = []
    for kind, (model, permission, label, fields, path) in SEARCH_RESOURCES.items():
        if (resource and resource != kind) or (permission and permission not in permissions):
            continue
        columns = [getattr(model, field) for field in fields]
        query = select(model.id, columns[0].label("title")).where(or_(*[func.lower(column).like(escaped_prefix(term), escape="\\") for column in columns]))
        if model is User:
            query = query.where(User.is_active == 1)
        elif model is KnowledgeArticle:
            query = query.where(article_visibility(user, permissions))
        elif model is Document:
            query = document_visibility(query, user, permissions)
        rows = db.execute(query.order_by(func.lower(columns[0]), model.id).offset(offset).limit(limit + 1)).all()
        groups.append({"type": kind, "label": label, "offset": offset, "has_more": len(rows) > limit,
            "items": [{"id": row.id, "title": row.title, "href": f"/projects?project_id={row.id}" if kind == "project" else f"{path}/{row.id}"} for row in rows[:limit]]})
    return {"query": term, "groups": groups, "limit": limit, "match": "prefix"}


def utc_bounds(start, end, max_days=93):
    if end < start or (end - start).days >= max_days or end.year >= 9999:
        raise HTTPException(422, f"Choose an inclusive date range of 1–{max_days} days")
    zone = ZoneInfo(settings.business_timezone)
    return datetime.combine(start, time.min, zone).astimezone(timezone.utc), datetime.combine(end + timedelta(days=1), time.min, zone).astimezone(timezone.utc)


def calendar_events(db, user, permissions, start, end, kinds=None, offset=0, limit=100):
    from_time, to_time = utc_bounds(start, end)
    kinds = set(kinds or CALENDAR_KINDS)
    if not kinds <= CALENDAR_KINDS:
        raise HTTPException(422, "Unknown calendar module")
    queries = []
    def dated(column):
        return func.timezone(settings.business_timezone, cast(column, DateTime(timezone=False)))
    def add(kind, permission, model, entity, title, begins, ends, conditions, *, entity_id=None, source=None, all_day=False):
        if kind not in kinds or permission not in permissions:
            return
        source = source or model.__tablename__
        target = entity_id if entity_id is not None else model.id
        entity_expr = literal(entity) if isinstance(entity, str) else entity
        queries.append(select((literal(source + ":") + cast(model.id, String)).label("key"), literal(kind).label("kind"),
            entity_expr.label("entity_type"), target.label("entity_id"), title.label("title"), begins.label("starts_at"),
            ends.label("ends_at"), literal(all_day).label("all_day")).where(*conditions))
    add("task", "tasks.view", Task, "task", Task.title, Task.deadline, Task.deadline,
        [Task.deadline >= from_time, Task.deadline < to_time, Task.status != "done"])
    add("crm", "crm.view", Lead, "lead", Lead.name, Lead.next_follow_up, Lead.next_follow_up,
        [Lead.next_follow_up >= from_time, Lead.next_follow_up < to_time, Lead.stage.not_in(["won", "lost"])])
    from sqlalchemy import case
    add("crm", "crm.view", FollowUp, case((FollowUp.lead_id.is_not(None), "lead"), else_="opportunity"), FollowUp.subject, FollowUp.due_at, FollowUp.due_at,
        [FollowUp.due_at >= from_time, FollowUp.due_at < to_time, FollowUp.status == "pending"], entity_id=func.coalesce(FollowUp.lead_id, FollowUp.opportunity_id))
    add("support", "support.view", SupportTicket, "support_ticket", SupportTicket.subject, SupportTicket.sla_due_at, SupportTicket.sla_due_at,
        [SupportTicket.sla_due_at >= from_time, SupportTicket.sla_due_at < to_time, SupportTicket.status.not_in(["resolved", "closed"])])
    add("subscription", "subscriptions.view", Subscription, "subscription", literal("Subscription #") + cast(Subscription.id, String), dated(Subscription.expiry_date), dated(Subscription.expiry_date + 1),
        [Subscription.expiry_date.between(start, end), Subscription.status.in_(["trial", "active"])], all_day=True)
    add("invoice", "billing.view", Invoice, "invoice", Invoice.number, dated(Invoice.due_date), dated(Invoice.due_date + 1),
        [Invoice.due_date.between(start, end), Invoice.state == "issued", paid_expression() < Invoice.total], all_day=True)
    leave_conditions = [LeaveRequest.start_date <= end, LeaveRequest.end_date >= start, LeaveRequest.status == "approved"]
    if "leave.manage" not in permissions:
        leave_conditions.append(LeaveRequest.employee_id.in_(select(Employee.id).where(Employee.user_id == user.id)))
    add("leave", "leave.view", LeaveRequest, "leave_request", literal("Approved leave · Employee #") + cast(LeaveRequest.employee_id, String), dated(LeaveRequest.start_date), dated(LeaveRequest.end_date + 1), leave_conditions, all_day=True)
    add("asset", "assets.view", Asset, "asset", Asset.name, dated(Asset.expiry_date), dated(Asset.expiry_date + 1),
        [Asset.expiry_date.between(start, end), Asset.status.not_in(["retired", "lost"])], all_day=True)
    if not queries:
        return {"items": [], "total": 0, "offset": offset, "limit": limit, "timezone": settings.business_timezone}
    projection = union_all(*queries).subquery()
    total = db.scalar(select(func.count()).select_from(projection))
    rows = db.execute(select(projection).order_by(projection.c.starts_at, projection.c.key).offset(offset).limit(limit)).mappings().all()
    return {"items": [dict(row) for row in rows], "total": total, "offset": offset, "limit": limit, "timezone": settings.business_timezone}
