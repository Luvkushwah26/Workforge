from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.auth.permissions import require_permission
from app.database import get_db
from app.models.customers import Client
from app.models.support import SupportCategory, SupportTicket, TicketMessage
from app.models.user import User
from app.schemas.customers import Page
from app.schemas.support import AssignmentInput, MessageInput, MessageOut, Priority, StatusInput, SupportCategoryInput, SupportCategoryOut, TicketInput, TicketOut, TicketStatus
from app.services.customers import get_record, page
from app.services.events import audit
from app.services.support import add_message, assign_ticket, change_status, new_ticket, ticket_event

router = APIRouter(prefix="/support", tags=["support"])


@router.get("/clients")
def client_lookup(search: str = Query("", max_length=100), offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("support.view"))):
    # Support users need an account selector without access to full CRM profiles.
    result = page(db, select(Client).where(Client.status == "active", or_(Client.name.ilike(f"%{search}%"), Client.code.ilike(f"%{search}%"))).order_by(Client.name), offset, limit)
    result["items"] = [{"id": row.id, "name": row.name, "code": row.code} for row in result["items"]]
    return result


@router.get("/categories", response_model=Page[SupportCategoryOut])
def categories(search: str = Query("", max_length=100), active: bool | None = True, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("support.view"))):
    query = select(SupportCategory).where(SupportCategory.name.ilike(f"%{search}%"))
    if active is not None:
        query = query.where(SupportCategory.is_active == active)
    return page(db, query.order_by(SupportCategory.name), offset, limit)


@router.post("/categories", response_model=SupportCategoryOut, status_code=201)
def add_category(payload: SupportCategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    if db.scalar(select(SupportCategory.id).where(SupportCategory.name == payload.name)):
        raise HTTPException(409, "Support category already exists")
    row = SupportCategory(**payload.model_dump())
    db.add(row)
    db.flush()
    audit(db, user, "support.category.created", "support_category", row.id)
    db.commit()
    return row


@router.put("/categories/{category_id}", response_model=SupportCategoryOut)
def edit_category(category_id: int, payload: SupportCategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    row = get_record(db, SupportCategory, category_id, lock=True)
    if db.scalar(select(SupportCategory.id).where(SupportCategory.name == payload.name, SupportCategory.id != category_id)):
        raise HTTPException(409, "Support category already exists")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    audit(db, user, "support.category.updated", "support_category", row.id)
    db.commit()
    return row


@router.get("/tickets", response_model=Page[TicketOut])
def tickets(queue: Literal["all", "mine", "unassigned", "open", "waiting", "resolved", "closed"] = "all", search: str = Query("", max_length=200),
            client_id: int | None = None, category_id: int | None = None, assigned_to: int | None = None, priority: Priority | None = None, status: TicketStatus | None = None,
            offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("support.view"))):
    query = select(SupportTicket)
    if search:
        query = query.join(Client).where(or_(SupportTicket.subject.ilike(f"%{search}%"), SupportTicket.number.ilike(f"%{search}%"), Client.name.ilike(f"%{search}%")))
    for field, value in (("client_id", client_id), ("category_id", category_id), ("assigned_to", assigned_to), ("priority", priority), ("status", status)):
        if value is not None:
            query = query.where(getattr(SupportTicket, field) == value)
    if queue == "mine":
        query = query.where(SupportTicket.assigned_to == user.id)
    elif queue == "unassigned":
        query = query.where(SupportTicket.assigned_to.is_(None), SupportTicket.status.not_in(["resolved", "closed"]))
    elif queue == "open":
        query = query.where(SupportTicket.status.in_(["open", "assigned", "in_progress"]))
    elif queue in {"waiting", "resolved", "closed"}:
        query = query.where(SupportTicket.status == ("waiting_for_client" if queue == "waiting" else queue))
    return page(db, query.order_by(SupportTicket.updated_at.desc(), SupportTicket.id.desc()), offset, limit)


@router.post("/tickets", response_model=TicketOut, status_code=201)
def create(payload: TicketInput, db: Session = Depends(get_db), user: User = Depends(require_permission("support.create"))):
    row = new_ticket(db, user, payload.model_dump())
    db.commit()
    return row


@router.get("/tickets/{ticket_id}", response_model=TicketOut)
def detail(ticket_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("support.view"))):
    return get_record(db, SupportTicket, ticket_id)


@router.put("/tickets/{ticket_id}", response_model=TicketOut)
def edit(ticket_id: int, payload: TicketInput, db: Session = Depends(get_db), user: User = Depends(require_permission("support.assign"))):
    row = get_record(db, SupportTicket, ticket_id, lock=True)
    if payload.client_id != row.client_id:
        raise HTTPException(422, "Ticket client cannot change; preserve its integration and history")
    category = get_record(db, SupportCategory, payload.category_id)
    if not category.is_active and category.id != row.category_id:
        raise HTTPException(422, "Support category is inactive")
    fields = []
    for field in ["subject", "description", "category_id", "priority"]:
        value = getattr(payload, field)
        if value != getattr(row, field):
            fields.append(field)
            setattr(row, field, value)
    assign_ticket(db, user, row, payload.assigned_to)
    if fields:
        ticket_event(db, user, row, "updated", fields=fields)
    db.commit()
    return row


@router.put("/tickets/{ticket_id}/assignment", response_model=TicketOut)
def assignment(ticket_id: int, payload: AssignmentInput, db: Session = Depends(get_db), user: User = Depends(require_permission("support.assign"))):
    row = assign_ticket(db, user, get_record(db, SupportTicket, ticket_id, lock=True), payload.assigned_to)
    db.commit()
    return row


@router.patch("/tickets/{ticket_id}/status", response_model=TicketOut)
def transition(ticket_id: int, payload: StatusInput, db: Session = Depends(get_db), user: User = Depends(require_permission("support.reply"))):
    row = change_status(db, user, get_record(db, SupportTicket, ticket_id, lock=True), payload.status)
    db.commit()
    return row


@router.get("/tickets/{ticket_id}/messages", response_model=Page[MessageOut])
def messages(ticket_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("support.view"))):
    get_record(db, SupportTicket, ticket_id)
    return page(db, select(TicketMessage).where(TicketMessage.ticket_id == ticket_id).order_by(TicketMessage.id.desc()), offset, limit)


@router.post("/tickets/{ticket_id}/messages", response_model=MessageOut, status_code=201)
def reply(ticket_id: int, payload: MessageInput, db: Session = Depends(get_db), user: User = Depends(require_permission("support.reply"))):
    row = add_message(db, user, get_record(db, SupportTicket, ticket_id, lock=True), payload.content, internal=payload.is_internal)
    db.commit()
    return row
