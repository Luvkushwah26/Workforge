from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.permissions import effective_permissions, require_permission
from app.database import get_db
from app.models.customers import Client, ClientContact, ClientInstallation, ClientNote, Product
from app.models.user import User
from app.schemas.customers import ClientInput, ClientOut, ContactInput, ContactOut, InstallationInput, InstallationOut, NoteInput, NoteOut, Page, ProductInput, ProductOut
from app.services.customers import create_client, editable_client, get_record, page, set_primary_contact, update_record, validate_links
from app.services.events import activity, audit

router = APIRouter(tags=["clients"])


@router.get("/clients", response_model=Page[ClientOut])
def clients(search: str = Query("", max_length=200), status: Literal["active", "inactive", "archived"] | None = None,
            account_manager_id: int | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100),
            db: Session = Depends(get_db), user: User = Depends(require_permission("clients.view"))):
    query = select(Client)
    if search:
        pattern = f"%{search}%"
        query = query.where(or_(Client.name.ilike(pattern), Client.code.ilike(pattern), Client.email.ilike(pattern), Client.phone.ilike(pattern)))
    if status:
        query = query.where(Client.status == status)
    else:
        query = query.where(Client.status != "archived")
    if account_manager_id:
        query = query.where(Client.account_manager_id == account_manager_id)
    return page(db, query.order_by(Client.id.desc()), offset, limit)


@router.post("/clients", response_model=ClientOut, status_code=201)
def new_client(payload: ClientInput, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.create"))):
    row = create_client(db, user, payload.model_dump())
    db.commit()
    return row


@router.get("/clients/{client_id}", response_model=ClientOut)
def client_detail(client_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.view"))):
    return get_record(db, Client, client_id)


@router.put("/clients/{client_id}", response_model=ClientOut)
def edit_client(client_id: int, payload: ClientInput, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.edit"))):
    row = update_record(db, user, editable_client(db, client_id), payload.model_dump(), "client")
    db.commit()
    return row


@router.post("/clients/{client_id}/archive", response_model=ClientOut)
def archive_client(client_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.delete"))):
    row = get_record(db, Client, client_id, lock=True)
    if row.status != "archived":
        row.status = "archived"
        activity(db, user, "client", row.id, "archived")
        audit(db, user, "client.archived", "client", row.id)
    db.commit()
    return row


@router.post("/clients/{client_id}/restore", response_model=ClientOut)
def restore_client(client_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.delete"))):
    row = get_record(db, Client, client_id, lock=True)
    if row.status == "archived":
        row.status = "active"
        activity(db, user, "client", row.id, "restored")
        audit(db, user, "client.restored", "client", row.id)
    db.commit()
    return row


@router.get("/clients/{client_id}/contacts", response_model=Page[ContactOut])
def contacts(client_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("clients.view"))):
    get_record(db, Client, client_id)
    return page(db, select(ClientContact).where(ClientContact.client_id == client_id).order_by(ClientContact.is_primary.desc(), ClientContact.id), offset, limit)


@router.post("/clients/{client_id}/contacts", response_model=ContactOut, status_code=201)
def add_contact(client_id: int, payload: ContactInput, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.edit"))):
    editable_client(db, client_id)
    set_primary_contact(db, client_id, payload.model_dump())
    row = ClientContact(client_id=client_id, **payload.model_dump())
    db.add(row)
    db.flush()
    activity(db, user, "client", client_id, "contact.created", contact_id=row.id)
    db.commit()
    return row


@router.put("/clients/{client_id}/contacts/{contact_id}", response_model=ContactOut)
def edit_contact(client_id: int, contact_id: int, payload: ContactInput, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.edit"))):
    editable_client(db, client_id)
    row = get_record(db, ClientContact, contact_id)
    if row.client_id != client_id:
        raise HTTPException(404, "Contact not found")
    set_primary_contact(db, client_id, payload.model_dump())
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    activity(db, user, "client", client_id, "contact.updated", contact_id=row.id)
    db.commit()
    return row


@router.delete("/clients/{client_id}/contacts/{contact_id}", status_code=204)
def delete_contact(client_id: int, contact_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.edit"))):
    editable_client(db, client_id)
    row = get_record(db, ClientContact, contact_id)
    if row.client_id != client_id:
        raise HTTPException(404, "Contact not found")
    activity(db, user, "client", client_id, "contact.deleted", contact_id=row.id)
    db.delete(row)
    db.commit()


@router.get("/products", response_model=Page[ProductOut])
def products(search: str = Query("", max_length=120), active: bool | None = True, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not effective_permissions(db, user).intersection({"clients.view", "crm.view", "support.view", "subscriptions.view", "settings.manage"}):
        raise HTTPException(403, "Product catalog permission required")
    query = select(Product).where(Product.name.ilike(f"%{search}%"))
    if active is not None:
        query = query.where(Product.is_active == active)
    return page(db, query.order_by(Product.name, Product.id), offset, limit)


def product_name_available(db, name, exclude=None):
    query = select(Product.id).where(func.lower(Product.name) == name.lower())
    if exclude:
        query = query.where(Product.id != exclude)
    if db.scalar(query):
        raise HTTPException(409, "Product name already exists")


@router.post("/products", response_model=ProductOut, status_code=201)
def add_product(payload: ProductInput, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    product_name_available(db, payload.name)
    row = Product(**payload.model_dump())
    db.add(row)
    db.flush()
    audit(db, user, "product.created", "product", row.id)
    db.commit()
    return row


@router.put("/products/{product_id}", response_model=ProductOut)
def edit_product(product_id: int, payload: ProductInput, db: Session = Depends(get_db), user: User = Depends(require_permission("settings.manage"))):
    row = get_record(db, Product, product_id, lock=True)
    product_name_available(db, payload.name, row.id)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    audit(db, user, "product.updated", "product", row.id)
    db.commit()
    return row


@router.get("/clients/{client_id}/installations", response_model=Page[InstallationOut])
def installations(client_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("clients.view"))):
    get_record(db, Client, client_id)
    return page(db, select(ClientInstallation).where(ClientInstallation.client_id == client_id).order_by(ClientInstallation.id.desc()), offset, limit)


@router.post("/clients/{client_id}/installations", response_model=InstallationOut, status_code=201)
def add_installation(client_id: int, payload: InstallationInput, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.edit"))):
    editable_client(db, client_id)
    validate_links(db, payload.model_dump())
    row = ClientInstallation(client_id=client_id, **payload.model_dump())
    db.add(row)
    db.flush()
    activity(db, user, "client", client_id, "installation.created", installation_id=row.id, product_id=row.product_id)
    db.commit()
    return row


@router.put("/clients/{client_id}/installations/{installation_id}", response_model=InstallationOut)
def edit_installation(client_id: int, installation_id: int, payload: InstallationInput, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.edit"))):
    editable_client(db, client_id)
    row = get_record(db, ClientInstallation, installation_id)
    if row.client_id != client_id:
        raise HTTPException(404, "Installation not found")
    validate_links(db, payload.model_dump())
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    activity(db, user, "client", client_id, "installation.updated", installation_id=row.id)
    db.commit()
    return row


@router.get("/clients/{client_id}/notes", response_model=Page[NoteOut])
def notes(client_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("clients.view"))):
    get_record(db, Client, client_id)
    return page(db, select(ClientNote).where(ClientNote.client_id == client_id).order_by(ClientNote.id.desc()), offset, limit)


@router.post("/clients/{client_id}/notes", response_model=NoteOut, status_code=201)
def add_note(client_id: int, payload: NoteInput, db: Session = Depends(get_db), user: User = Depends(require_permission("clients.edit"))):
    editable_client(db, client_id)
    row = ClientNote(client_id=client_id, author_id=user.id, content=payload.content)
    db.add(row)
    db.flush()
    activity(db, user, "client", client_id, "note.created", note_id=row.id)
    db.commit()
    return row
