from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.models.customers import Client, ClientContact, FollowUp, Lead, Opportunity, Product
from app.models.platform import ActivityLog, Notification
from app.services.customers import notify_due_followups


def test_clients_contacts_archive_and_task_link(client, headers, users, project, db):
    h = headers["manager"]
    first = client.post("/clients", headers=h, json={"name": "Example Institute", "account_manager_id": users["manager"].id})
    assert first.status_code == 201, first.text
    cid = first.json()["id"]
    second = client.post("/clients", headers=h, json={"name": "Second Institute"})
    assert second.status_code == 201
    assert second.json()["code"] != first.json()["code"]
    assert first.json()["code"].startswith("CG-")
    assert client.get("/clients?search=Example&limit=1", headers=h).json()["total"] == 1
    for name in ["First contact", "Second contact"]:
        contact = client.post(f"/clients/{cid}/contacts", headers=h, json={"name": name, "is_primary": True})
        assert contact.status_code == 201, contact.text
    contacts = client.get(f"/clients/{cid}/contacts", headers=h).json()["items"]
    assert sum(c["is_primary"] for c in contacts) == 1
    assert contacts[0]["name"] == "Second contact"
    wrong = client.put(f"/clients/{second.json()['id']}/contacts/{contacts[0]['id']}", headers=h, json={"name": "Wrong client"})
    assert wrong.status_code == 404
    task = client.post("/tasks/", headers=h, json={"title": "Client task", "project_id": project.id, "client_id": cid})
    assert task.status_code == 201, task.text
    assert len(client.get(f"/tasks/?client_id={cid}&limit=25", headers=h).json()) == 1
    assert client.post(f"/clients/{cid}/archive", headers=h).status_code == 200
    assert client.get(f"/clients/{cid}", headers=h).json()["status"] == "archived"
    assert client.get("/clients", headers=h).json()["total"] == 1
    assert client.get("/clients?status=archived", headers=h).json()["total"] == 1
    assert client.put(f"/clients/{cid}", headers=h, json={"name": "Cannot unarchive by edit"}).status_code == 409
    assert client.get(f"/tasks/{task.json()['id']}", headers=h).json()["client_id"] == cid
    assert client.post("/tasks/", headers=h, json={"title": "Denied archived link", "project_id": project.id, "client_id": cid}).status_code == 422
    assert client.post(f"/clients/{cid}/restore", headers=h).status_code == 200
    assert client.get("/clients", headers=headers["member"]).status_code == 403
    assert client.post("/clients", headers=headers["member"], json={"name": "Denied"}).status_code == 403
    assert client.get("/clients?limit=1000", headers=h).status_code == 422


def test_products_installations_and_validation(client, headers, db):
    h = headers["admin"]
    assert db.scalar(select(func.count(Product.id))) == 7
    cid = client.post("/clients", headers=h, json={"name": "Installation client"}).json()["id"]
    product = client.post("/products", headers=h, json={"name": "Configurable service"})
    assert product.status_code == 201, product.text
    pid = product.json()["id"]
    assert client.post("/products", headers=h, json={"name": "configurable service"}).status_code == 409
    assert client.post("/products", headers=headers["manager"], json={"name": "Denied"}).status_code == 403
    install = client.post(f"/clients/{cid}/installations", headers=h, json={"product_id": pid, "biometric_enabled": True, "domain": "synthetic.example.com"})
    assert install.status_code == 201, install.text
    assert client.get(f"/clients/{cid}/installations", headers=h).json()["items"][0]["biometric_enabled"]
    assert client.post(f"/clients/{cid}/notes", headers=h, json={"content": "Synthetic account note"}).status_code == 201
    assert client.post("/clients", headers=h, json={"name": "Bad URL", "website": "javascript:alert(1)"}).status_code == 422
    assert client.post("/clients", headers=h, json={"name": "Bad manager", "account_manager_id": 9999999}).status_code == 422


def test_conversion_preserves_lead_contacts_opportunities_and_history(client, headers, users, db):
    h = headers["manager"]
    lead = client.post("/crm/leads", headers=h, json={"name": "Contact Person", "organization": "Conversion Institute", "email": "synthetic@example.com", "assigned_to": users["manager"].id, "expected_value": "12345.67"})
    assert lead.status_code == 201, lead.text
    lid = lead.json()["id"]
    opp = client.post("/crm/opportunities", headers=h, json={"title": "ClassGuru proposal", "lead_id": lid, "expected_value": "12345.67"})
    assert opp.status_code == 201, opp.text
    converted = client.post(f"/crm/leads/{lid}/convert", headers=h)
    assert converted.status_code == 200, converted.text
    cid = converted.json()["id"]
    repeated = client.post(f"/crm/leads/{lid}/convert", headers=h)
    assert repeated.json()["id"] == cid
    assert db.scalar(select(func.count(Client.id))) == 1
    assert db.get(Lead, lid).converted_client_id == cid
    assert db.get(Opportunity, opp.json()["id"]).client_id == cid
    assert db.scalar(select(func.count(ClientContact.id)).where(ClientContact.client_id == cid)) == 1
    assert db.scalar(select(func.count(ActivityLog.id)).where(ActivityLog.entity_type == "lead", ActivityLog.action == "converted")) == 1
    assert client.patch(f"/crm/leads/{lid}/stage", headers=h, json={"stage": "lost"}).status_code == 409
    assert client.get("/crm/leads?stage=won", headers=h).json()["total"] == 1
    assert client.get("/crm/leads", headers=headers["member"]).status_code == 403
    assert client.post(f"/crm/leads/{lid}/convert", headers=headers["member"]).status_code == 403
    assert client.post("/crm/leads", headers=h, json={"name": "Negative value", "expected_value": "-1"}).status_code == 422


def test_followup_worker_is_bounded_deduplicated_and_rescheduled(client, headers, users, db):
    h = headers["admin"]
    now = datetime.now(timezone.utc)
    lid = client.post("/crm/leads", headers=h, json={"name": "Reminder lead"}).json()["id"]
    payload = {"lead_id": lid, "assigned_to": users["manager"].id, "due_at": (now-timedelta(hours=1)).isoformat(), "subject": "Call for demo"}
    response = client.post("/crm/followups", headers=h, json=payload)
    assert response.status_code == 201, response.text
    fid = response.json()["id"]
    assert notify_due_followups(db, now) == 1
    db.flush()
    assert notify_due_followups(db, now) == 0
    assert db.scalar(select(func.count(Notification.id)).where(Notification.type == "crm.followup")) == 1
    payload["due_at"] = (now-timedelta(minutes=30)).isoformat()
    assert client.put(f"/crm/followups/{fid}", headers=h, json=payload).status_code == 200
    assert notify_due_followups(db, now) == 1
    db.flush()
    assert db.scalar(select(func.count(Notification.id)).where(Notification.type == "crm.followup")) == 2
    done = client.patch(f"/crm/followups/{fid}/status", headers=h, json={"status": "completed"})
    assert done.status_code == 200 and done.json()["completed_at"]
    assert client.get("/crm/followups?due=true", headers=h).json()["total"] == 0
    assert db.get(FollowUp, fid).status == "completed"
