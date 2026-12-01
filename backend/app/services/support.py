import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.permissions import effective_permissions, ensure_permission
from app.database import get_db
from app.models.customers import Client
from app.models.support import IntegrationCredential, SupportCategory, SupportTicket, TicketMessage, ticket_number
from app.models.user import User
from app.services.customers import get_record
from app.services.events import activity, audit, notify


def validate_assignee(db, user_id):
    if user_id is None:
        return
    user = db.get(User, user_id)
    if not user or not user.is_active or not {"support.view", "support.reply"}.issubset(effective_permissions(db, user)):
        raise HTTPException(422, "Assignee must be an active user with support viewing and reply permissions")


def ticket_event(db, actor, row, action, **details):
    row.updated_at = datetime.now(timezone.utc)
    event = activity(db, actor, "support_ticket", row.id, action, **details)
    recipients = {row.assigned_to, row.created_by} - {None, actor.id if actor else None}
    if action == "assigned":
        recipients = {row.assigned_to} - {None}
    if action in {"assigned", "reply", "internal_note", "status.changed", "attachment"}:
        for recipient in recipients:
            user = db.get(User, recipient)
            if user and user.is_active and "support.view" in effective_permissions(db, user):
                notify(db, recipient, "support." + action, "Support: " + action.replace(".", " ").replace("_", " "), row.subject,
                       "support_ticket", row.id, f"support:{event.id}")
    return event


def new_ticket(db, actor, values, *, source="internal", **extra):
    client = get_record(db, Client, values["client_id"], lock=True)
    if client.status != "active":
        raise HTTPException(409, "Support creation requires an active client")
    category = get_record(db, SupportCategory, values["category_id"])
    if not category.is_active:
        raise HTTPException(422, "Support category is inactive")
    validate_assignee(db, values.get("assigned_to"))
    if actor and values.get("assigned_to"):
        ensure_permission(db, actor, "support.assign")
    number = db.scalar(ticket_number.next_value())
    # Configurable category SLA, shortened for high and urgent incidents.
    hours = max(1, category.sla_hours / {"low": 1, "normal": 1, "high": 2, "urgent": 4}[values.get("priority", "normal")])
    row = SupportTicket(**values, **extra, number=f"WF-{number:05d}", source=source,
        created_by=actor.id if actor else None, status="assigned" if values.get("assigned_to") else "open",
        sla_due_at=datetime.now(timezone.utc) + timedelta(hours=hours))
    db.add(row)
    db.flush()
    ticket_event(db, actor, row, "created", client_id=row.client_id, source=source)
    activity(db, actor, "client", row.client_id, "support.created", ticket_id=row.id, number=row.number)
    if row.assigned_to:
        ticket_event(db, actor, row, "assigned", assigned_to=row.assigned_to)
    return row


def assign_ticket(db, actor, row, assigned_to):
    validate_assignee(db, assigned_to)
    if row.assigned_to != assigned_to:
        previous = row.assigned_to
        row.assigned_to = assigned_to
        if row.status in {"open", "assigned"}:
            row.status = "assigned" if assigned_to else "open"
        ticket_event(db, actor, row, "assigned", previous_assignee=previous, assigned_to=assigned_to)
    return row


def change_status(db, actor, row, status):
    if row.status == status:
        return row
    if status in {"resolved", "closed"} or row.status in {"resolved", "closed"}:
        ensure_permission(db, actor, "support.close")
    if status == "assigned" and not row.assigned_to:
        raise HTTPException(422, "Assign a support user before choosing Assigned")
    if status == "closed" and row.status != "resolved":
        raise HTTPException(409, "Resolve the ticket before closing it")
    previous = row.status
    row.status = status
    if status == "resolved":
        row.resolved_at = datetime.now(timezone.utc)
    elif status != "closed":
        row.resolved_at = None
    ticket_event(db, actor, row, "status.changed", previous=previous, status=status)
    return row


def add_message(db, actor, row, content, *, internal=False, source="internal"):
    if row.status in {"resolved", "closed"} and not internal:
        raise HTTPException(409, "Reopen the ticket before adding a public reply")
    message = TicketMessage(ticket_id=row.id, author_id=actor.id if actor else None,
                            content=content, is_internal=internal, source=source)
    db.add(message)
    db.flush()
    if actor and not internal and row.first_response_at is None:
        row.first_response_at = datetime.now(timezone.utc)
    if source == "classguru" and row.status == "waiting_for_client":
        row.status = "in_progress"
    ticket_event(db, actor, row, "internal_note" if internal else "reply", message_id=message.id, source=source)
    return message


def issue_credential(db, actor, client_id, name, expires_at=None):
    client = get_record(db, Client, client_id, lock=True)
    if client.status != "active":
        raise HTTPException(409, "Integrations require an active client")
    if expires_at and expires_at <= datetime.now(timezone.utc):
        raise HTTPException(422, "Credential expiry must be in the future")
    public_id, secret = uuid.uuid4().hex, secrets.token_urlsafe(32)
    row = IntegrationCredential(client_id=client_id, name=name, public_id=public_id,
        secret_hash=hashlib.sha256(secret.encode()).hexdigest(), expires_at=expires_at, created_by=actor.id)
    db.add(row)
    db.flush()
    audit(db, actor, "integration.credential.created", "client", client_id, credential_id=row.id)
    return row, f"wfc_{public_id}.{secret}"


def integration_identity(authorization: str | None = Header(None), db: Session = Depends(get_db)):
    unauthorized = HTTPException(401, "Invalid or disabled integration credential", headers={"WWW-Authenticate": "Bearer"})
    if not authorization or not authorization.startswith("Bearer wfc_") or len(authorization) > 200:
        raise unauthorized
    try:
        public_id, secret = authorization.removeprefix("Bearer wfc_").split(".", 1)
    except ValueError:
        raise unauthorized
    row = db.scalar(select(IntegrationCredential).where(IntegrationCredential.public_id == public_id).with_for_update())
    if not row or not hmac.compare_digest(row.secret_hash, hashlib.sha256(secret.encode()).hexdigest()):
        raise unauthorized
    now = datetime.now(timezone.utc)
    client = db.get(Client, row.client_id)
    if not row.is_active or (row.expires_at and row.expires_at <= now) or not client or client.status != "active":
        raise unauthorized
    if not row.rate_window or now - row.rate_window >= timedelta(hours=1):
        row.rate_window, row.request_count = now, 0
    if row.request_count >= 120:
        raise HTTPException(429, "Integration request limit exceeded", headers={"Retry-After": "3600"})
    row.request_count += 1
    row.last_used_at = now
    identity = {"credential_id": row.id, "client_id": row.client_id, "client_code": client.code}
    # Persist throttling even if subsequent payload/business validation fails.
    db.commit()
    return identity


def external_ticket(db, identity, ticket_id):
    row = db.scalar(select(SupportTicket).where(SupportTicket.id == ticket_id, SupportTicket.client_id == identity["client_id"]).with_for_update())
    if row is None:
        raise HTTPException(404, "Ticket not found")
    return row


def create_external_ticket(db, identity, payload):
    if payload.external_client_id != identity["client_code"]:
        raise HTTPException(403, "Client identifier does not match this integration")
    # Parent lock also serializes retries across rotated credentials for one client.
    client = get_record(db, Client, identity["client_id"], lock=True)
    if client.status != "active":
        raise HTTPException(403, "Client integration is disabled")
    digest = hashlib.sha256(json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    existing = db.scalar(select(SupportTicket).where(SupportTicket.client_id == client.id, SupportTicket.external_request_id == payload.request_id))
    if existing:
        if not hmac.compare_digest(existing.request_digest, digest):
            raise HTTPException(409, "This request_id was already used for a different payload")
        return existing, False
    category = db.scalar(select(SupportCategory).where(SupportCategory.name == payload.category, SupportCategory.is_active.is_(True)))
    if not category:
        raise HTTPException(422, "Unknown or inactive support category")
    row = new_ticket(db, None, {"client_id": client.id, "subject": payload.subject, "description": payload.description,
        "category_id": category.id, "priority": payload.priority}, source="classguru",
        integration_credential_id=identity["credential_id"], external_request_id=payload.request_id, request_digest=digest,
        contact=payload.contact.model_dump(mode="json"), source_metadata={**payload.source_metadata, "domain": payload.domain})
    return row, True
