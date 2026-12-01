from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.permissions import require_permission
from app.database import get_db
from app.models.customers import Client
from app.models.documents import Document
from app.models.support import IntegrationCredential, TicketMessage
from app.models.user import User
from app.schemas.customers import Page
from app.schemas.support import CredentialInput, CredentialIssued, CredentialOut, ExternalDocumentOut, ExternalMessageInput, ExternalMessageOut, ExternalTicketInput, ExternalTicketOut
from app.services.customers import get_record, page
from app.services.documents import upload_document
from app.services.events import audit
from app.services.storage import download_file
from app.services.support import add_message, create_external_ticket, external_ticket, integration_identity, issue_credential

router = APIRouter(tags=["ClassGuru integration"])


@router.get("/clients/{client_id}/integration-credentials", response_model=Page[CredentialOut])
def credentials(client_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    get_record(db, Client, client_id)
    return page(db, select(IntegrationCredential).where(IntegrationCredential.client_id == client_id).order_by(IntegrationCredential.id.desc()), offset, limit)


@router.post("/clients/{client_id}/integration-credentials", response_model=CredentialIssued, status_code=201)
def create_credential(client_id: int, payload: CredentialInput, response: Response, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    row, key = issue_credential(db, user, client_id, payload.name, payload.expires_at)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {**CredentialOut.model_validate(row).model_dump(), "api_key": key}


def credential_for_client(db, client_id, credential_id):
    row = get_record(db, IntegrationCredential, credential_id, lock=True)
    if row.client_id != client_id:
        raise HTTPException(404, "Credential not found")
    return row


@router.post("/clients/{client_id}/integration-credentials/{credential_id}/revoke", response_model=CredentialOut)
def revoke(client_id: int, credential_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    row = credential_for_client(db, client_id, credential_id)
    if row.is_active:
        row.is_active = False
        audit(db, user, "integration.credential.revoked", "client", client_id, credential_id=row.id)
    db.commit()
    return row


@router.post("/clients/{client_id}/integration-credentials/{credential_id}/rotate", response_model=CredentialIssued, status_code=201)
def rotate(client_id: int, credential_id: int, response: Response, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    old = credential_for_client(db, client_id, credential_id)
    if not old.is_active:
        raise HTTPException(409, "This credential was already revoked or rotated")
    row, key = issue_credential(db, user, client_id, old.name, old.expires_at)
    old.is_active = False
    audit(db, user, "integration.credential.rotated", "client", client_id, old_credential_id=old.id, new_credential_id=row.id)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {**CredentialOut.model_validate(row).model_dump(), "api_key": key}


@router.post("/integrations/classguru/tickets", response_model=ExternalTicketOut, status_code=201)
def submit_ticket(payload: ExternalTicketInput, response: Response, identity: dict = Depends(integration_identity), db: Session = Depends(get_db)):
    row, created = create_external_ticket(db, identity, payload)
    db.commit()
    response.status_code = 201 if created else 200
    response.headers["Idempotent-Replay"] = "false" if created else "true"
    response.headers["Cache-Control"] = "no-store"
    return row


@router.get("/integrations/classguru/tickets/{ticket_id}", response_model=ExternalTicketOut)
def ticket_status(ticket_id: int, identity: dict = Depends(integration_identity), db: Session = Depends(get_db)):
    return external_ticket(db, identity, ticket_id)


@router.get("/integrations/classguru/tickets/{ticket_id}/messages", response_model=Page[ExternalMessageOut])
def public_messages(ticket_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), identity: dict = Depends(integration_identity), db: Session = Depends(get_db)):
    row = external_ticket(db, identity, ticket_id)
    return page(db, select(TicketMessage).where(TicketMessage.ticket_id == row.id, TicketMessage.is_internal.is_(False)).order_by(TicketMessage.id), offset, limit)


@router.post("/integrations/classguru/tickets/{ticket_id}/messages", response_model=ExternalMessageOut, status_code=201)
def public_reply(ticket_id: int, payload: ExternalMessageInput, identity: dict = Depends(integration_identity), db: Session = Depends(get_db)):
    row = add_message(db, None, external_ticket(db, identity, ticket_id), payload.content, source="classguru")
    db.commit()
    return row


@router.get("/integrations/classguru/tickets/{ticket_id}/attachments", response_model=Page[ExternalDocumentOut])
def public_attachments(ticket_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), identity: dict = Depends(integration_identity), db: Session = Depends(get_db)):
    external_ticket(db, identity, ticket_id)
    return page(db, select(Document).where(Document.entity_type == "support_ticket", Document.entity_id == ticket_id, Document.is_internal.is_(False), Document.deleted_at.is_(None)).order_by(Document.id), offset, limit)


@router.post("/integrations/classguru/tickets/{ticket_id}/attachments", response_model=ExternalDocumentOut, status_code=201)
async def upload_attachment(ticket_id: int, file: UploadFile, identity: dict = Depends(integration_identity), db: Session = Depends(get_db)):
    row = external_ticket(db, identity, ticket_id)
    if row.status in {"resolved", "closed"}:
        raise HTTPException(409, "Reopen the ticket before attaching files")
    return await upload_document(db, None, file, "support_ticket", ticket_id, is_internal=False, external=True)


@router.get("/integrations/classguru/tickets/{ticket_id}/attachments/{document_id}/download")
def download_attachment(ticket_id: int, document_id: int, identity: dict = Depends(integration_identity), db: Session = Depends(get_db)):
    external_ticket(db, identity, ticket_id)
    row = db.scalar(select(Document).where(Document.id == document_id, Document.entity_type == "support_ticket", Document.entity_id == ticket_id, Document.is_internal.is_(False), Document.deleted_at.is_(None)))
    if not row:
        raise HTTPException(404, "Attachment not found")
    return download_file(row.stored_filename, row.original_filename, row.content_type)
