from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.auth.permissions import effective_permissions, require_permission
from app.database import get_db
from app.models.customers import Client, Product
from app.models.finance import Expense, ExpenseCategory, Invoice, Payment, PaymentReversal, Plan, Subscription, SubscriptionHistory
from app.models.user import User
from app.schemas.customers import Page
from app.schemas.finance import ExpenseCategoryInput, ExpenseCategoryOut, ExpenseInput, ExpenseOut, HistoryOut, InvoiceInput, InvoiceOut, PaymentInput, PaymentOut, PlanChange, PlanInput, PlanOut, RenewalInput, ReversalInput, SubscriptionInput, SubscriptionOut, SubscriptionSettings
from app.services.customers import editable_client, get_record, page
from app.services.events import activity, audit
from app.services.finance import create_subscription, invoice_out, invoice_status_expression, paid_expression, plan_values, posted_payment, record_payment, renew_subscription, reverse_payment, snapshot, subscription_history, subscription_out, subscription_status_expression, write_invoice

from app.utils.business_time import business_today

router = APIRouter(tags=["subscriptions and finance"])


def require_finance_reader(db, user):
    if not effective_permissions(db, user).intersection({"subscriptions.view", "billing.view", "clients.view"}):
        raise HTTPException(403, "Subscription or billing permission required")


def unique_name(db, model, name, exclude=None):
    query = select(model.id).where(func.lower(model.name) == name.lower())
    if exclude:
        query = query.where(model.id != exclude)
    if db.scalar(query):
        raise HTTPException(409, "Name already exists")


@router.get("/finance/clients")
def finance_clients(search: str = Query("", max_length=200), offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_finance_reader(db, user)
    result = page(db, select(Client).where(Client.status != "archived", or_(Client.name.ilike(f"%{search}%"), Client.code.ilike(f"%{search}%"))).order_by(Client.name, Client.id), offset, limit)
    result["items"] = [{"id": row.id, "name": row.name, "code": row.code} for row in result["items"]]
    return result


@router.get("/plans", response_model=Page[PlanOut])
def plans(search: str = Query("", max_length=160), active: bool | None = True, product_id: int | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_finance_reader(db, user)
    query = select(Plan).where(Plan.name.ilike(f"%{search}%"))
    if active is not None:
        query = query.where(Plan.is_active == active)
    if product_id:
        query = query.where(Plan.product_id == product_id)
    return page(db, query.order_by(Plan.name, Plan.id), offset, limit)


def save_plan(db, user, payload, row=None):
    unique_name(db, Plan, payload.name, row.id if row else None)
    if not get_record(db, Product, payload.product_id).is_active:
        raise HTTPException(422, "Choose an active product")
    action = "updated" if row else "created"
    before = PlanInput.model_validate(row).model_dump(mode="json") if row else None
    if row and (row.product_id != payload.product_id or row.currency != payload.currency) and db.scalar(select(Subscription.id).where(Subscription.plan_id == row.id).limit(1)):
        raise HTTPException(409, "Create a new plan to change the product or currency of a used plan")
    if row is None:
        row = Plan()
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.flush()
    audit(db, user, f"plan.{action}", "plan", row.id, before=before, after=payload.model_dump(mode="json"))
    db.commit()
    return row


@router.post("/plans", response_model=PlanOut, status_code=201)
def new_plan(payload: PlanInput, db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.manage"))):
    return save_plan(db, user, payload)


@router.put("/plans/{plan_id}", response_model=PlanOut)
def edit_plan(plan_id: int, payload: PlanInput, db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.manage"))):
    return save_plan(db, user, payload, get_record(db, Plan, plan_id, lock=True))


@router.get("/subscriptions", response_model=Page[SubscriptionOut])
def subscriptions(search: str = Query("", max_length=160), client_id: int | None = None, plan_id: int | None = None, status: Literal["scheduled", "trial", "active", "expiring_soon", "expired", "suspended", "cancelled"] | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.view"))):
    query = select(Subscription).join(Client).join(Plan)
    if search:
        query = query.where(or_(Client.name.ilike(f"%{search}%"), Client.code.ilike(f"%{search}%"), Plan.name.ilike(f"%{search}%")))
    if client_id:
        query = query.where(Subscription.client_id == client_id)
    if plan_id:
        query = query.where(Subscription.plan_id == plan_id)
    if status:
        query = query.where(subscription_status_expression() == status)
    result = page(db, query.order_by(Subscription.expiry_date, Subscription.id), offset, limit)
    result["items"] = [subscription_out(row) for row in result["items"]]
    return result


@router.post("/subscriptions", response_model=SubscriptionOut, status_code=201)
def new_subscription(payload: SubscriptionInput, db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.manage"))):
    row = create_subscription(db, user, payload)
    db.commit()
    return subscription_out(row)


@router.get("/subscriptions/{subscription_id}", response_model=SubscriptionOut)
def subscription_detail(subscription_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.view"))):
    return subscription_out(get_record(db, Subscription, subscription_id))


@router.get("/subscriptions/{subscription_id}/history", response_model=Page[HistoryOut])
def history(subscription_id: int, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.view"))):
    get_record(db, Subscription, subscription_id)
    return page(db, select(SubscriptionHistory).where(SubscriptionHistory.subscription_id == subscription_id).order_by(SubscriptionHistory.id.desc()), offset, limit)


@router.post("/subscriptions/{subscription_id}/renew", response_model=SubscriptionOut)
def renew(subscription_id: int, payload: RenewalInput, db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.manage"))):
    row = renew_subscription(db, user, get_record(db, Subscription, subscription_id, lock=True), payload)
    db.commit()
    return subscription_out(row)


@router.put("/subscriptions/{subscription_id}/plan", response_model=SubscriptionOut)
def change_plan(subscription_id: int, payload: PlanChange, db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.manage"))):
    row = get_record(db, Subscription, subscription_id, lock=True)
    editable_client(db, row.client_id)
    before = snapshot(row)
    for key, value in plan_values(db, payload.plan_id, payload.price, payload.discount).items():
        setattr(row, key, value)
    if payload.notes is not None:
        row.notes = payload.notes
    subscription_history(db, user, row, "plan_changed", before)
    db.commit()
    return subscription_out(row)


@router.put("/subscriptions/{subscription_id}/settings", response_model=SubscriptionOut)
def subscription_settings(subscription_id: int, payload: SubscriptionSettings, db: Session = Depends(get_db), user: User = Depends(require_permission("subscriptions.manage"))):
    row = get_record(db, Subscription, subscription_id, lock=True)
    editable_client(db, row.client_id)
    before = snapshot(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    subscription_history(db, user, row, "settings_changed", before)
    db.commit()
    return subscription_out(row)


@router.get("/invoices", response_model=Page[InvoiceOut])
def invoices(search: str = Query("", max_length=200), client_id: int | None = None, subscription_id: int | None = None, status: Literal["draft", "issued", "partially_paid", "paid", "overdue", "cancelled"] | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("billing.view"))):
    query = select(Invoice).join(Client)
    if search:
        query = query.where(or_(Invoice.number.ilike(f"%{search}%"), Client.name.ilike(f"%{search}%")))
    if client_id:
        query = query.where(Invoice.client_id == client_id)
    if subscription_id:
        query = query.where(Invoice.subscription_id == subscription_id)
    if status:
        query = query.where(invoice_status_expression() == status)
    result = page(db, query.order_by(Invoice.id.desc()), offset, limit)
    ids = [row.id for row in result["items"]]
    amounts = dict(db.execute(select(Payment.invoice_id, func.sum(Payment.amount)).where(Payment.invoice_id.in_(ids), posted_payment()).group_by(Payment.invoice_id)).all()) if ids else {}
    result["items"] = [invoice_out(db, row, amounts.get(row.id, 0)) for row in result["items"]]
    return result


@router.post("/invoices", response_model=InvoiceOut, status_code=201)
def new_invoice(payload: InvoiceInput, db: Session = Depends(get_db), user: User = Depends(require_permission("billing.manage"))):
    row = write_invoice(db, user, payload)
    db.commit()
    return invoice_out(db, row)


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def invoice_detail(invoice_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("billing.view"))):
    return invoice_out(db, get_record(db, Invoice, invoice_id))


@router.put("/invoices/{invoice_id}", response_model=InvoiceOut)
def edit_invoice(invoice_id: int, payload: InvoiceInput, db: Session = Depends(get_db), user: User = Depends(require_permission("billing.manage"))):
    row = write_invoice(db, user, payload, get_record(db, Invoice, invoice_id, lock=True))
    db.commit()
    return invoice_out(db, row)


@router.post("/invoices/{invoice_id}/issue", response_model=InvoiceOut)
def issue_invoice(invoice_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("billing.manage"))):
    row = get_record(db, Invoice, invoice_id, lock=True)
    if row.state == "cancelled":
        raise HTTPException(409, "Cancelled invoices cannot be issued")
    if row.state == "draft":
        editable_client(db, row.client_id)
        from app.services.settings import company_settings
        row.issuer_snapshot = company_settings(db)
        row.state = "issued"
        activity(db, user, "invoice", row.id, "issued")
        audit(db, user, "invoice.issued", "invoice", row.id)
    db.commit()
    return invoice_out(db, row)


@router.post("/invoices/{invoice_id}/cancel", response_model=InvoiceOut)
def cancel_invoice(invoice_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("billing.manage"))):
    row = get_record(db, Invoice, invoice_id, lock=True)
    if invoice_out(db, row)["paid"] > 0:
        raise HTTPException(409, "Invoices with recorded payments cannot be cancelled")
    if row.state != "cancelled":
        row.state = "cancelled"
        activity(db, user, "invoice", row.id, "cancelled")
        audit(db, user, "invoice.cancelled", "invoice", row.id)
    db.commit()
    return invoice_out(db, row)


def payment_out(db, row):
    reversal = db.scalar(select(PaymentReversal).where(PaymentReversal.payment_id == row.id))
    return {**{key: getattr(row, key) for key in PaymentOut.model_fields if key not in {"currency", "status", "reversal_reason"}}, "currency": db.get(Invoice, row.invoice_id).currency, "status": "reversed" if reversal else "recorded", "reversal_reason": reversal.reason if reversal else None}


@router.get("/payments/{payment_id}", response_model=PaymentOut)
def payment_detail(payment_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("billing.view"))):
    return payment_out(db, get_record(db, Payment, payment_id))


@router.post("/payments/{payment_id}/reverse", response_model=PaymentOut)
def payment_reverse(payment_id: int, payload: ReversalInput, db: Session = Depends(get_db), user: User = Depends(require_permission("billing.manage"))):
    row = reverse_payment(db, user, get_record(db, Payment, payment_id), payload.reason)
    db.commit()
    return payment_out(db, row)


@router.post("/payments", response_model=PaymentOut, status_code=201)
def new_payment(payload: PaymentInput, db: Session = Depends(get_db), user: User = Depends(require_permission("billing.manage"))):
    row = record_payment(db, user, payload)
    db.commit()
    return payment_out(db, row)


@router.get("/payments", response_model=Page[PaymentOut])
def payments(search: str = Query("", max_length=200), client_id: int | None = None, invoice_id: int | None = None, date_from: date | None = None, date_to: date | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("billing.view"))):
    query = select(Payment).join(Invoice).join(Client, Client.id == Payment.client_id)
    if search:
        query = query.where(or_(Payment.reference.ilike(f"%{search}%"), Invoice.number.ilike(f"%{search}%"), Client.name.ilike(f"%{search}%")))
    for column, value in ((Payment.client_id, client_id), (Payment.invoice_id, invoice_id)):
        if value:
            query = query.where(column == value)
    if date_from:
        query = query.where(Payment.date >= date_from)
    if date_to:
        query = query.where(Payment.date <= date_to)
    result = page(db, query.order_by(Payment.date.desc(), Payment.id.desc()), offset, limit)
    ids = {row.invoice_id for row in result["items"]}
    currencies = dict(db.execute(select(Invoice.id, Invoice.currency).where(Invoice.id.in_(ids))).all()) if ids else {}
    reversals = dict(db.execute(select(PaymentReversal.payment_id, PaymentReversal.reason).where(PaymentReversal.payment_id.in_([row.id for row in result["items"]]))).all())
    result["items"] = [{**{key: getattr(row, key) for key in PaymentOut.model_fields if key not in {"currency", "status", "reversal_reason"}}, "currency": currencies[row.invoice_id], "status": "reversed" if row.id in reversals else "recorded", "reversal_reason": reversals.get(row.id)} for row in result["items"]]
    return result


@router.get("/expense-categories", response_model=Page[ExpenseCategoryOut])
def expense_categories(search: str = Query("", max_length=120), active: bool | None = True, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("expenses.view"))):
    query = select(ExpenseCategory).where(ExpenseCategory.name.ilike(f"%{search}%"))
    if active is not None:
        query = query.where(ExpenseCategory.is_active == active)
    return page(db, query.order_by(ExpenseCategory.name, ExpenseCategory.id), offset, limit)


def save_category(db, user, payload, row=None):
    unique_name(db, ExpenseCategory, payload.name, row.id if row else None)
    if row is None:
        row = ExpenseCategory()
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.flush()
    audit(db, user, "expense_category.saved", "expense_category", row.id)
    db.commit()
    return row


@router.post("/expense-categories", response_model=ExpenseCategoryOut, status_code=201)
def new_category(payload: ExpenseCategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("expenses.manage"))):
    return save_category(db, user, payload)


@router.put("/expense-categories/{category_id}", response_model=ExpenseCategoryOut)
def edit_category(category_id: int, payload: ExpenseCategoryInput, db: Session = Depends(get_db), user: User = Depends(require_permission("expenses.manage"))):
    return save_category(db, user, payload, get_record(db, ExpenseCategory, category_id, lock=True))


@router.get("/expenses", response_model=Page[ExpenseOut])
def expenses(search: str = Query("", max_length=200), category_id: int | None = None, status: Literal["recorded", "cancelled"] = "recorded", date_from: date | None = None, date_to: date | None = None, offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(require_permission("expenses.view"))):
    query = select(Expense).where(Expense.status == status)
    if search:
        query = query.where(or_(Expense.vendor.ilike(f"%{search}%"), Expense.reference.ilike(f"%{search}%")))
    if category_id:
        query = query.where(Expense.category_id == category_id)
    if date_from:
        query = query.where(Expense.date >= date_from)
    if date_to:
        query = query.where(Expense.date <= date_to)
    return page(db, query.order_by(Expense.date.desc(), Expense.id.desc()), offset, limit)


def save_expense(db, user, payload, row=None):
    if row and row.status == "cancelled":
        raise HTTPException(409, "Cancelled expenses cannot be edited")
    if not get_record(db, ExpenseCategory, payload.category_id).is_active:
        raise HTTPException(422, "Choose an active expense category")
    if not get_record(db, User, payload.paid_by).is_active:
        raise HTTPException(422, "Choose an active payer")
    if payload.date > business_today():
        raise HTTPException(422, "An expense cannot be recorded in the future")
    before = {key: str(getattr(row, key)) for key in payload.model_fields} if row else None
    action = "updated" if row else "created"
    if row is None:
        row = Expense(created_by=user.id)
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.flush()
    activity(db, user, "expense", row.id, action, amount=str(row.amount), currency=row.currency)
    audit(db, user, f"expense.{action}", "expense", row.id, before=before, after=payload.model_dump(mode="json"))
    db.commit()
    return row


@router.post("/expenses", response_model=ExpenseOut, status_code=201)
def new_expense(payload: ExpenseInput, db: Session = Depends(get_db), user: User = Depends(require_permission("expenses.manage"))):
    return save_expense(db, user, payload)


@router.get("/expenses/{expense_id}", response_model=ExpenseOut)
def expense_detail(expense_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("expenses.view"))):
    return get_record(db, Expense, expense_id)


@router.put("/expenses/{expense_id}", response_model=ExpenseOut)
def edit_expense(expense_id: int, payload: ExpenseInput, db: Session = Depends(get_db), user: User = Depends(require_permission("expenses.manage"))):
    return save_expense(db, user, payload, get_record(db, Expense, expense_id, lock=True))


@router.post("/expenses/{expense_id}/cancel", response_model=ExpenseOut)
def cancel_expense(expense_id: int, db: Session = Depends(get_db), user: User = Depends(require_permission("expenses.manage"))):
    row = get_record(db, Expense, expense_id, lock=True)
    if row.status != "cancelled":
        row.status = "cancelled"
        activity(db, user, "expense", row.id, "cancelled")
        audit(db, user, "expense.cancelled", "expense", row.id)
    db.commit()
    return row
