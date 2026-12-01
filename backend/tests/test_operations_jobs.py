from datetime import date, datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker
from alembic import command

from test_operations import operation_rows  # Shared synthetic cross-module fixture.
from app.models.operations import DueEventReceipt, JobRun
from app.models.platform import ApplicationSetting, Notification, Permission, Role, RolePermission
from app.models.support import SupportTicket
from app.services.jobs import dispatch_due_events, run_jobs
from app.utils.migrations import alembic_config


def test_due_events_are_bounded_deduplicated_and_obey_revoked_permissions(db, users, operation_rows):
    now = datetime(2026, 9, 12, 2, 30, tzinfo=timezone.utc)
    role = db.scalar(select(Role).where(Role.name == "member"))
    code = db.scalar(select(Permission.id).where(Permission.code == "support.view"))
    db.query(RolePermission).filter(RolePermission.role_id == role.id, RolePermission.permission_id == code).delete()
    operation_rows["ticket"].assigned_to = users["member"].id
    db.commit()
    first = dispatch_due_events(db, now, limit=1); db.commit()
    assert first["events"] == 4  # SLA approaching, subscription, invoice, asset.
    assert first["notifications"] > 0
    assert db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == users["member"].id)) == 0
    assert dispatch_due_events(db, now, limit=1)["events"] == 0
    db.commit()
    later = dispatch_due_events(db, now + timedelta(days=1), limit=1); db.commit()
    assert later["events"] == 5  # Two CRM records, SLA overdue, subscription expired, invoice overdue.
    assert dispatch_due_events(db, now + timedelta(days=1), limit=1)["events"] == 0
    assert db.scalar(select(func.count()).select_from(DueEventReceipt)) == 9
    # Moving a due date creates one new reminder cycle; previous receipts remain.
    operation_rows["ticket"].sla_due_at = now + timedelta(days=3, hours=1)
    db.commit()
    assert dispatch_due_events(db, now + timedelta(days=3), limit=1)["by_type"]["support.sla_approaching"] == 1
    db.add(ApplicationSetting(key="operations.reminders", value={"enabled": False})); db.commit()
    assert dispatch_due_events(db, now + timedelta(days=4))["reminders_disabled"]


def test_due_batches_progress_past_receipted_rows_and_skip_settled_records(db, users, operation_rows):
    from app.models.finance import Payment
    now = datetime(2026, 9, 13, 4, tzinfo=timezone.utc)
    first = operation_rows["ticket"]
    for index in range(3):
        db.add(SupportTicket(number=f"WF-BATCH-{index}", client_id=first.client_id, subject="Synthetic", description="Synthetic", category_id=first.category_id,
            created_by=users["admin"].id, sla_due_at=now - timedelta(hours=index + 1)))
    invoice = operation_rows["invoice"]
    db.add(Payment(client_id=invoice.client_id, invoice_id=invoice.id, amount=Decimal("100.10"), date=date(2026, 9, 12), method="cash", recorded_by=users["admin"].id, request_id="ops-settled", request_digest="synthetic"))
    operation_rows["subscription"].status = "cancelled"
    db.commit()
    for _ in range(4):
        result = dispatch_due_events(db, now, limit=1); db.commit()
        assert result["by_type"]["support.sla_overdue"] == 1
        assert result["by_type"]["invoice.overdue"] == result["by_type"]["subscription.expired"] == 0
    assert dispatch_due_events(db, now, limit=1)["events"] == 0


def test_job_run_lock_and_failed_transaction_remain_observable(db_engine, monkeypatch):
    import app.services.jobs as service
    with db_engine.begin() as connection:
        cfg = alembic_config(); cfg.attributes["connection"] = connection; command.upgrade(cfg, "head")
    sessions = sessionmaker(bind=db_engine)
    entered, release = Event(), Event()
    def blocked_work(db, now, limit):
        entered.set()
        assert release.wait(30)
        return {"events": 0, "notifications": 0}
    monkeypatch.setattr(service, "dispatch_due_events", blocked_work)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(run_jobs, sessions)
        assert entered.wait(30)
        try:
            second = pool.submit(run_jobs, sessions).result(timeout=30)
            assert second["status"] == "skipped" and second["summary"]["reason"] == "another_run_active"
        finally:
            release.set()
        assert first.result(timeout=30)["status"] == "completed"
    def fail_after_write(db, now, limit):
        db.add(DueEventReceipt(event_key="must-rollback", entity_type="task", entity_id=1, kind="test")); db.flush()
        raise ValueError("Never log credential-like exception arguments")
    monkeypatch.setattr(service, "dispatch_due_events", fail_after_write)
    failed = run_jobs(sessions)
    assert failed["status"] == "failed" and failed["error_code"] == "ValueError"
    with sessions() as db:
        assert db.get(DueEventReceipt, "must-rollback") is None
        assert db.get(JobRun, failed["id"]).status == "failed"
        assert db.scalar(select(func.count()).select_from(JobRun)) == 3


def test_company_settings_invoice_snapshots_and_custom_role_revocation(client, headers, users, operation_rows, db):
    assert client.get("/settings/company", headers=headers["member"]).status_code == 403
    assert client.put("/settings/company", headers=headers["admin"], json={"name": "Original issuer", "api_key": "not-a-real-key"}).status_code == 422
    response = client.put("/settings/company", headers=headers["admin"], json={"name": "Original issuer", "tax_id": "SYNTHETIC-ID"})
    assert response.status_code == 200
    payload = {"client_id": operation_rows["client"].id, "issue_date": "2026-09-01", "due_date": "2026-09-30", "items": [{"description": "Service", "quantity": "1", "unit_price": "10.29"}]}
    created = client.post("/invoices", headers=headers["admin"], json=payload)
    assert created.status_code == 201, created.text
    invoice_id = created.json()["id"]
    assert created.json()["issuer_snapshot"]["name"] == "Original issuer"
    assert client.post(f"/invoices/{invoice_id}/issue", headers=headers["admin"]).status_code == 200
    client.put("/settings/company", headers=headers["admin"], json={"name": "Changed issuer"})
    preserved = client.get(f"/invoices/{invoice_id}", headers=headers["admin"]).json()
    assert preserved["issuer_snapshot"]["name"] == "Original issuer" and preserved["total"] == "10.29"
    assert client.post(f"/invoices/{invoice_id}/issue", headers=headers["admin"]).json()["issuer_snapshot"]["name"] == "Original issuer"
    legacy = client.get(f"/invoices/{operation_rows['invoice'].id}", headers=headers["admin"]).json()
    assert legacy["issuer_snapshot"] is None
    role_input = {"name": "report_reader", "permissions": ["reports.view"]}
    created_role = client.post("/roles", headers=headers["admin"], json=role_input)
    assert created_role.status_code == 201
    role_id = created_role.json()["id"]
    assert client.put(f"/users/{users['member'].id}/roles", headers=headers["admin"], json={"role_ids": [role_id]}).status_code == 200
    assert client.get("/reports", headers=headers["member"]).status_code == 200
    assert client.put(f"/roles/{role_id}", headers=headers["admin"], json={**role_input, "permissions": []}).status_code == 200
    assert client.get("/reports", headers=headers["member"]).status_code == 403  # Existing JWT, no re-login.
    baseline = db.scalar(select(Role.id).where(Role.name == "member"))
    assert client.put(f"/roles/{baseline}", headers=headers["admin"], json=role_input).status_code == 409
    assert client.get("/operations/jobs", headers=headers["member"]).status_code == 403
    system = client.get("/settings/system", headers=headers["admin"])
    assert system.status_code == 200
    assert not {"password", "database_url", "secret", "api_key"} & system.json().keys()


def test_invalid_recurrence_does_not_undo_other_tasks_or_due_notifications(db, users, project, operation_rows):
    from app.models.task import Task
    from app.models.task_v2 import TaskOccurrence, TaskRecurrence
    from app.models.platform import ActivityLog
    from app.services.recurrence import generate_due_tasks
    now = datetime(2026, 9, 13, 4, tzinfo=timezone.utc)
    bad = operation_rows["task"]
    bad.client_id = operation_rows["client"].id
    operation_rows["client"].status = "archived"
    good = Task(title="Valid recurring task", project_id=project.id, created_by=users["admin"].id)
    db.add(good); db.flush()
    rules = [TaskRecurrence(task_id=task.id, frequency="daily", interval=1, next_at=now, anchor_day=13, created_by=users["admin"].id) for task in [bad, good]]
    db.add_all(rules); db.commit()
    reminders = dispatch_due_events(db, now)
    assert reminders["events"] > 0
    assert generate_due_tasks(db, now) == 1
    db.commit()
    assert not rules[0].enabled and rules[1].enabled
    assert db.scalar(select(func.count()).select_from(TaskOccurrence)) == 1
    assert db.scalar(select(func.count()).select_from(DueEventReceipt)) == reminders["events"]
    assert db.scalar(select(ActivityLog.id).where(ActivityLog.action == "recurrence.paused"))
    assert generate_due_tasks(db, now) == 0
