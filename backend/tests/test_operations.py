from datetime import date, datetime, timezone
from decimal import Decimal
import pytest
from sqlalchemy import select, text

from app.models.customers import Client, FollowUp, Lead, Product
from app.models.documents import Document
from app.models.finance import Invoice, Payment, Plan, Subscription
from app.models.platform import Permission, Role, RolePermission
from app.models.resources import Asset, AssetCategory, KnowledgeArticle, KnowledgeCategory
from app.models.support import SupportCategory, SupportTicket
from app.models.task import Task
from app.models.team import Employee, LeaveRequest, LeaveType


@pytest.fixture
def operation_rows(db, users, project):
    admin = users["admin"].id
    customer = Client(code="CG-OPS", name="Needle client", created_by=admin)
    employee = Employee(code="EMP-OPS", name="Needle employee", user_id=users["member"].id, joining_date=date(2020, 1, 1), notes="Payroll secret", created_by=admin)
    another = Employee(code="EMP-OPS-2", name="Other employee", user_id=users["manager"].id, joining_date=date(2020, 1, 1), created_by=admin)
    db.add_all([customer, employee, another]); db.flush()
    due = datetime(2026, 9, 12, 3, 30, tzinfo=timezone.utc)
    article = KnowledgeArticle(title="Needle private knowledge", category_id=db.scalar(select(KnowledgeCategory.id)), content="Payroll secret", status="draft", author_id=admin)
    task = Task(title="Needle task", project_id=project.id, created_by=admin, assigned_to=users["member"].id, deadline=due)
    lead = Lead(name="Needle lead", created_by=admin, assigned_to=admin, next_follow_up=due)
    ticket = SupportTicket(number="WF-OPS", client_id=customer.id, subject="Needle ticket", description="Internal test", category_id=db.scalar(select(SupportCategory.id)), sla_due_at=due, created_by=admin)
    plan = Plan(name="Needle plan", product_id=db.scalar(select(Product.id)), price=Decimal("100.10"), currency="INR")
    invoice = Invoice(number="INV-OPS", client_id=customer.id, issue_date=date(2026, 9, 1), due_date=date(2026, 9, 12), subtotal=Decimal("100.10"), discount=Decimal("0"), tax_rate=Decimal("0"), tax=Decimal("0"), total=Decimal("100.10"), state="issued", created_by=admin)
    db.add_all([article, task, lead, ticket, plan, invoice]); db.flush()
    subscription = Subscription(client_id=customer.id, plan_id=plan.id, start_date=date(2026, 9, 1), expiry_date=date(2026, 9, 12), renewal_day=12, billing_cycle="monthly", price=Decimal("100.10"), final_amount=Decimal("100.10"), currency="INR", created_by=admin)
    asset = Asset(code="AS-OPS", name="Needle asset", category_id=db.scalar(select(AssetCategory.id)), expiry_date=date(2026, 9, 12), cost=Decimal("10.29"), created_by=admin)
    leave_kind = db.scalar(select(LeaveType.id))
    leaves = [LeaveRequest(employee_id=row.id, leave_type_id=leave_kind, start_date=date(2026, 9, 11), end_date=date(2026, 9, 13), reason="Payroll secret", status="approved", requested_by=row.user_id, reviewed_by=admin) for row in [employee, another]]
    followup = FollowUp(lead_id=lead.id, assigned_to=admin, due_at=due, subject="Needle followup", created_by=admin)
    docs = [Document(entity_type=kind, entity_id=target, title="Needle private file", original_filename="private.txt", stored_filename="synthetic-unused.txt", uploaded_by=users["manager"].id, is_internal=True) for kind, target in [("employee", employee.id), ("knowledge_article", article.id)]]
    db.add_all([subscription, asset, followup, *leaves, *docs]); db.commit()
    return {"client": customer, "employee": employee, "another": another, "article": article, "task": task, "lead": lead, "ticket": ticket, "invoice": invoice, "subscription": subscription, "asset": asset, "leaves": leaves, "documents": docs}


def groups(response):
    assert response.status_code == 200, response.text
    return {group["type"]: group for group in response.json()["groups"]}


def test_global_search_is_bounded_indexed_and_filters_private_content(client, headers, operation_rows, db):
    admin = groups(client.get("/search?q=needle&limit=1", headers=headers["admin"]))
    assert admin["document"]["has_more"] and len(admin["document"]["items"]) == 1
    manager = groups(client.get("/search?q=Needle", headers=headers["manager"]))
    # Upload ownership never grants HR document access.
    assert [row["id"] for row in manager["document"]["items"]] == [operation_rows["documents"][1].id]
    member = groups(client.get("/search?q=Needle", headers=headers["member"]))
    assert "client" not in member and "invoice" not in member
    assert member["knowledge_article"]["items"] == []
    assert len(member["document"]["items"]) == 1  # Own employee document only.
    assert "notes" not in client.get("/search?q=Needle", headers=headers["member"]).text
    assert all(not group["items"] for group in groups(client.get("/search?q=Payroll", headers=headers["admin"])).values())
    assert client.get("/search?q=%25", headers=headers["admin"]).status_code == 422
    assert all(not group["items"] for group in groups(client.get("/search?q=Ne%25", headers=headers["admin"])).values())
    assert client.get("/search?q=Needle&limit=999", headers=headers["admin"]).status_code == 422
    assert client.get("/search?q=Needle&resource=secret", headers=headers["admin"]).status_code == 422
    index = db.scalar(text("SELECT indexdef FROM pg_indexes WHERE schemaname=current_schema() AND indexname='ix_search_tasks_title'"))
    assert "lower" in index and "text_pattern_ops" in index


def test_calendar_combines_modules_with_business_dates_and_leave_isolation(client, headers, operation_rows):
    path = "/calendar?start=2026-09-12&end=2026-09-12"
    admin = client.get(path, headers=headers["admin"])
    assert admin.status_code == 200, admin.text
    rows = admin.json()["items"]
    assert {row["kind"] for row in rows} == {"task", "crm", "support", "subscription", "invoice", "leave", "asset"}
    assert len(rows) == 9 and len({row["key"] for row in rows}) == 9
    all_day = next(row for row in rows if row["kind"] == "invoice")
    assert datetime.fromisoformat(all_day["starts_at"]) == datetime(2026, 9, 11, 18, 30, tzinfo=timezone.utc)
    member = client.get(path, headers=headers["member"]).json()["items"]
    assert {row["kind"] for row in member} == {"task", "support", "leave"}
    assert [row["entity_id"] for row in member if row["kind"] == "leave"] == [operation_rows["leaves"][0].id]
    assert "Payroll secret" not in client.get(path, headers=headers["admin"]).text
    first = client.get(path + "&limit=2", headers=headers["admin"]).json()
    second = client.get(path + "&limit=2&offset=2", headers=headers["admin"]).json()
    assert first["total"] == 9 and not {row["key"] for row in first["items"]} & {row["key"] for row in second["items"]}
    only = client.get(path + "&kind=invoice", headers=headers["admin"]).json()
    assert only["total"] == 1
    assert client.get("/calendar?start=2026-01-01&end=2027-01-01", headers=headers["admin"]).status_code == 422
    assert client.get(path + "&kind=secret", headers=headers["admin"]).status_code == 422


def test_cross_module_permission_revocation_and_safe_user_directory(client, headers, users, operation_rows, db):
    role = db.scalar(select(Role).where(Role.name == "member"))
    permissions = select(Permission.id).where(Permission.code.in_(["tasks.view", "support.view", "knowledge.view", "employees.view"]))
    db.query(RolePermission).filter(RolePermission.role_id == role.id, RolePermission.permission_id.in_(permissions)).delete(synchronize_session=False)
    db.commit()
    result = groups(client.get("/search?q=Needle", headers=headers["member"]))
    assert not {"task", "support_ticket", "employee", "knowledge_article"} & result.keys()
    assert not result["document"]["items"]
    events = client.get("/calendar?start=2026-09-12&end=2026-09-12", headers=headers["member"]).json()["items"]
    assert {row["kind"] for row in events} == {"leave"}
    directory = client.get(f"/directory/users/{users['member'].id}", headers=headers["member"])
    assert directory.status_code == 200 and directory.json()["employee_id"] is None
    assert set(directory.json()) == {"id", "name", "employee_id"}
    assert client.get("/search?q=Needle").status_code == 401


def test_reports_use_exact_money_current_balances_and_scoped_periods(client, headers, users, operation_rows, db):
    from app.models.finance import Expense, ExpenseCategory, PaymentReversal
    from app.models.platform import ActivityLog
    from app.models.team import Attendance
    from app.services.reports import report
    from app.auth.permissions import effective_permissions
    admin = users["admin"]
    inv = operation_rows["invoice"]
    first = Payment(client_id=inv.client_id, invoice_id=inv.id, amount=Decimal("33.33"), date=date(2026, 9, 10), method="cash", recorded_by=admin.id, request_id="ops-1", request_digest="test")
    reversed_payment = Payment(client_id=inv.client_id, invoice_id=inv.id, amount=Decimal("11.11"), date=date(2026, 9, 10), method="cash", recorded_by=admin.id, request_id="ops-2", request_digest="test")
    foreign = Invoice(number="INV-USD", client_id=inv.client_id, issue_date=inv.issue_date, due_date=inv.due_date, currency="USD", subtotal=Decimal("0.30"), total=Decimal("0.30"), state="issued", created_by=admin.id)
    db.add_all([first, reversed_payment, foreign]); db.flush()
    db.add(PaymentReversal(payment_id=reversed_payment.id, recorded_by=admin.id, reason="Synthetic reversal"))
    db.add(Expense(date=date(2026, 9, 10), amount=Decimal("0.29"), category_id=db.scalar(select(ExpenseCategory.id)), vendor="Test", method="cash", paid_by=admin.id, created_by=admin.id))
    db.add(Attendance(employee_id=operation_rows["employee"].id, date=date(2026, 9, 10), check_in=datetime(2026, 9, 10, 3, 30, tzinfo=timezone.utc), check_out=datetime(2026, 9, 10, 11, 30, tzinfo=timezone.utc), timezone="Asia/Kolkata", status="present"))
    db.add(ActivityLog(actor_id=admin.id, entity_type="task", entity_id=operation_rows["task"].id, action="updated", details={"changed": {"status": "done"}}, created_at=datetime(2026, 9, 9, 20, 30, tzinfo=timezone.utc)))
    ticket = operation_rows["ticket"]
    ticket.created_at = datetime(2026, 9, 10, 0, tzinfo=timezone.utc)
    ticket.first_response_at = datetime(2026, 9, 10, 1, tzinfo=timezone.utc)
    ticket.resolved_at = datetime(2026, 9, 10, 2, tzinfo=timezone.utc)
    ticket.status = "resolved"
    db.commit()
    permissions = effective_permissions(db, admin)
    results = {key: report(db, admin, permissions, key, date(2026, 9, 10), date(2026, 9, 12), today=date(2026, 9, 13)) for key in ["tasks", "support", "clients", "crm", "subscriptions", "finance", "expenses", "attendance", "leave"]}
    finance = {row["currency"]: row for row in results["finance"]["tables"]["invoices"]["rows"]}
    assert finance["INR"]["outstanding_now"] == "66.77" and finance["INR"]["overdue_now"] == "66.77"
    assert finance["INR"]["invoiced_in_period"] == "0.00"  # Issued before this range.
    assert finance["USD"]["outstanding_now"] == "0.30"
    assert results["finance"]["tables"]["payments"]["rows"][0]["paid_in_period"] == "33.33"
    assert results["expenses"]["tables"]["expenses"]["rows"][0]["expenses_in_period"] == "0.29"
    assert results["attendance"]["metrics"]["worked_seconds"] == "28800.000000"
    assert results["leave"]["metrics"]["approved_days"] == 4  # Two employees, Sep 11–12, clipped.
    assert results["tasks"]["tables"]["completion_trend"]["rows"] == [{"date": "2026-09-10", "completed": 1}]
    assert Decimal(results["support"]["metrics"]["average_response_seconds"]) == 3600
    assert results["support"]["metrics"]["resolved_in_period"] == 1
    assert results["subscriptions"]["metrics"]["expired_now"] == 1
    for module in results:
        response = client.get(f"/reports/{module}?start=2026-09-10&end=2026-09-12", headers=headers["admin"])
        assert response.status_code == 200, (module, response.text)
        assert "Payroll secret" not in response.text
    assert client.get("/reports/tasks?start=2025-01-01&end=2026-09-12", headers=headers["admin"]).status_code == 422


def test_reports_csv_dashboard_do_not_bypass_permissions(client, headers, users, operation_rows, db):
    from app.models.platform import ActivityLog, AuditLog
    from app.services.reports import csv_cell
    role = db.scalar(select(Role).where(Role.name == "member"))
    reports_permission = db.scalar(select(Permission.id).where(Permission.code == "reports.view"))
    assert client.get("/reports/finance?start=2026-09-01&end=2026-09-30&format=csv", headers=headers["member"]).status_code == 403
    db.add(RolePermission(role_id=role.id, permission_id=reports_permission))
    users["member"].name = "=IMPORTXML(secret)"
    for kind, target in [("employee", operation_rows["another"].id), ("knowledge_article", operation_rows["article"].id)]:
        db.add(ActivityLog(actor_id=users["admin"].id, entity_type=kind, entity_id=target, action="updated", details={"title": "Payroll secret"}))
    db.commit()
    catalog = client.get("/reports", headers=headers["member"]).json()["modules"]
    assert "finance" not in catalog and "clients" not in catalog and "attendance" in catalog
    support = client.get("/reports/support?start=2026-01-01&end=2026-12-31", headers=headers["member"])
    assert support.status_code == 200 and "Needle client" not in support.text
    member_leave = client.get("/reports/leave?start=2026-09-12&end=2026-09-12", headers=headers["member"])
    assert member_leave.json()["metrics"]["approved_days"] == 1 and member_leave.json()["scope"] == "self"
    export = client.get("/reports/tasks?start=2026-09-01&end=2026-09-30&format=csv", headers=headers["member"])
    assert export.status_code == 200 and "'=IMPORTXML(secret)" in export.text
    assert export.headers["cache-control"] == "no-store"
    assert db.scalar(select(AuditLog.id).where(AuditLog.action == "report.exported"))
    for dangerous in ["=1+1", " +1", "-cmd", "@SUM(A1)", "\tformula", "\rdata"]:
        assert csv_cell(dangerous).startswith("'")
    dashboard = client.get("/dashboard/business", headers=headers["member"])
    assert dashboard.status_code == 200, dashboard.text
    assert {row["key"] for row in dashboard.json()["widgets"]} == {"my_tasks", "support"}
    assert "Payroll secret" not in dashboard.text
    assert len(dashboard.json()["my_open_tasks"]) == 1
    denied_ids = select(Permission.id).where(Permission.code.in_(["tasks.view", "support.view"]))
    db.query(RolePermission).filter(RolePermission.role_id == role.id, RolePermission.permission_id.in_(denied_ids)).delete(synchronize_session=False)
    db.commit()
    empty = client.get("/dashboard/business", headers=headers["member"]).json()
    assert not empty["widgets"] and not empty["my_open_tasks"]
    assert client.get("/reports/tasks?start=2026-09-01&end=2026-09-30&format=csv", headers=headers["member"]).status_code == 403


def test_dashboard_recovers_a_failed_section_without_leaking_error_details(client, headers, operation_rows, monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError
    from app.services import business_dashboard as service
    original = service.metrics
    def fail_support(db, model, *args, **kwargs):
        if model is SupportTicket:
            raise SQLAlchemyError("Sensitive query parameters must never reach a response")
        return original(db, model, *args, **kwargs)
    monkeypatch.setattr(service, "metrics", fail_support)
    response = client.get("/dashboard/business", headers=headers["admin"])
    assert response.status_code == 200, response.text
    widgets = {row["key"]: row for row in response.json()["widgets"]}
    assert widgets["support"]["error"] and not widgets["support"]["metrics"]
    assert widgets["clients"]["metrics"]["active"] == 1
    assert widgets["finance_INR"]["metrics"]["outstanding_now"] == "100.10"
    assert "Sensitive query" not in response.text
