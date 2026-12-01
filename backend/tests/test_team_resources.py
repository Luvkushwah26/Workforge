from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select, text

from app.models.platform import ActivityLog, AuditLog, Notification
from app.models.team import Attendance, Employee, LeaveRequest
from app.services import team as service


@pytest.fixture
def clock(monkeypatch):
    current = [datetime(2026, 9, 9, 6, tzinfo=timezone.utc)]
    monkeypatch.setattr(service, "utc_now", lambda: current[0])
    return current


@pytest.fixture
def employee(client, headers, users, clock):
    response = client.post("/employees", headers=headers["admin"], json={"user_id": users["member"].id, "name": "Synthetic employee", "joining_date": "2026-01-01", "department": "Support", "skills": ["Python", "Support"], "notes": "Synthetic restricted HR note"})
    assert response.status_code == 201, response.text
    return response.json()


def test_employee_profiles_identity_permissions_and_retention(client, headers, users, employee):
    h = headers["admin"]
    eid = employee["id"]
    payload = {key: employee[key] for key in ("user_id", "name", "joining_date", "department", "skills", "notes")}
    assert employee["code"].startswith("EMP-")
    assert client.post("/employees", headers=headers["manager"], json=payload).status_code == 403
    assert client.post("/employees", headers=h, json=payload).status_code == 409
    assert client.get("/employees/me", headers=headers["member"]).json()["id"] == eid
    assert client.get(f"/employees/{eid}", headers=headers["member"]).json()["notes"] is None
    assert client.get("/employees?search=Synthetic&limit=1", headers=headers["manager"]).json()["total"] == 1
    assert client.put(f"/employees/{eid}", headers=h, json={**payload, "manager_id": eid}).status_code == 422
    assert client.put(f"/employees/{eid}", headers=h, json={**payload, "user_id": users["manager"].id}).status_code == 409
    assert client.put(f"/employees/{eid}", headers=h, json={**payload, "designation": "Engineer"}).json()["designation"] == "Engineer"
    assert client.put(f"/employees/{eid}", headers=h, json={**payload, "status": "terminated"}).status_code == 422
    assert client.put(f"/employees/{eid}", headers=h, json={**payload, "status": "inactive", "end_date": "2026-09-08"}).status_code == 200
    assert client.post("/attendance/check-in", headers=headers["member"], json={}).status_code == 409
    assert client.delete(f"/users/{users['member'].id}", headers=h).status_code == 409
    assert client.get(f"/employees/{eid}", headers=h).status_code == 200


def test_attendance_clock_timezone_late_summary_and_permissions(client, headers, employee, clock):
    h = headers["member"]
    current = client.get("/attendance/current", headers=h).json()
    assert current["can_check_in"] and current["open_session"] is None
    assert current["business_date"] == "2026-09-09" and current["timezone"] == "Asia/Kolkata"
    assert client.post("/attendance/check-out", headers=h, json={}).status_code == 409
    assert client.put("/attendance/policy", headers=h, json={"late_enabled": True}).status_code == 403
    assert client.put("/attendance/policy", headers=headers["manager"], json={"late_enabled": True, "work_start": "09:00", "grace_minutes": 10}).status_code == 200
    response = client.post("/attendance/check-in", headers=h, json={})
    assert response.status_code == 201, response.text
    assert response.json()["date"] == "2026-09-09" and response.json()["status"] == "late"
    current = client.get("/attendance/current", headers=h).json()
    assert not current["can_check_in"] and current["open_session"]["id"] == response.json()["id"]
    assert client.post("/attendance/check-in", headers=h, json={}).status_code == 409
    assert client.post("/attendance/check-out", headers=h, json={}).status_code == 409
    clock[0] += timedelta(hours=8)
    checkout = client.post("/attendance/check-out", headers=h, json={})
    assert checkout.status_code == 200 and checkout.json()["working_seconds"] == 28800
    current = client.get("/attendance/current", headers=h).json()
    assert not current["can_check_in"] and current["open_session"] is None and current["today"]["working_seconds"] == 28800
    assert client.post("/attendance/check-out", headers=h, json={}).status_code == 409
    assert client.post("/attendance/check-in", headers=h, json={}).status_code == 409
    summary = client.get("/attendance/summary?month=2026-09", headers=h).json()
    assert summary["counts"]["late"] == 1 and summary["working_seconds"] == 28800 and len(summary["days"]) == 30
    assert client.get("/attendance?month=2026-09&limit=1", headers=h).json()["total"] == 1
    assert client.get("/attendance/summary?month=0000-01", headers=h).status_code == 422
    clock[0] = datetime(2026, 9, 9, 20, tzinfo=timezone.utc)
    assert client.post("/attendance/check-in", headers=h, json={}).json()["date"] == "2026-09-10"


def test_attendance_correction_review_isolation_and_audit(client, headers, employee, clock, db):
    h = headers["member"]
    payload = {"date": "2026-09-08", "check_in": "2026-09-08T03:30:00Z", "check_out": "2026-09-08T12:30:00Z", "reason": "Synthetic missed clock entry"}
    assert client.post("/attendance/corrections", headers=h, json={**payload, "check_out": "2026-09-08T01:00:00Z"}).status_code == 422
    assert client.post("/attendance/corrections", headers=h, json={**payload, "check_in": "2026-09-08T03:30:00"}).status_code == 422
    assert client.post("/attendance/corrections", headers=h, json={**payload, "date": "2026-09-10"}).status_code == 422
    response = client.post("/attendance/corrections", headers=h, json=payload)
    assert response.status_code == 201, response.text
    cid = response.json()["id"]
    assert client.post("/attendance/corrections", headers=h, json=payload).status_code == 409
    review = {"status": "approved", "note": "Synthetic verified correction"}
    assert client.post(f"/attendance/corrections/{cid}/review", headers=h, json=review).status_code == 403
    approved = client.post(f"/attendance/corrections/{cid}/review", headers=headers["manager"], json=review)
    assert approved.status_code == 200 and approved.json()["status"] == "approved"
    assert client.post(f"/attendance/corrections/{cid}/review", headers=headers["manager"], json=review).status_code == 200
    rows = client.get("/attendance?month=2026-09", headers=h).json()["items"]
    assert len(rows) == 1 and rows[0]["working_seconds"] == 32400
    assert db.scalar(select(func.count(AuditLog.id)).where(AuditLog.action == "attendance.correction.approved")) == 1
    assert db.scalar(select(func.count(Notification.id)).where(Notification.type == "attendance.correction_approved")) == 1
    second = client.post("/attendance/corrections", headers=h, json={**payload, "check_in": None, "check_out": None, "attendance_status": "absent"}).json()
    rejected = client.post(f"/attendance/corrections/{second['id']}/review", headers=headers["admin"], json={"status": "rejected", "note": "Original entry was correct"})
    assert rejected.status_code == 200 and db.scalar(select(func.count(Attendance.id))) == 1
    assert client.get("/activity?entity_type=attendance_correction", headers=h).json()["total"] >= 3


def test_correction_overlap_and_manager_self_review_denied(client, headers, users, employee, clock):
    manager = client.post("/employees", headers=headers["admin"], json={"name": "Synthetic manager", "user_id": users["manager"].id, "joining_date": "2026-01-01"}).json()
    payload = {"date": "2026-09-08", "check_in": "2026-09-08T03:30:00Z", "check_out": "2026-09-08T12:30:00Z", "reason": "Synthetic manager correction"}
    row = client.post("/attendance/corrections", headers=headers["manager"], json=payload).json()
    assert row["employee_id"] == manager["id"]
    assert client.post(f"/attendance/corrections/{row['id']}/review", headers=headers["manager"], json={"status": "approved", "note": "Self review denied"}).status_code == 403
    assert client.get(f"/attendance?employee_id={manager['id']}", headers=headers["member"]).status_code == 403
    assert client.get("/attendance/corrections", headers=headers["member"]).json()["total"] == 0
    assert client.get("/activity?entity_type=attendance_correction", headers=headers["member"]).json()["total"] == 0
    assert client.post("/attendance/check-in", headers=headers["member"], json={}).status_code == 201
    crossing = client.post("/attendance/corrections", headers=headers["member"], json={**payload, "check_out": None}).json()
    assert client.post(f"/attendance/corrections/{crossing['id']}/review", headers=headers["admin"], json={"status": "approved", "note": "Overlap must be denied"}).status_code == 409


def test_leave_workflow_dates_overlap_permissions_calendar_and_notifications(client, headers, employee, db):
    kind = client.get("/leave-types", headers=headers["member"]).json()["items"][0]
    assert client.get(f"/leave-types/{kind['id']}", headers=headers["member"]).json()["name"] == kind["name"]
    payload = {"leave_type_id": kind["id"], "start_date": "2026-09-10", "end_date": "2026-09-11", "reason": "Synthetic leave reason"}
    h = headers["member"]
    assert client.post("/leave-requests", headers=h, json={**payload, "end_date": "2026-09-09"}).status_code == 422
    row = client.post("/leave-requests", headers=h, json=payload)
    assert row.status_code == 201, row.text
    lid = row.json()["id"]
    assert client.post("/leave-requests", headers=h, json={**payload, "start_date": "2026-09-11"}).status_code == 409
    review = {"status": "approved", "note": "Synthetic manager approval"}
    assert client.post(f"/leave-requests/{lid}/review", headers=h, json=review).status_code == 403
    assert client.post(f"/leave-requests/{lid}/review", headers=headers["manager"], json=review).status_code == 200
    assert client.post(f"/leave-requests/{lid}/review", headers=headers["manager"], json=review).status_code == 200
    summary = client.get("/attendance/summary?month=2026-09", headers=h).json()
    assert summary["counts"]["leave"] == 2
    assert [day["leave_id"] for day in summary["days"] if day["status"] == "leave"] == [lid, lid]
    assert db.scalar(select(func.count(Notification.id)).where(Notification.type == "leave.approved")) == 1
    assert client.post(f"/leave-requests/{lid}/cancel", headers=h).json()["status"] == "cancelled"
    replacement = client.post("/leave-requests", headers=h, json=payload).json()
    assert client.post(f"/leave-requests/{replacement['id']}/review", headers=headers["admin"], json={"status": "rejected", "note": "Synthetic rejected review"}).json()["status"] == "rejected"
    assert db.scalar(select(func.count(LeaveRequest.id))) == 2


def test_knowledge_visibility_support_links_and_shared_documents(client, headers, employee, db):
    h = headers["manager"]
    category = client.get("/knowledge/categories", headers=h).json()["items"][0]
    assert client.get(f"/knowledge/categories/{category['id']}", headers=h).json()["name"] == category["name"]
    payload = {"title": "Synthetic troubleshooting", "category_id": category["id"], "content": "Internal instructions <script>must remain text</script>", "tags": [" Support ", "support"]}
    assert client.post("/knowledge/articles", headers=headers["member"], json=payload).status_code == 403
    response = client.post("/knowledge/articles", headers=h, json=payload)
    assert response.status_code == 201, response.text
    article = response.json()
    aid = article["id"]
    assert article["tags"] == ["support"]
    assert client.get(f"/knowledge/articles/{aid}", headers=headers["member"]).status_code == 403
    assert client.get("/knowledge/articles?search=Synthetic", headers=headers["member"]).json()["total"] == 0
    doc = client.post("/documents", headers=h, data={"entity_type": "knowledge_article", "entity_id": aid}, files={"file": ("guide.txt", b"Synthetic private article attachment", "text/plain")}).json()
    assert client.get(f"/documents/{doc['id']}/download", headers=headers["member"]).status_code == 403
    assert client.get("/documents", headers=headers["member"]).json()["total"] == 0
    assert client.get("/activity?entity_type=knowledge_article", headers=headers["member"]).json()["total"] == 0
    customer = client.post("/clients", headers=h, json={"name": "Synthetic article client"}).json()
    support_category = client.get("/support/categories", headers=h).json()["items"][0]
    ticket = client.post("/support/tickets", headers=h, json={"client_id": customer["id"], "subject": "Synthetic help", "description": "Synthetic support description", "category_id": support_category["id"]}).json()
    link = f"/support/tickets/{ticket['id']}/knowledge"
    assert client.post(link, headers=h, json={"article_id": aid}).status_code == 422
    assert client.put(f"/knowledge/articles/{aid}", headers=h, json={**payload, "status": "published"}).status_code == 200
    assert client.post(link, headers=headers["member"], json={"article_id": aid}).status_code == 200
    assert client.post(link, headers=h, json={"article_id": aid}).status_code == 200
    assert client.get(link, headers=headers["member"]).json()["total"] == 1
    assert client.get(f"/documents/{doc['id']}/download", headers=headers["member"]).content == b"Synthetic private article attachment"
    assert client.put(f"/knowledge/articles/{aid}", headers=h, json={**payload, "status": "archived"}).status_code == 200
    assert client.get(link, headers=headers["member"]).json()["total"] == 0
    assert client.delete(f"{link}/{aid}", headers=headers["member"]).status_code == 403
    assert all(event["details"].get("article_id") != aid for event in client.get(f"/activity?entity_type=support_ticket&entity_id={ticket['id']}", headers=headers["member"]).json()["items"])
    issued = client.post(f"/clients/{customer['id']}/integration-credentials", headers=headers["admin"], json={"name": "Synthetic knowledge isolation"}).json()
    external = {"Authorization": "Bearer " + issued["api_key"]}
    for suffix in ["", "/messages", "/attachments"]:
        public = client.get(f"/integrations/classguru/tickets/{ticket['id']}{suffix}", headers=external)
        assert public.status_code == 200 and "Internal instructions" not in public.text and "Synthetic troubleshooting" not in public.text
    assert client.get(link, headers=external).status_code == 401
    assert client.get(f"/documents/{doc['id']}/download", headers=external).status_code == 401
    assert client.get(f"/knowledge/articles/{aid}", headers=external).status_code == 401
    assert client.delete(f"{link}/{aid}", headers=h).status_code == 200


def test_hr_contact_activity_privacy_unlinked_profiles_and_unique_codes(client, headers, users, employee, db):
    from sqlalchemy.exc import IntegrityError
    h = headers["admin"]
    payload = {"user_id": users["member"].id, "name": employee["name"], "joining_date": "2026-01-01", "phone": "1234567890", "email": "synthetic-private@example.com", "notes": "Synthetic HR private"}
    assert client.put(f"/employees/{employee['id']}", headers=h, json=payload).status_code == 200
    own = client.get("/employees/me", headers=headers["member"]).json()
    assert own["phone"] == payload["phone"] and own["notes"] is None
    other = client.get(f"/employees/{employee['id']}", headers=headers["manager"]).json()
    assert other["phone"] is None and other["email"] is None and other["notes"] is None
    assert client.get("/activity?entity_type=employee", headers=headers["manager"]).json()["total"] == 0
    assert client.get("/activity?entity_type=employee", headers=headers["member"]).json()["total"] == 2
    unlinked = client.post("/employees", headers=h, json={"name": "Synthetic no login", "joining_date": "2026-01-01"})
    assert unlinked.status_code == 201 and unlinked.json()["user_id"] is None
    assert unlinked.json()["code"] != employee["code"]
    assert client.get("/employees/me", headers=headers["manager"]).json() is None
    assert client.get(f"/attendance/current?employee_id={unlinked.json()['id']}", headers=headers["member"]).status_code == 403
    with pytest.raises(IntegrityError), db.begin_nested():
        db.add(Employee(code=employee["code"], name="Duplicate code", joining_date=date(2026, 1, 1), created_by=users["admin"].id))
        db.flush()


def test_leave_approval_revalidates_employment_and_retains_rejected_history(client, headers, employee, clock):
    h = headers["member"]
    kind = client.get("/leave-types", headers=h).json()["items"][0]
    row = client.post("/leave-requests", headers=h, json={"leave_type_id": kind["id"], "start_date": "2026-09-10", "end_date": "2026-09-11", "reason": "Synthetic pending before employment ended"}).json()
    response = client.put(f"/employees/{employee['id']}", headers=headers["admin"], json={"user_id": employee["user_id"], "name": employee["name"], "joining_date": "2026-01-01", "status": "inactive", "end_date": "2026-09-09"})
    assert response.status_code == 200
    endpoint = f"/leave-requests/{row['id']}/review"
    assert client.post(endpoint, headers=headers["manager"], json={"status": "approved", "note": "Must reject inactive employee"}).status_code == 409
    assert client.post(endpoint, headers=headers["manager"], json={"status": "rejected", "note": "Employment ended before leave"}).status_code == 200
    assert client.get(f"/leave-requests/{row['id']}", headers=h).json()["status"] == "rejected"


def test_asset_reassignment_invalid_references_and_auditable_decimal_cost(client, headers, employee, db):
    h = headers["admin"]
    category = client.get("/asset-categories", headers=h).json()["items"][0]
    customer = client.post("/clients", headers=h, json={"name": "Synthetic asset customer"}).json()
    payload = {"name": "Synthetic domain", "category_id": category["id"], "cost": "0.29", "client_id": customer["id"]}
    assert client.post("/assets", headers=h, json={**payload, "employee_id": 999999}).status_code == 404
    assert client.post("/assets", headers=h, json={**payload, "client_id": 999999}).status_code == 404
    created = client.post("/assets", headers=h, json=payload).json()
    second = client.post("/assets", headers=h, json={**payload, "name": "Another asset"}).json()
    assert created["code"] != second["code"] and created["cost"] == "0.29"
    reassigned = client.put(f"/assets/{created['id']}", headers=h, json={**payload, "client_id": None, "employee_id": employee["id"], "cost": "0.30"})
    assert reassigned.status_code == 200 and reassigned.json()["cost"] == "0.30"
    event = db.scalar(select(ActivityLog).where(ActivityLog.entity_type == "asset", ActivityLog.entity_id == created["id"], ActivityLog.action == "updated"))
    assert event.details["previous_client_id"] == customer["id"] and event.details["employee_id"] == employee["id"]
    audit = db.scalars(select(AuditLog).where(AuditLog.entity_type == "asset", AuditLog.entity_id == created["id"]).order_by(AuditLog.id)).all()[-1]
    assert audit.details["before"]["cost"] == "0.29" and audit.details["after"]["cost"] == "0.30"
    assert client.get(f"/assets?employee_id={employee['id']}", headers=h).json()["total"] == 1
    assert client.post(f"/clients/{customer['id']}/archive", headers=h).status_code == 200
    assert client.post("/assets", headers=h, json=payload).status_code == 409


def test_employee_documents_and_assets_preserve_history_and_authorize(client, headers, employee):
    h = headers["admin"]
    doc = client.post("/documents", headers=h, data={"entity_type": "employee", "entity_id": employee["id"]}, files={"file": ("profile.txt", b"Synthetic HR file", "text/plain")})
    assert doc.status_code == 201, doc.text
    did = doc.json()["id"]
    assert client.get(f"/documents/{did}/download", headers=headers["member"]).content == b"Synthetic HR file"
    assert client.get(f"/documents/{did}/download", headers=headers["manager"]).status_code == 403
    assert client.get("/documents", headers=headers["manager"]).json()["total"] == 0
    assert client.delete(f"/documents/{did}", headers=headers["member"]).status_code == 403
    category = client.get("/asset-categories", headers=headers["manager"]).json()["items"][0]
    assert client.get(f"/asset-categories/{category['id']}", headers=headers["manager"]).json()["name"] == category["name"]
    assert client.get(f"/asset-categories/{category['id']}", headers=headers["member"]).status_code == 403
    payload = {"name": "Synthetic laptop", "category_id": category["id"], "employee_id": employee["id"], "cost": "12000.55", "start_date": "2026-01-01", "expiry_date": "2027-01-01"}
    assert client.post("/assets", headers=headers["member"], json=payload).status_code == 403
    assert client.post("/assets", headers=h, json={**payload, "cost": 12.25}).status_code == 422
    assert client.post("/assets", headers=h, json={**payload, "expiry_date": "2025-01-01"}).status_code == 422
    asset = client.post("/assets", headers=headers["manager"], json=payload)
    assert asset.status_code == 201, asset.text
    aid = asset.json()["id"]
    assert asset.json()["cost"] == "12000.55" and asset.json()["code"].startswith("AS-")
    receipt = client.post("/documents", headers=h, data={"entity_type": "asset", "entity_id": aid}, files={"file": ("receipt.txt", b"Synthetic asset receipt", "text/plain")}).json()
    assert client.get(f"/documents/{receipt['id']}/download", headers=headers["member"]).status_code == 403
    assert client.put(f"/assets/{aid}", headers=h, json={**payload, "status": "retired"}).json()["status"] == "retired"
    assert client.get(f"/documents/{receipt['id']}/download", headers=h).content == b"Synthetic asset receipt"
    assert client.get("/assets?status=retired&expiry_before=2027-02-01&limit=1", headers=h).json()["total"] == 1
    assert client.delete(f"/assets/{aid}", headers=h).status_code in {404, 405}


def test_m6_upgrade_preserves_financial_rows_and_unique_m7_catalogs(db_engine):
    from alembic import command
    from alembic.migration import MigrationContext
    from app.utils.migrations import alembic_config
    with db_engine.begin() as connection:
        cfg = alembic_config()
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "0006_finance")
        connection.execute(text("INSERT INTO users (id,name,username,email,hashed_password,role) VALUES (1,'Synthetic','synthetic','synthetic@example.com','hash','admin')"))
        connection.execute(text("INSERT INTO clients (id,code,name,status,created_by) VALUES (1,'CG-SYNTHETIC','Synthetic legacy client','active',1)"))
        connection.execute(text("INSERT INTO invoices (id,number,client_id,issue_date,due_date,currency,subtotal,discount,tax_rate,tax,total,state,client_snapshot,created_by) VALUES (1,'INV-SYNTHETIC',1,'2026-01-01','2026-01-02','INR',12.34,0,0,0,12.34,'issued','{}',1)"))
        connection.execute(text("INSERT INTO payments (id,client_id,invoice_id,amount,date,method,recorded_by,request_id,request_digest) VALUES (1,1,1,1.23,'2026-01-01','Cash',1,'synthetic-existing-payment','synthetic-digest')"))
        tables = ["users", "clients", "invoices", "payments"]
        before = {name: connection.execute(text(f"SELECT row_to_json(t)::text FROM {name} t ORDER BY id")).all() for name in tables}
        command.upgrade(cfg, "0007_team_resources")
        assert MigrationContext.configure(connection).get_current_revision() == "0007_team_resources"
        for name in tables:
            assert connection.execute(text(f"SELECT row_to_json(t)::text FROM {name} t ORDER BY id")).all() == before[name]
        for name, count in [("leave_types", 5), ("knowledge_categories", 7), ("asset_categories", 9)]:
            assert connection.scalar(text(f"SELECT count(*) FROM {name}")) == count
            assert connection.scalar(text(f"SELECT count(DISTINCT name) FROM {name}")) == count
        command.upgrade(cfg, "head")
        assert connection.scalar(text("SELECT count(*) FROM leave_types")) == 5


def test_simultaneous_checkins_and_overlapping_leaves_are_serialized(db_engine, monkeypatch, clock):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from alembic import command
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session
    from app.auth.security import create_access_token
    from app.database import get_db
    from app.models.user import User, UserRole
    from app.main import app
    import app.main as main_module
    from app.utils.migrations import alembic_config
    with db_engine.begin() as connection:
        cfg = alembic_config()
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "head")
    with Session(db_engine) as db:
        user = User(name="Concurrent team", username="concurrent_team", email="concurrent@example.com", hashed_password="synthetic-unused", role=UserRole.admin)
        db.add(user)
        db.flush()
        db.add(Employee(code="EMP-CONCURRENT", name="Concurrent employee", user_id=user.id, joining_date=date(2026, 1, 1), created_by=user.id))
        db.commit()
        headers = {"Authorization": "Bearer " + create_access_token({"sub": str(user.id)})}
    def sessions():
        with Session(db_engine) as db:
            yield db
    monkeypatch.setattr(main_module, "engine", db_engine)
    app.dependency_overrides[get_db] = sessions
    try:
        with TestClient(app, raise_server_exceptions=False) as api:
            def pair(endpoint, payload):
                barrier = Barrier(2)
                def send():
                    barrier.wait(timeout=20)
                    return api.post(endpoint, headers=headers, json=payload)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    futures = [pool.submit(send), pool.submit(send)]
                    return [future.result(timeout=90) for future in futures]
            results = pair("/attendance/check-in", {})
            assert sorted(row.status_code for row in results) == [201, 409], [row.text for row in results]
            kind = api.get("/leave-types", headers=headers).json()["items"][0]
            results = pair("/leave-requests", {"leave_type_id": kind["id"], "start_date": "2026-09-10", "end_date": "2026-09-11", "reason": "Synthetic simultaneous request"})
            assert sorted(row.status_code for row in results) == [201, 409], [row.text for row in results]
        with Session(db_engine) as db:
            assert db.scalar(select(func.count(Attendance.id))) == 1
            assert db.scalar(select(func.count(LeaveRequest.id))) == 1
    finally:
        app.dependency_overrides.clear()
