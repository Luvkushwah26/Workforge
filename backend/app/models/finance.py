"""Subscription agreements and an internal, immutable payment ledger."""
from sqlalchemy import Boolean, CheckConstraint, Column, Date, ForeignKey, Index, Integer, JSON, Numeric, Sequence, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.customers import Timestamps

invoice_number = Sequence("invoice_number_seq", metadata=Base.metadata)


class Plan(Timestamps, Base):
    __tablename__ = "subscription_plans"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), nullable=False, unique=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    billing_cycle = Column(String(20), nullable=False, default="monthly")
    price = Column(Numeric(14, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    description = Column(Text)
    is_active = Column(Boolean, nullable=False, default=True)
    __table_args__ = (CheckConstraint("price >= 0", name="ck_plan_price"), CheckConstraint("billing_cycle IN ('monthly','quarterly','yearly','one_time')", name="ck_plan_cycle"))


class Subscription(Timestamps, Base):
    __tablename__ = "subscriptions"
    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=False)
    renewal_day = Column(Integer, nullable=False)
    billing_cycle = Column(String(20), nullable=False)
    price = Column(Numeric(14, 2), nullable=False)
    discount = Column(Numeric(14, 2), nullable=False, default=0)
    final_amount = Column(Numeric(14, 2), nullable=False)
    currency = Column(String(3), nullable=False)
    status = Column(String(20), nullable=False, default="active")
    grace_days = Column(Integer, nullable=False, default=0)
    auto_renew = Column(Boolean, nullable=False, default=False)
    notes = Column(Text)
    reminder_sent_for = Column(Date)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    __table_args__ = (
        CheckConstraint("expiry_date >= start_date", name="ck_subscription_dates"),
        CheckConstraint("renewal_day BETWEEN 1 AND 31", name="ck_subscription_renewal_day"),
        CheckConstraint("price >= 0 AND discount >= 0 AND discount <= price AND final_amount = price - discount", name="ck_subscription_amounts"),
        CheckConstraint("grace_days BETWEEN 0 AND 365", name="ck_subscription_grace"),
        CheckConstraint("billing_cycle IN ('monthly','quarterly','yearly','one_time')", name="ck_subscription_cycle"),
        CheckConstraint("status IN ('trial','active','suspended','cancelled')", name="ck_subscription_status"),
        Index("ix_subscription_status_expiry", "status", "expiry_date"),
    )


class SubscriptionHistory(Timestamps, Base):
    __tablename__ = "subscription_history"
    id = Column(Integer, primary_key=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=False, index=True)
    action = Column(String(40), nullable=False)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    details = Column(JSON, nullable=False)
    request_id = Column(String(100))
    request_digest = Column(String(64))
    __table_args__ = (UniqueConstraint("subscription_id", "request_id", name="uq_subscription_request"),)


class Invoice(Timestamps, Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True)
    number = Column(String(40), nullable=False, unique=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), index=True)
    issue_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    subtotal = Column(Numeric(14, 2), nullable=False)
    discount = Column(Numeric(14, 2), nullable=False, default=0)
    tax_rate = Column(Numeric(5, 2), nullable=False, default=0)
    tax = Column(Numeric(14, 2), nullable=False, default=0)
    total = Column(Numeric(14, 2), nullable=False)
    state = Column(String(20), nullable=False, default="draft")
    notes = Column(Text)
    client_snapshot = Column(JSON, nullable=False, default=dict)
    issuer_snapshot = Column(JSON)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    overdue_notified_for = Column(Date)
    items = relationship("InvoiceItem", cascade="all, delete-orphan", lazy="selectin", order_by="InvoiceItem.position")
    __table_args__ = (
        CheckConstraint("due_date >= issue_date", name="ck_invoice_dates"),
        CheckConstraint("state IN ('draft','issued','cancelled')", name="ck_invoice_state"),
        CheckConstraint("subtotal >= 0 AND discount >= 0 AND discount <= subtotal AND tax >= 0 AND total = subtotal - discount + tax AND tax_rate BETWEEN 0 AND 100", name="ck_invoice_amounts"),
        Index("ix_invoice_state_due", "state", "due_date"),
    )


class InvoiceItem(Base):
    __tablename__ = "invoice_items"
    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    description = Column(String(500), nullable=False)
    quantity = Column(Numeric(12, 3), nullable=False)
    unit_price = Column(Numeric(14, 2), nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    position = Column(Integer, nullable=False)
    __table_args__ = (CheckConstraint("quantity > 0 AND unit_price >= 0 AND amount >= 0 AND position >= 0", name="ck_invoice_item_values"),)


class Payment(Timestamps, Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    amount = Column(Numeric(14, 2), nullable=False)
    date = Column(Date, nullable=False, index=True)
    method = Column(String(80), nullable=False)
    reference = Column(String(200))
    reference_key = Column(String(200), unique=True)
    notes = Column(Text)
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    request_id = Column(String(100), nullable=False)
    request_digest = Column(String(64), nullable=False)
    __table_args__ = (CheckConstraint("amount > 0", name="ck_payment_amount"), UniqueConstraint("invoice_id", "request_id", name="uq_payment_request"))


class PaymentReversal(Timestamps, Base):
    __tablename__ = "payment_reversals"
    id = Column(Integer, primary_key=True)
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=False, unique=True)
    reason = Column(Text, nullable=False)
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=False)


class ExpenseCategory(Timestamps, Base):
    __tablename__ = "expense_categories"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False, unique=True)
    is_active = Column(Boolean, nullable=False, default=True)


class Expense(Timestamps, Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False, index=True)
    amount = Column(Numeric(14, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    category_id = Column(Integer, ForeignKey("expense_categories.id"), nullable=False, index=True)
    vendor = Column(String(200), nullable=False, index=True)
    method = Column(String(80), nullable=False)
    paid_by = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    reference = Column(String(200))
    notes = Column(Text)
    status = Column(String(20), nullable=False, default="recorded")
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    __table_args__ = (CheckConstraint("amount > 0", name="ck_expense_amount"), CheckConstraint("status IN ('recorded','cancelled')", name="ck_expense_status"))
