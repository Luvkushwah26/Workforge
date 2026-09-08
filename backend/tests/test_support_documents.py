import json
from datetime import datetime, timedelta, timezone

import pytest
from alembic import command
from sqlalchemy import func, select, text

from app.models.attachment import Attachment
from app.models.documents import Document
from app.models.platform import ActivityLog, AuditLog, Notification, Permission, Role, RolePermission
from app.models.support import IntegrationCredential, SupportCategory, SupportTicket
from app.services.storage import safe_path
from app.utils.migrations import alembic_config


@pytest.fixture
def customer(client, headers):
    response = client.post("/clients", headers=headers["admin"], json={"name": "Synthetic support client"})
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def ticket(client, headers, customer, db):
    category_id = db.scalar(select(SupportCategory.id).where(SupportCategory.name == "General"))
    response = client.post("/support/tickets", headers=headers["member"], json={"client_id": customer["id"], "category_id": category_id, "subject": "Synthetic panel issue", "description": "Synthetic issue detail"})
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def integration(client, headers, customer):
    response = client.post(f"/clients/{customer['id']}/integration-credentials", headers=headers["admin"], json={"name": "Synthetic test installation"})
    assert response.status_code == 201
    issued = response.json()
    return issued, {"Authorization": "Bearer " + issued["api_key"]}


def test_ticket_workflow_rbac_queues_and_events(client, headers, users, ticket, db):
    tid = ticket["id"]
    h = headers["manager"]
    assert ticket["number"].startswith("WF-") and ticket["sla_due_at"]
    assert client.put(f"/support/tickets/{tid}/assignment", headers=headers["member"], json={"assigned_to": users["member"].id}).status_code == 403
    for role in ["manager", "member"]:
        assigned = client.put(f"/support/tickets/{tid}/assignment", headers=h, json={"assigned_to": users[role].id})
        assert assigned.status_code == 200 and assigned.json()["assigned_to"] == users[role].id
    assert client.get("/support/tickets?queue=mine", headers=headers["member"]).json()["total"] == 1
    assert client.get("/support/tickets?queue=unassigned", headers=h).json()["total"] == 0
    assert client.patch(f"/support/tickets/{tid}/status", headers=h, json={"status": "closed"}).status_code == 409
    assert client.patch(f"/support/tickets/{tid}/status", headers=headers["member"], json={"status": "resolved"}).status_code == 403
    for value in ["in_progress", "waiting_for_client", "resolved", "closed", "open"]:
        response = client.patch(f"/support/tickets/{tid}/status", headers=h, json={"status": value})
        assert response.status_code == 200, response.text
        assert bool(response.json()["resolved_at"]) == (value in {"resolved", "closed"})
    reply = client.post(f"/support/tickets/{tid}/messages", headers=h, json={"content": "Public staff reply"})
    assert reply.status_code == 201
    assert client.get(f"/support/tickets/{tid}", headers=h).json()["first_response_at"]
    assert client.get("/support/tickets?search=Synthetic&limit=1", headers=h).json()["total"] == 1
    assert client.get("/support/tickets?limit=1000", headers=h).status_code == 422
    assert db.scalar(select(func.count(Notification.id)).where(Notification.entity_type == "support_ticket")) > 0
    assert db.scalar(select(func.count(ActivityLog.id)).where(ActivityLog.entity_type == "support_ticket")) > 0
    # Revoking the legacy member role permission must deny the same user on server.
    rid = db.scalar(select(Role.id).where(Role.name == "member"))
    pid = db.scalar(select(Permission.id).where(Permission.code == "support.view"))
    db.query(RolePermission).filter_by(role_id=rid, permission_id=pid).delete()
    db.commit()
    assert client.get(f"/support/tickets/{tid}", headers=headers["member"]).status_code == 403
    assert client.get("/support/tickets", headers=headers["member"]).status_code == 403


def test_external_idempotency_credentials_and_private_notes(client, headers, customer, integration, db):
    issued, auth = integration
    payload = {"external_client_id": customer["code"], "request_id": "synthetic-request-1", "subject": "Integration issue", "description": "Public request"}
    path = "/integrations/classguru/tickets"
    first = client.post(path, headers=auth, json=payload)
    assert first.status_code == 201, first.text
    tid = first.json()["id"]
    assert client.post(path, headers=auth, json=payload).json()["id"] == tid
    assert client.post(path, headers=auth, json=payload).headers["Idempotent-Replay"] == "true"
    assert client.post(path, headers=auth, json={**payload, "subject": "Changed payload"}).status_code == 409
    assert db.scalar(select(func.count(SupportTicket.id))) == 1
    assert client.post(path, json=payload).status_code == 401
    assert client.post(path, headers={"Authorization": "Bearer invalid-synthetic-credential"}, json=payload).status_code == 401
    assert client.post(path, headers=auth, json={**payload, "external_client_id": "CG-UNKNOWN"}).status_code == 403
    assert client.post(path, headers=auth, json={**payload, "request_id": "another", "priority": "invalid"}).status_code == 422
    assert client.post(path, headers=auth, json={**payload, "source_metadata": {"api_key": "must not be submitted"}}).status_code == 422
    assert client.post(f"/support/tickets/{tid}/messages", headers=headers["manager"], json={"content": "PRIVATE STAFF NOTE", "is_internal": True}).status_code == 201
    assert client.post(f"/support/tickets/{tid}/messages", headers=headers["manager"], json={"content": "Visible response"}).status_code == 201
    public = client.get(f"{path}/{tid}/messages", headers=auth)
    assert public.status_code == 200 and public.json()["total"] == 1
    assert "PRIVATE STAFF NOTE" not in public.text and "is_internal" not in public.text
    assert "PRIVATE STAFF NOTE" not in client.get(f"{path}/{tid}", headers=auth).text
    assert client.post(f"{path}/{tid}/messages", headers=auth, json={"content": "Public customer reply", "is_internal": True}).status_code == 422
    assert client.post(f"{path}/{tid}/messages", headers=auth, json={"content": "Public customer reply"}).status_code == 201
    normal = client.get(f"/clients/{customer['id']}/integration-credentials", headers=headers["admin"])
    assert "api_key" not in normal.text and "secret_hash" not in normal.text
    stored = db.get(IntegrationCredential, issued["id"])
    assert issued["api_key"] not in stored.secret_hash
    for log in db.scalars(select(AuditLog)).all():
        assert issued["api_key"] not in json.dumps(log.details)
    rotated = client.post(f"/clients/{customer['id']}/integration-credentials/{issued['id']}/rotate", headers=headers["admin"])
    assert rotated.status_code == 201
    fresh_auth = {"Authorization": "Bearer " + rotated.json()["api_key"]}
    assert client.post(path, headers=auth, json=payload).status_code == 401
    assert client.post(path, headers=fresh_auth, json=payload).json()["id"] == tid
    assert client.post(f"/clients/{customer['id']}/integration-credentials/{rotated.json()['id']}/revoke", headers=headers["admin"]).status_code == 200
    assert client.post(path, headers=fresh_auth, json=payload).status_code == 401


def test_external_expiry_archival_rate_limit_and_cross_client_files(client, headers, customer, ticket, integration, db):
    issued, auth = integration
    other = client.post("/clients", headers=headers["admin"], json={"name": "Another client"}).json()
    category_id = ticket["category_id"]
    another = client.post("/support/tickets", headers=headers["admin"], json={"client_id": other["id"], "category_id": category_id, "subject": "Other account", "description": "Not accessible"}).json()
    assert client.get(f"/integrations/classguru/tickets/{another['id']}", headers=auth).status_code == 404
    doc = client.post("/documents", headers=headers["manager"], data={"entity_type": "support_ticket", "entity_id": ticket["id"], "is_internal": "true"}, files={"file": ("private.txt", b"private staff file", "text/plain")})
    assert doc.status_code == 201, doc.text
    did = doc.json()["id"]
    assert client.get(f"/integrations/classguru/tickets/{ticket['id']}/attachments", headers=auth).json()["total"] == 0
    assert client.get(f"/integrations/classguru/tickets/{ticket['id']}/attachments/{did}/download", headers=auth).status_code == 404
    upload = client.post(f"/integrations/classguru/tickets/{ticket['id']}/attachments", headers=auth, files={"file": ("public.txt", b"public attachment", "text/plain")})
    assert upload.status_code == 201, upload.text
    did = upload.json()["id"]
    assert "stored_filename" not in upload.text and "details" not in upload.text
    assert client.get(f"/integrations/classguru/tickets/{ticket['id']}/attachments/{did}/download", headers=auth).content == b"public attachment"
    assert client.get(f"/integrations/classguru/tickets/{another['id']}/attachments/{did}/download", headers=auth).status_code == 404
    cred = db.get(IntegrationCredential, issued["id"])
    cred.expires_at = datetime.now(timezone.utc)-timedelta(seconds=1)
    db.commit()
    assert client.get(f"/integrations/classguru/tickets/{ticket['id']}", headers=auth).status_code == 401
    cred.expires_at = None
    cred.rate_window = datetime.now(timezone.utc)
    cred.request_count = 120
    db.commit()
    assert client.get(f"/integrations/classguru/tickets/{ticket['id']}", headers=auth).status_code == 429
    cred.request_count = 0
    db.commit()
    client.post(f"/clients/{customer['id']}/archive", headers=headers["admin"])
    assert client.get(f"/integrations/classguru/tickets/{ticket['id']}", headers=auth).status_code == 401


def test_document_legacy_routes_permissions_and_upload_validation(client, headers, users, project, customer, db, monkeypatch):
    from app.config import settings
    from app.services import storage
    tid = client.post("/tasks/", headers=headers["member"], json={"title": "File test", "project_id": project.id}).json()["id"]
    upload = client.post(f"/tasks/{tid}/attachments", headers=headers["member"], files={"file": ("../../safe.txt", b"hello file", "text/plain")})
    assert upload.status_code == 201, upload.text
    aid = upload.json()["id"]
    assert upload.json()["original_filename"] == "safe.txt"
    legacy = db.get(Attachment, aid)
    document = db.scalar(select(Document).where(Document.legacy_attachment_id == aid))
    assert document and document.stored_filename == legacy.stored_filename
    saved = storage.safe_path(document.stored_filename)
    assert saved.read_bytes() == b"hello file"
    assert client.get(f"/attachments/{aid}/download", headers=headers["member"]).content == b"hello file"
    assert client.get(f"/uploads/{legacy.stored_filename}").status_code == 401
    assert client.get(f"/uploads/{legacy.stored_filename}", headers=headers["admin"]).content == b"hello file"
    assert client.get(f"/documents/{document.id}/download").status_code == 401
    assert client.get(f"/documents/{document.id}/download", headers=headers["member"]).content == b"hello file"
    client_doc = client.post("/documents", headers=headers["manager"], data={"entity_type": "client", "entity_id": customer["id"]}, files={"file": ("client.txt", b"account document", "text/plain")})
    assert client_doc.status_code == 201
    assert client.get(f"/documents/{client_doc.json()['id']}/download", headers=headers["member"]).status_code == 403
    assert client.delete(f"/documents/{client_doc.json()['id']}", headers=headers["member"]).status_code == 403
    assert client.delete(f"/documents/{document.id}", headers=headers["member"]).status_code == 204
    assert db.get(Attachment, aid) is None
    assert saved.is_file()  # deliberate retention; metadata remains available for recovery
    assert client.get(f"/documents/{document.id}/download", headers=headers["admin"]).status_code == 404
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    for filename, content, kind in [("run.exe", b"bad", "application/octet-stream"), ("fake.pdf", b"not pdf", "application/pdf"), ("script.txt", b"alert(1)", "text/javascript"), ("huge.txt", b"x" * (1024*1024+1), "text/plain")]:
        response = client.post(f"/tasks/{tid}/attachments", headers=headers["member"], files={"file": (filename, content, kind)})
        assert response.status_code == 400
    for filename in ["../secret", "C:\\secret.txt", "sub/file.txt"]:
        with pytest.raises(Exception) as error:
            safe_path(filename)
        assert error.value.status_code == 400


def test_m4_upgrade_preserves_legacy_file_and_metadata(db_engine, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session
    from app.auth.security import create_access_token
    from app.database import get_db
    from app.services import storage
    from app.routers import attachments
    import app.main as main
    config = alembic_config()
    stamp = "2025-03-01T10:00:00+00:00"
    with db_engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0004_customers_crm")
        connection.execute(text("INSERT INTO users (id,name,username,email,hashed_password,role,is_active) VALUES (42,'Synthetic','legacy','legacy@example.com','unused','member',1)"))
        connection.execute(text("INSERT INTO projects (id,name,created_by) VALUES (21,'Legacy',42)"))
        connection.execute(text("INSERT INTO tasks (id,title,project_id,created_by,status,priority) VALUES (7,'Legacy',21,42,'todo','medium')"))
        connection.execute(text("INSERT INTO attachments (id,task_id,uploaded_by,stored_filename,original_filename,file_type,file_size,created_at) VALUES (8,7,42,'retained.txt','Original.txt','text/plain',12,:stamp)"), {"stamp": stamp})
        (tmp_path/"retained.txt").write_bytes(b"retained V1!")
        command.upgrade(config, "head")
        row = connection.execute(text("SELECT * FROM documents WHERE legacy_attachment_id=8")).mappings().one()
        assert row["original_filename"] == "Original.txt" and row["stored_filename"] == "retained.txt"
        assert row["size"] == 12 and row["content_type"] == "text/plain" and row["uploaded_by"] == 42
        assert row["created_at"].isoformat() == stamp
        assert row["entity_type"] == "task" and row["entity_id"] == 7
        assert connection.scalar(text("SELECT count(*) FROM attachments")) == 1
    monkeypatch.setattr(main, "engine", db_engine)
    monkeypatch.setattr(storage, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(attachments, "UPLOAD_DIR", tmp_path)
    def session():
        with Session(db_engine) as db:
            yield db
    main.app.dependency_overrides[get_db] = session
    try:
        with TestClient(main.app) as test_client:
            h = {"Authorization": "Bearer " + create_access_token({"sub": "42"})}
            assert test_client.get("/attachments/8/download", headers=h).content == b"retained V1!"
            assert test_client.get(f"/documents/{row['id']}/download", headers=h).content == b"retained V1!"
    finally:
        main.app.dependency_overrides.clear()


def test_project_deletion_retains_file_inventory_and_project_lookup_is_bounded(client, headers, project, db):
    from app.services.storage import safe_path
    h = headers["admin"]
    tid = client.post("/tasks/", headers=h, json={"title": "Retain cascade file", "project_id": project.id}).json()["id"]
    result = client.post(f"/tasks/{tid}/attachments", headers=h, files={"file": ("cascade.txt", b"retained inventory", "text/plain")})
    assert result.status_code == 201
    document = db.scalar(select(Document).where(Document.legacy_attachment_id == result.json()["id"]))
    did = document.id
    path = safe_path(document.stored_filename)
    listing = client.get("/projects/?search=V2&limit=1", headers=h)
    assert listing.status_code == 200 and len(listing.json()) == 1 and listing.headers["X-Total-Count"] == "1"
    assert client.delete(f"/projects/{project.id}", headers=h).status_code == 204
    assert db.get(Document, did).deleted_at is not None
    assert path.read_bytes() == b"retained inventory"
    assert client.get(f"/documents/{did}/download", headers=h).status_code == 404


def test_new_assignment_sends_one_notification_and_non_owner_cannot_remove_staff_file(client, headers, users, customer, db):
    h = headers["admin"]
    category_id = db.scalar(select(SupportCategory.id).where(SupportCategory.name == "General"))
    ticket = client.post("/support/tickets", headers=h, json={"client_id": customer["id"], "category_id": category_id,
        "subject": "Single assignment event", "description": "Synthetic", "assigned_to": users["member"].id})
    assert ticket.status_code == 201
    tid = ticket.json()["id"]
    assert db.scalar(select(func.count(Notification.id)).where(Notification.entity_type == "support_ticket", Notification.entity_id == tid)) == 1
    document = client.post("/documents", headers=h, data={"entity_type": "support_ticket", "entity_id": tid}, files={"file": ("staff.txt", b"synthetic", "text/plain")})
    assert document.status_code == 201
    assert client.delete(f"/documents/{document.json()['id']}", headers=headers["member"]).status_code == 403
    assert client.delete(f"/documents/{document.json()['id']}", headers=headers["manager"]).status_code == 204
