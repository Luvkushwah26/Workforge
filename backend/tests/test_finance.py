from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.models.finance import ExpenseCategory, Invoice, Payment, SubscriptionHistory
from app.models.platform import AuditLog, Notification
from app.schemas.finance import ItemInput
from app.services.finance import calculate_invoice, notify_due_finance


@pytest.fixture
def finance_client(client, headers):
    response = client.post("/clients", headers=headers["admin"], json={"name": "Synthetic finance institute"})
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def plan(client, headers):
    product = client.get("/products", headers=headers["manager"]).json()["items"][0]
    response = client.post("/plans", headers=headers["manager"], json={"name": "Synthetic Monthly", "product_id": product["id"], "price": "100.10"})
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def invoice_payload(finance_client):
    return {"client_id": finance_client["id"], "issue_date": str(date.today() - timedelta(days=2)), "due_date": str(date.today() + timedelta(days=7)), "items": [{"description": "Synthetic service", "quantity": "3.000", "unit_price": "100.10"}], "discount": "10.10", "tax_rate": "18.00"}


def test_decimal_invoice_rounding_and_limits():
    lines, totals = calculate_invoice([ItemInput(description="Fractional", quantity="0.333", unit_price="0.05"), ItemInput(description="Tiny", quantity="1", unit_price="0.10")], Decimal("0.02"), Decimal("18.00"))
    assert lines[0]["amount"] == Decimal("0.02")
    assert totals == {"subtotal": Decimal("0.12"), "discount": Decimal("0.02"), "tax_rate": Decimal("18.00"), "tax": Decimal("0.02"), "total": Decimal("0.12")}
    with pytest.raises(HTTPException):
        calculate_invoice([ItemInput(description="Overflow", quantity="999999999", unit_price="999999999999.99")], Decimal(0), Decimal(0))


def test_subscription_lifecycle_history_and_rbac(client, headers, finance_client, plan, db):
    payload = {"client_id": finance_client["id"], "plan_id": plan["id"], "start_date": str(date.today()), "expiry_date": str(date.today() + timedelta(days=5)), "discount": "10.00"}
    assert client.post("/subscriptions", headers=headers["member"], json=payload).status_code == 403
    response = client.post("/subscriptions", headers=headers["manager"], json=payload)
    assert response.status_code == 201, response.text
    row = response.json()
    assert row["final_amount"] == "90.10" and row["display_status"] == "expiring_soon"
    sid = row["id"]
    assert client.get("/subscriptions?status=expiring_soon&limit=1", headers=headers["manager"]).json()["total"] == 1
    assert client.get(f"/subscriptions/{sid}", headers=headers["member"]).status_code == 403
    renewal = {"request_id": "synthetic-renewal-1"}
    first = client.post(f"/subscriptions/{sid}/renew", headers=headers["manager"], json=renewal)
    assert first.status_code == 200, first.text
    assert client.post(f"/subscriptions/{sid}/renew", headers=headers["manager"], json=renewal).json()["expiry_date"] == first.json()["expiry_date"]
    assert client.post(f"/subscriptions/{sid}/renew", headers=headers["manager"], json={**renewal, "notes": "different"}).status_code == 409
    assert db.scalar(select(func.count(SubscriptionHistory.id)).where(SubscriptionHistory.action == "renewed")) == 1
    changed = client.put(f"/subscriptions/{sid}/plan", headers=headers["manager"], json={"plan_id": plan["id"], "price": "200.00", "discount": "5.00"})
    assert changed.json()["final_amount"] == "195.00"
    history = client.get(f"/subscriptions/{sid}/history", headers=headers["manager"]).json()
    assert history["total"] == 3
    assert history["items"][0]["details"]["before"]["price"] == "100.10"
    assert client.put(f"/subscriptions/{sid}/settings", headers=headers["manager"], json={"status": "cancelled"}).status_code == 200
    assert client.post(f"/subscriptions/{sid}/renew", headers=headers["manager"], json={"request_id": "synthetic-renewal-2"}).status_code == 409
    assert client.post("/plans", headers=headers["manager"], json={"name": plan["name"].lower(), "product_id": plan["product_id"], "price": "1"}).status_code == 409


def test_invoice_payment_ledger_balances_retries_and_permissions(client, headers, invoice_payload, db):
    h = headers["admin"]
    for role in ["member", "manager"]:
        assert client.get("/invoices", headers=headers[role]).status_code == 403
        assert client.post("/invoices", headers=headers[role], json=invoice_payload).status_code == 403
    created = client.post("/invoices", headers=h, json=invoice_payload)
    assert created.status_code == 201, created.text
    row = created.json()
    iid = row["id"]
    assert row["subtotal"] == "300.30" and row["total"] == "342.44"
    assert row["tax"] == "52.24" and row["status"] == "draft" and row["outstanding"] == "0.00"
    payment = {"invoice_id": iid, "amount": "100.00", "date": str(date.today()), "method": "Bank transfer", "request_id": "synthetic-payment-1"}
    assert client.post("/payments", headers=h, json=payment).status_code == 409
    assert client.post(f"/invoices/{iid}/issue", headers=h).json()["outstanding"] == "342.44"
    assert client.post("/payments", headers=h, json={**payment, "reference": "ß" * 101}).status_code == 422
    assert client.get(f"/invoices/{iid}", headers=h).json()["paid"] == "0.00"
    assert client.put(f"/invoices/{iid}", headers=h, json=invoice_payload).status_code == 409
    posted = client.post("/payments", headers=h, json=payment)
    assert posted.status_code == 201, posted.text
    assert client.post("/payments", headers=h, json=payment).json()["id"] == posted.json()["id"]
    assert client.post("/payments", headers=h, json={**payment, "amount": "1.00"}).status_code == 409
    assert db.scalar(select(func.count(Payment.id))) == 1
    row = client.get(f"/invoices/{iid}", headers=h).json()
    assert row["status"] == "partially_paid" and row["outstanding"] == "242.44"
    assert client.post("/payments", headers=h, json={**payment, "amount": "242.45", "request_id": "synthetic-overpay"}).status_code == 422
    assert client.post(f"/invoices/{iid}/cancel", headers=h).status_code == 409
    assert client.post("/payments", headers=h, json={**payment, "amount": "242.44", "request_id": "synthetic-payment-2"}).status_code == 201
    assert client.get(f"/invoices/{iid}", headers=h).json()["status"] == "paid"
    assert client.get("/invoices?status=paid&limit=1", headers=h).json()["total"] == 1
    assert client.get(f"/payments?invoice_id={iid}&limit=1", headers=h).json()["total"] == 2
    assert client.get("/payments?limit=1000", headers=h).status_code == 422
    assert client.delete(f"/payments/{posted.json()['id']}", headers=h).status_code in {404, 405}
    assert db.scalar(select(func.count(AuditLog.id)).where(AuditLog.action == "payment.recorded")) == 2


def test_finance_validation_archival_documents_and_expenses(client, headers, users, invoice_payload, plan, db):
    h = headers["admin"]
    assert client.post("/invoices", headers=h, json={**invoice_payload, "discount": "99999.00"}).status_code == 422
    assert client.post("/invoices", headers=h, json={**invoice_payload, "items": []}).status_code == 422
    assert client.post("/invoices", headers=h, json={**invoice_payload, "tax_rate": "100.01"}).status_code == 422
    row = client.post("/invoices", headers=h, json=invoice_payload).json()
    file = client.post("/documents", headers=h, data={"entity_type": "invoice", "entity_id": row["id"]}, files={"file": ("invoice-note.txt", b"Synthetic invoice document", "text/plain")})
    assert file.status_code == 201, file.text
    assert client.get(f"/documents/{file.json()['id']}/download", headers=headers["manager"]).status_code == 403
    assert client.post(f"/invoices/{row['id']}/cancel", headers=h).json()["outstanding"] == "0.00"
    assert client.post(f"/invoices/{row['id']}/issue", headers=h).status_code == 409
    cid = db.scalar(select(ExpenseCategory.id).where(ExpenseCategory.name == "Server"))
    expense_payload = {"date": str(date.today()), "amount": "123.45", "category_id": cid, "vendor": "Synthetic provider", "method": "UPI", "paid_by": users["member"].id}
    assert client.post("/expenses", headers=headers["manager"], json=expense_payload).status_code == 403
    expense = client.post("/expenses", headers=h, json=expense_payload)
    assert expense.status_code == 201, expense.text
    eid = expense.json()["id"]
    receipt = client.post("/documents", headers=h, data={"entity_type": "expense", "entity_id": eid}, files={"file": ("receipt.txt", b"Synthetic receipt", "text/plain")})
    assert receipt.status_code == 201
    assert client.put(f"/expenses/{eid}", headers=h, json={**expense_payload, "amount": "120.01"}).json()["amount"] == "120.01"
    assert client.post(f"/expenses/{eid}/cancel", headers=h).json()["status"] == "cancelled"
    assert client.get("/expenses", headers=h).json()["total"] == 0
    assert client.get("/expenses?status=cancelled", headers=h).json()["total"] == 1
    assert client.get(f"/documents/{receipt.json()['id']}/download", headers=h).content == b"Synthetic receipt"
    assert client.delete(f"/users/{users['member'].id}", headers=h).status_code == 409
    assert client.get(f"/expenses/{eid}", headers=h).json()["amount"] == "120.01"
    assert client.post(f"/clients/{invoice_payload['client_id']}/archive", headers=h).status_code == 200
    assert client.post("/invoices", headers=h, json=invoice_payload).status_code == 409


def test_due_finance_notifications_are_deduplicated(client, headers, invoice_payload, finance_client, plan, db):
    h = headers["admin"]
    payload = {**invoice_payload, "due_date": str(date.today() - timedelta(days=1))}
    invoice = client.post("/invoices", headers=h, json=payload).json()
    client.post(f"/invoices/{invoice['id']}/issue", headers=h)
    subscription = client.post("/subscriptions", headers=h, json={"client_id": finance_client["id"], "plan_id": plan["id"], "start_date": str(date.today()), "expiry_date": str(date.today() + timedelta(days=3))})
    assert subscription.status_code == 201
    assert notify_due_finance(db) == 2
    db.commit()
    before = db.scalar(select(func.count(Notification.id)).where(Notification.type.in_(["subscription.renewal_due", "invoice.overdue"])))
    assert before == 3  # Admin finance + admin/manager subscriptions.
    assert notify_due_finance(db) == 0
    db.commit()
    assert db.scalar(select(func.count(Notification.id)).where(Notification.type.in_(["subscription.renewal_due", "invoice.overdue"]))) == before
    assert client.get(f"/invoices/{invoice['id']}", headers=h).json()["status"] == "overdue"


def test_finance_seed_catalog_no_duplicates(db):
    names = db.scalars(select(ExpenseCategory.name)).all()
    assert len(names) == len(set(names)) == 9


def test_financial_snapshots_client_boundaries_and_reversals(client, headers, invoice_payload, finance_client, plan, db):
    h = headers["admin"]
    subscription = client.post("/subscriptions", headers=h, json={"client_id": finance_client["id"], "plan_id": plan["id"], "start_date": str(date.today()), "expiry_date": str(date.today() + timedelta(days=20))}).json()
    payload = {**invoice_payload, "subscription_id": subscription["id"]}
    invoice = client.post("/invoices", headers=h, json=payload).json()
    iid = invoice["id"]
    client.post(f"/invoices/{iid}/issue", headers=h)
    plan_change = {key: plan[key] for key in ("name", "product_id", "billing_cycle", "price", "currency", "description", "is_active")}
    assert client.put(f"/plans/{plan['id']}", headers=h, json={**plan_change, "price": "999.99"}).status_code == 200
    assert client.get(f"/subscriptions/{subscription['id']}", headers=h).json()["price"] == "100.10"
    assert client.get(f"/invoices/{iid}", headers=h).json()["total"] == invoice["total"]
    assert client.get(f"/invoices/{iid}", headers=h).json()["items"] == invoice["items"]
    other = client.post("/clients", headers=h, json={"name": "Unrelated synthetic client"}).json()
    assert client.post("/invoices", headers=h, json={**payload, "client_id": other["id"]}).status_code == 422
    assert client.post("/invoices", headers=h, json={**payload, "currency": "USD"}).status_code == 422
    assert client.post("/invoices", headers=h, json={**payload, "discount": 1.25}).status_code == 422
    credential = client.post(f"/clients/{other['id']}/integration-credentials", headers=h, json={"name": "Synthetic finance isolation"}).json()
    external = {"Authorization": "Bearer " + credential["api_key"]}
    for path in [f"/invoices/{iid}", "/payments", "/subscriptions", "/expenses"]:
        assert client.get(path, headers=external).status_code == 401
    p = {"invoice_id": iid, "amount": "42.44", "date": str(date.today()), "method": "Bank", "reference": "SYNTHETIC-UTR-1", "request_id": "reference-payment-1"}
    first = client.post("/payments", headers=h, json=p).json()
    assert client.post("/payments", headers=h, json={**p, "request_id": "reference-payment-2", "reference": " synthetic-utr-1 "}).status_code == 409
    assert client.post("/payments", headers=h, json={**p, "client_id": other["id"]}).status_code == 422
    assert client.post(f"/payments/{first['id']}/reverse", headers=headers["manager"], json={"reason": "Synthetic correction"}).status_code == 403
    reversal = client.post(f"/payments/{first['id']}/reverse", headers=h, json={"reason": "Synthetic correction"})
    assert reversal.status_code == 200 and reversal.json()["status"] == "reversed"
    assert client.post(f"/payments/{first['id']}/reverse", headers=h, json={"reason": "Synthetic correction"}).status_code == 200
    assert client.get(f"/invoices/{iid}", headers=h).json()["paid"] == "0.00"
    assert client.get(f"/payments/{first['id']}", headers=h).json()["amount"] == "42.44"
    assert client.post("/payments", headers=h, json=p).json()["status"] == "reversed"
    assert db.scalar(select(func.count(Payment.id))) == 1


def test_concurrent_payments_retries_and_duplicate_references(db_engine, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from alembic import command
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session
    from app.auth.security import create_access_token, hash_password
    from app.database import get_db
    from app.models.user import User, UserRole
    from app.main import app
    import app.main as main_module
    from app.utils.migrations import alembic_config
    with db_engine.begin() as connection:
        config = alembic_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    with Session(db_engine) as db:
        user = User(name="Concurrent finance test", username="finance_concurrency", email="finance@example.test", role=UserRole.admin, hashed_password=hash_password("Synthetic-concurrency-test-only"))
        db.add(user)
        db.commit()
        auth = {"Authorization": "Bearer " + create_access_token({"sub": str(user.id)})}
    def session_dependency():
        with Session(db_engine) as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise
    monkeypatch.setattr(main_module, "engine", db_engine)
    app.dependency_overrides[get_db] = session_dependency
    try:
        with TestClient(app, raise_server_exceptions=False) as api:
            customer = api.post("/clients", headers=auth, json={"name": "Concurrent synthetic client"}).json()
            def invoice():
                row = api.post("/invoices", headers=auth, json={"client_id": customer["id"], "issue_date": str(date.today()), "due_date": str(date.today()), "items": [{"description": "Concurrent service", "quantity": "1", "unit_price": "100.00"}]}).json()
                assert api.post(f"/invoices/{row['id']}/issue", headers=auth).status_code == 200
                return row["id"]
            def pair(left, right):
                barrier = Barrier(2)
                def send(payload):
                    barrier.wait(timeout=20)
                    return api.post("/payments", headers=auth, json=payload)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    futures = [pool.submit(send, payload) for payload in (left, right)]
                    return [future.result(timeout=90) for future in futures]
            common = {"amount": "100.00", "date": str(date.today()), "method": "Bank"}
            iid = invoice()
            results = pair({**common, "invoice_id": iid, "request_id": "simultaneous-balance-1"}, {**common, "invoice_id": iid, "request_id": "simultaneous-balance-2"})
            assert sorted(r.status_code for r in results) == [201, 422], [r.text for r in results]
            assert api.get(f"/invoices/{iid}", headers=auth).json()["paid"] == "100.00"
            iid = invoice()
            retry = {**common, "invoice_id": iid, "request_id": "simultaneous-retry-1"}
            results = pair(retry, retry)
            assert [r.status_code for r in results] == [201, 201], [r.text for r in results]
            assert results[0].json()["id"] == results[1].json()["id"]
            assert api.get(f"/payments?invoice_id={iid}", headers=auth).json()["total"] == 1
            left, right = invoice(), invoice()
            results = pair({**common, "invoice_id": left, "request_id": "duplicate-reference-1", "reference": "concurrent-unique-reference"}, {**common, "invoice_id": right, "request_id": "duplicate-reference-2", "reference": "concurrent-unique-reference"})
            assert sorted(r.status_code for r in results) == [201, 409], [r.text for r in results]
            totals = [Decimal(api.get(f"/invoices/{i}", headers=auth).json()["paid"]) for i in (left, right)]
            assert sum(totals) == Decimal("100.00")
    finally:
        app.dependency_overrides.clear()


def test_business_dates_and_month_end_renewal_anchor(client, headers, finance_client, plan, monkeypatch):
    from datetime import datetime, timezone
    import app.services.finance as service
    from app.utils.business_time import business_today
    from app.config import settings
    monkeypatch.setattr(settings, "business_timezone", "Asia/Kolkata")
    assert business_today(datetime(2026, 9, 8, 20, tzinfo=timezone.utc)) == date(2026, 9, 9)
    monkeypatch.setattr(service, "business_today", lambda: date(2027, 1, 1))
    h = headers["manager"]
    row = client.post("/subscriptions", headers=h, json={"client_id": finance_client["id"], "plan_id": plan["id"], "start_date": "2027-01-10", "expiry_date": "2027-01-31"}).json()
    assert row["display_status"] == "scheduled"
    path = f"/subscriptions/{row['id']}/renew"
    assert client.post(path, headers=h, json={"request_id": "anchor-renewal-1"}).json()["expiry_date"] == "2027-02-28"
    assert client.post(path, headers=h, json={"request_id": "anchor-renewal-2"}).json()["expiry_date"] == "2027-03-31"
