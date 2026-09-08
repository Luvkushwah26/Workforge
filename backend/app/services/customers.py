from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, update

from app.auth.permissions import ensure_permission
from app.models.customers import Client, ClientContact, FollowUp, Lead, Opportunity, Product, client_number
from app.models.user import User
from app.services.events import activity, audit, notify


def get_record(db, model, record_id, *, lock=False):
    query = select(model).where(model.id == record_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = db.scalar(query)
    if row is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return row


def editable_client(db, client_id):
    row = get_record(db, Client, client_id, lock=True)
    if row.status == "archived":
        raise HTTPException(409, "Restore this archived client before making changes")
    return row


def validate_links(db, values):
    for field, model in (("account_manager_id", User), ("assigned_to", User), ("product_id", Product), ("lead_id", Lead), ("client_id", Client), ("opportunity_id", Opportunity)):
        value = values.get(field)
        if value is None:
            continue
        row = db.get(model, value)
        if row is None or (model is User and not row.is_active) or (model is Client and row.status == "archived"):
            raise HTTPException(422, [{"loc": ["body", field], "msg": "Referenced record is missing or inactive", "type": "value_error"}])


def create_client(db, actor, values):
    validate_links(db, values)
    number = db.scalar(client_number.next_value())
    row = Client(**values, code=f"CG-{number:04d}", created_by=actor.id)
    db.add(row)
    db.flush()
    activity(db, actor, "client", row.id, "created", code=row.code)
    return row


def set_primary_contact(db, client_id, values):
    # All contact writes lock the parent, preventing concurrent primary changes.
    if values.get("is_primary"):
        db.execute(update(ClientContact).where(ClientContact.client_id == client_id).values(is_primary=False))
        db.flush()


def update_record(db, actor, row, values, entity):
    validate_links(db, values)
    fields = [key for key, value in values.items() if getattr(row, key) != value]
    for key, value in values.items():
        setattr(row, key, value)
    if fields:
        activity(db, actor, entity, row.id, "updated", fields=fields)
    return row


def sales_event(db, actor, row, entity, action, previous_assignee=None):
    event = activity(db, actor, entity, row.id, action, stage=row.stage)
    if row.assigned_to and row.assigned_to != previous_assignee:
        notify(db, row.assigned_to, "crm.assignment", "Sales record assigned", row.name if entity == "lead" else row.title,
               entity, row.id, f"crm.assignment:{event.id}")


def convert_lead(db, actor, lead_id):
    ensure_permission(db, actor, "clients.create")
    row = get_record(db, Lead, lead_id, lock=True)
    if row.converted_client_id:
        return get_record(db, Client, row.converted_client_id)
    client = create_client(db, actor, {"name": row.organization or row.name, "email": row.email,
        "phone": row.phone, "account_manager_id": row.assigned_to, "notes": row.notes, "status": "active"})
    db.add(ClientContact(client_id=client.id, name=row.name, email=row.email, phone=row.phone, is_primary=True))
    row.converted_client_id = client.id
    row.converted_at = datetime.now(timezone.utc)
    row.stage = "won"
    # Preserve opportunity history and add the newly established customer link.
    db.execute(update(Opportunity).where(Opportunity.lead_id == row.id, Opportunity.client_id.is_(None)).values(client_id=client.id))
    activity(db, actor, "lead", row.id, "converted", client_id=client.id, client_code=client.code)
    activity(db, actor, "client", client.id, "lead.converted", lead_id=row.id)
    audit(db, actor, "lead.converted", "lead", row.id, client_id=client.id)
    return client


def notify_due_followups(db, now=None, limit=100):
    now = now or datetime.now(timezone.utc)
    count = 0
    # Bounded scans use due/status indexes. Dedupe keys make repeated jobs safe.
    rows = db.scalars(select(FollowUp).where(FollowUp.status == "pending", FollowUp.due_at <= now, FollowUp.reminder_sent_for.is_distinct_from(FollowUp.due_at)).order_by(FollowUp.due_at).limit(limit).with_for_update(skip_locked=True)).all()
    for row in rows:
        entity, entity_id = ("lead", row.lead_id) if row.lead_id else ("opportunity", row.opportunity_id)
        notify(db, row.assigned_to, "crm.followup", "Follow-up due", row.subject, entity, entity_id,
               f"crm.followup:{entity}:{entity_id}:{row.due_at.isoformat()}")
        row.reminder_sent_for = row.due_at
        count += 1
    leads = db.scalars(select(Lead).where(Lead.next_follow_up <= now, Lead.assigned_to.is_not(None), Lead.stage.not_in(["won", "lost"]), Lead.reminder_sent_for.is_distinct_from(Lead.next_follow_up)).order_by(Lead.next_follow_up).limit(limit).with_for_update(skip_locked=True)).all()
    for lead in leads:
        notify(db, lead.assigned_to, "crm.followup", "Follow-up due", lead.name, "lead", lead.id,
               f"crm.followup:lead:{lead.id}:{lead.next_follow_up.isoformat()}")
        lead.reminder_sent_for = lead.next_follow_up
        count += 1
    return count


def page(db, query, offset, limit):
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    return {"items": db.scalars(query.offset(offset).limit(limit)).all(), "total": total, "offset": offset, "limit": limit}
