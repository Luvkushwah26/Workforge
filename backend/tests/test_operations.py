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
