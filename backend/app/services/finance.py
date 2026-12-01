"""Locked writes, decimal calculations and dated status projections."""
import calendar
import hashlib
import json
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import String, case, cast, func, select
from sqlalchemy.exc import IntegrityError

from app.auth.permissions import effective_permissions
from app.models.customers import Client, Product
from app.models.finance import Invoice, InvoiceItem, Payment, PaymentReversal, Plan, Subscription, SubscriptionHistory, invoice_number
from app.models.user import User
from app.models.platform import Permission, Role, RolePermission, UserRoleAssignment
from app.services.customers import editable_client, get_record
from app.services.events import activity, audit, notify
from app.utils.business_time import business_today

CENT = Decimal("0.01")
MAX_MONEY = Decimal("999999999999.99")


def money(value):
    result = Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)
    if not result.is_finite() or result < 0 or result > MAX_MONEY:
        raise HTTPException(422, "Calculated amount exceeds the supported monetary range")
    return result


def digest(payload):
    return hashlib.sha256(json.dumps(jsonable_encoder(payload, custom_encoder={Decimal: lambda v: str(v.normalize())}), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def snapshot(row):
    return jsonable_encoder({key: getattr(row, key) for key in (
        "plan_id", "start_date", "expiry_date", "billing_cycle", "price", "discount", "final_amount", "currency", "status", "grace_days", "auto_renew", "notes")}, custom_encoder={Decimal: str})


def subscription_history(db, user, row, action, before=None, request_id=None, request_digest=None):
    db.flush()
    details = {"before": before, "after": snapshot(row)}
    db.add(SubscriptionHistory(subscription_id=row.id, actor_id=user.id, action=action, details=details, request_id=request_id, request_digest=request_digest))
    activity(db, user, "subscription", row.id, action, client_id=row.client_id, **details)
    audit(db, user, f"subscription.{action}", "subscription", row.id, **details)


def plan_values(db, plan_id, price=None, discount=Decimal("0")):
    plan = get_record(db, Plan, plan_id)
    product = get_record(db, Product, plan.product_id)
    if not plan.is_active or not product.is_active:
        raise HTTPException(422, "Choose an active plan and product")
    price = plan.price if price is None else price
    if discount > price:
        raise HTTPException(422, "Discount cannot exceed price")
    return {"plan_id": plan.id, "billing_cycle": plan.billing_cycle, "price": money(price), "discount": money(discount), "final_amount": money(price - discount), "currency": plan.currency}


def create_subscription(db, user, payload):
    data = payload.model_dump()
    editable_client(db, data["client_id"])
    values = plan_values(db, data.pop("plan_id"), data.pop("price"), data.pop("discount"))
    row = Subscription(**data, **values, renewal_day=payload.expiry_date.day, created_by=user.id)
    db.add(row)
    subscription_history(db, user, row, "created")
    return row


def subscription_status_expression(today=None):
    today = today or business_today()
    return case((Subscription.status.in_(["suspended", "cancelled"]), Subscription.status),
        (Subscription.start_date > today, "scheduled"),
        (Subscription.expiry_date < today, "expired"),
        ((Subscription.status == "active") & (Subscription.expiry_date <= today + timedelta(days=30)), "expiring_soon"), else_=Subscription.status)


def subscription_out(row, today=None):
    today = today or business_today()
    status = row.status
    if status in {"trial", "active"}:
        if row.start_date > today:
            status = "scheduled"
        elif row.expiry_date < today:
            status = "expired"
        elif status == "active" and row.expiry_date <= today + timedelta(days=30):
            status = "expiring_soon"
    from app.schemas.finance import SubscriptionOut
    data = {key: getattr(row, key) for key in SubscriptionOut.model_fields if key not in {"display_status", "grace_until", "in_grace_period"}}
    grace_until = row.expiry_date + timedelta(days=row.grace_days)
    return {**data, "display_status": status, "grace_until": grace_until, "in_grace_period": status == "expired" and today <= grace_until}


def renew_subscription(db, user, row, payload):
    request_digest = digest(payload.model_dump())
    previous = db.scalar(select(SubscriptionHistory).where(SubscriptionHistory.subscription_id == row.id, SubscriptionHistory.request_id == payload.request_id))
    if previous:
        if previous.request_digest != request_digest:
            raise HTTPException(409, "Renewal request ID already used with different values")
        return row
    editable_client(db, row.client_id)
    if row.status == "cancelled":
        raise HTTPException(409, "Reactivate the subscription before renewing")
    before = snapshot(row)
    expiry = payload.expiry_date
    if expiry is None:
        months = {"monthly": 1, "quarterly": 3, "yearly": 12}.get(row.billing_cycle)
        if not months:
            raise HTTPException(422, "One-time subscriptions require an explicit renewal expiry")
        base = max(row.expiry_date, business_today())
        month = base.year * 12 + base.month - 1 + months
        year, month = divmod(month, 12)
        if year > 9998:
            raise HTTPException(422, "Renewal date exceeds the supported range")
        expiry = date(year, month + 1, min(row.renewal_day, calendar.monthrange(year, month + 1)[1]))
    if expiry <= max(row.expiry_date, business_today()):
        raise HTTPException(422, "Renewal expiry must be later than current expiry and today")
    row.expiry_date, row.status, row.reminder_sent_for = expiry, "active", None
    if payload.expiry_date is not None:
        row.renewal_day = payload.expiry_date.day
    if payload.notes is not None:
        row.notes = payload.notes
    subscription_history(db, user, row, "renewed", before, payload.request_id, request_digest)
    return row


def calculate_invoice(items, discount, tax_rate):
    lines = [{**item.model_dump(), "amount": money(item.quantity * item.unit_price), "position": position} for position, item in enumerate(items)]
    subtotal = money(sum((line["amount"] for line in lines), Decimal("0")))
    if discount > subtotal:
        raise HTTPException(422, "Invoice discount cannot exceed subtotal")
    tax = money((subtotal - discount) * tax_rate / Decimal("100"))
    return lines, {"subtotal": subtotal, "discount": discount, "tax_rate": tax_rate, "tax": tax, "total": money(subtotal - discount + tax)}


def write_invoice(db, user, payload, row=None):
    customer = editable_client(db, payload.client_id)
    if row and row.state != "draft":
        raise HTTPException(409, "Only draft invoices can be edited; issued invoices preserve their accounting record")
    if payload.subscription_id:
        subscription = get_record(db, Subscription, payload.subscription_id)
        if subscription.client_id != customer.id or subscription.currency != payload.currency:
            raise HTTPException(422, "Subscription must belong to this client and use the invoice currency")
    lines, totals = calculate_invoice(payload.items, payload.discount, payload.tax_rate)
    fields = payload.model_dump(exclude={"items", "discount", "tax_rate"})
    action = "updated" if row else "created"
    before = {"total": str(row.total), "discount": str(row.discount), "tax_rate": str(row.tax_rate), "due_date": str(row.due_date), "items": [{"description": item.description, "quantity": str(item.quantity), "unit_price": str(item.unit_price)} for item in row.items]} if row else None
    if row is None:
        row = Invoice(number=f"INV-{payload.issue_date.year}-{db.scalar(invoice_number.next_value()):05d}", created_by=user.id)
        db.add(row)
    for key, value in {**fields, **totals}.items():
        setattr(row, key, value)
    row.items = [InvoiceItem(**line) for line in lines]
    row.client_snapshot = {key: getattr(customer, key) for key in ("code", "name", "legal_name", "email", "address", "city", "state", "postal_code")}
    from app.services.settings import company_settings
    row.issuer_snapshot = company_settings(db)
    db.flush()
    activity(db, user, "invoice", row.id, action, total=str(row.total), currency=row.currency, client_id=row.client_id)
    audit(db, user, f"invoice.{action}", "invoice", row.id, before=before, after=payload.model_dump(mode="json"), total=str(row.total), currency=row.currency)
    return row


def posted_payment():
    return ~select(PaymentReversal.id).where(PaymentReversal.payment_id == Payment.id).exists()


def paid_expression():
    return select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.invoice_id == Invoice.id, posted_payment()).correlate(Invoice).scalar_subquery()


def invoice_status_expression(today=None):
    paid = paid_expression()
    return case((Invoice.state != "issued", Invoice.state), (paid >= Invoice.total, "paid"),
        (Invoice.due_date < (today or business_today()), "overdue"), (paid > 0, "partially_paid"), else_="issued")


def invoice_out(db, row, paid=None):
    if paid is None:
        paid = db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.invoice_id == row.id, posted_payment()))
    paid = money(paid)
    balance = money(row.total - paid)
    status = row.state
    if status == "issued":
        status = "paid" if balance == 0 else "overdue" if row.due_date < business_today() else "partially_paid" if paid > 0 else "issued"
    from app.schemas.finance import InvoiceOut
    data = {key: getattr(row, key) for key in InvoiceOut.model_fields if key not in {"paid", "outstanding", "status"}}
    return {**data, "paid": paid, "outstanding": balance if row.state == "issued" else Decimal("0.00"), "status": status}


def record_payment(db, user, payload):
    row = get_record(db, Invoice, payload.invoice_id, lock=True)
    request_digest = digest(payload.model_dump())
    previous = db.scalar(select(Payment).where(Payment.invoice_id == row.id, Payment.request_id == payload.request_id))
    if previous:
        if previous.request_digest != request_digest:
            raise HTTPException(409, "Payment request ID already used with different values")
        return previous
    reference_key = payload.reference.strip().casefold() if payload.reference and payload.reference.strip() else None
    if reference_key and db.scalar(select(Payment.id).where(Payment.reference_key == reference_key)):
        raise HTTPException(409, "Payment reference already recorded")
    if row.state != "issued":
        raise HTTPException(409, "Payments require an issued invoice")
    if payload.date < row.issue_date or payload.date > business_today():
        raise HTTPException(422, "Payment date must be between invoice issue date and today")
    if payload.amount > invoice_out(db, row)["outstanding"]:
        raise HTTPException(422, "Payment exceeds the invoice outstanding balance")
    payment = Payment(**payload.model_dump(), client_id=row.client_id, recorded_by=user.id, request_digest=request_digest, reference_key=reference_key)
    db.add(payment)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Payment request or reference already recorded") from None
    activity(db, user, "payment", payment.id, "recorded", invoice_id=row.id, client_id=row.client_id, amount=str(payment.amount))
    activity(db, user, "invoice", row.id, "payment.recorded", payment_id=payment.id, amount=str(payment.amount))
    audit(db, user, "payment.recorded", "payment", payment.id, invoice_id=row.id, amount=str(payment.amount))
    return payment


def reverse_payment(db, user, payment, reason):
    # Use the same invoice lock as recording payments and changing invoice state.
    row = get_record(db, Invoice, payment.invoice_id, lock=True)
    previous = db.scalar(select(PaymentReversal).where(PaymentReversal.payment_id == payment.id))
    if previous:
        if previous.reason != reason:
            raise HTTPException(409, "Payment already reversed with a different reason")
        return payment
    db.add(PaymentReversal(payment_id=payment.id, reason=reason, recorded_by=user.id))
    activity(db, user, "payment", payment.id, "reversed", reason=reason)
    activity(db, user, "invoice", row.id, "payment.reversed", payment_id=payment.id, amount=str(payment.amount))
    audit(db, user, "payment.reversed", "payment", payment.id, reason=reason, amount=str(payment.amount))
    return payment


def finance_recipients(db, permission):
    legacy = select(User.id).join(Role, Role.name == cast(User.role, String)).join(RolePermission).join(Permission).where(User.is_active == 1, Permission.code == permission)
    additional = select(User.id).join(UserRoleAssignment).join(RolePermission, RolePermission.role_id == UserRoleAssignment.role_id).join(Permission).where(User.is_active == 1, Permission.code == permission)
    return db.scalars(legacy.union(additional)).all()


def notify_due_finance(db, today=None, limit=100):
    today = today or business_today()
    subscriptions = db.scalars(select(Subscription).where(Subscription.status.in_(["trial", "active"]),
        Subscription.expiry_date <= today + timedelta(days=30), Subscription.reminder_sent_for.is_distinct_from(Subscription.expiry_date))
        .order_by(Subscription.expiry_date, Subscription.id).limit(limit).with_for_update(skip_locked=True)).all()
    recipients = finance_recipients(db, "subscriptions.view") if subscriptions else []
    for row in subscriptions:
        for user_id in recipients:
            notify(db, user_id, "subscription.renewal_due", "Subscription renewal due", f"Subscription #{row.id} expires {row.expiry_date}.", "subscription", row.id, f"subscription:{row.id}:expiry:{row.expiry_date}")
        row.reminder_sent_for = row.expiry_date
    invoices = db.scalars(select(Invoice).where(Invoice.state == "issued", Invoice.due_date < today,
        paid_expression() < Invoice.total, Invoice.overdue_notified_for.is_distinct_from(Invoice.due_date))
        .order_by(Invoice.due_date, Invoice.id).limit(limit).with_for_update(skip_locked=True)).all()
    recipients = finance_recipients(db, "billing.view") if invoices else []
    for row in invoices:
        for user_id in recipients:
            notify(db, user_id, "invoice.overdue", "Invoice overdue", f"{row.number} is overdue.", "invoice", row.id, f"invoice:{row.id}:overdue:{row.due_date}")
        row.overdue_notified_for = row.due_date
    return len(subscriptions) + len(invoices)
