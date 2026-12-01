from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, field_validator, model_validator

from app.schemas.customers import InputModel

def exact_decimal(value):
    if isinstance(value, (float, bool)):
        raise ValueError("Send decimal values as strings, not JSON floating-point numbers")
    return value


ExactDecimal = Annotated[Decimal, BeforeValidator(exact_decimal)]
Money = Annotated[ExactDecimal, Field(ge=0, max_digits=14, decimal_places=2)]
Currency = Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
Cycle = Literal["monthly", "quarterly", "yearly", "one_time"]


class PlanInput(InputModel):
    name: str = Field(min_length=1, max_length=160)
    product_id: int = Field(gt=0)
    billing_cycle: Cycle = "monthly"
    price: Money
    currency: Currency = "INR"
    description: str | None = Field(None, max_length=10000)
    is_active: bool = True


class PlanOut(PlanInput):
    id: int
    created_at: datetime
    updated_at: datetime


class SubscriptionInput(InputModel):
    client_id: int = Field(gt=0)
    plan_id: int = Field(gt=0)
    start_date: date
    expiry_date: date
    price: Money | None = None
    discount: Money = Decimal("0")
    status: Literal["trial", "active"] = "active"
    grace_days: int = Field(0, ge=0, le=365)
    auto_renew: bool = False
    notes: str | None = Field(None, max_length=10000)

    @model_validator(mode="after")
    def valid_dates(self):
        if self.expiry_date < self.start_date:
            raise ValueError("Expiry must be on or after start date")
        return self


class SubscriptionOut(InputModel):
    id: int
    client_id: int
    plan_id: int
    start_date: date
    expiry_date: date
    billing_cycle: Cycle
    price: Decimal
    discount: Decimal
    final_amount: Decimal
    currency: str
    status: str
    display_status: str
    grace_until: date
    in_grace_period: bool
    grace_days: int
    auto_renew: bool
    notes: str | None
    created_at: datetime
    updated_at: datetime


class RenewalInput(InputModel):
    request_id: str = Field(min_length=8, max_length=100)
    expiry_date: date | None = None
    notes: str | None = Field(None, max_length=10000)


class PlanChange(InputModel):
    plan_id: int = Field(gt=0)
    price: Money | None = None
    discount: Money = Decimal("0")
    notes: str | None = Field(None, max_length=10000)


class SubscriptionSettings(InputModel):
    status: Literal["trial", "active", "suspended", "cancelled"]
    grace_days: int = Field(0, ge=0, le=365)
    auto_renew: bool = False
    notes: str | None = Field(None, max_length=10000)


class HistoryOut(InputModel):
    id: int
    subscription_id: int
    action: str
    actor_id: int
    details: dict
    created_at: datetime


class ItemInput(InputModel):
    description: str = Field(min_length=1, max_length=500)
    quantity: ExactDecimal = Field(gt=0, max_digits=12, decimal_places=3)
    unit_price: Money


class ItemOut(ItemInput):
    id: int
    amount: Decimal
    position: int


class InvoiceInput(InputModel):
    client_id: int = Field(gt=0)
    subscription_id: int | None = Field(None, gt=0)
    issue_date: date
    due_date: date
    currency: Currency = "INR"
    items: list[ItemInput] = Field(min_length=1, max_length=100)
    discount: Money = Decimal("0")
    tax_rate: ExactDecimal = Field(Decimal("0"), ge=0, le=100, max_digits=5, decimal_places=2)
    notes: str | None = Field(None, max_length=10000)

    @model_validator(mode="after")
    def valid_dates(self):
        if self.due_date < self.issue_date:
            raise ValueError("Due date must be on or after issue date")
        return self


class InvoiceOut(InputModel):
    id: int
    number: str
    client_id: int
    subscription_id: int | None
    issue_date: date
    due_date: date
    currency: str
    subtotal: Decimal
    discount: Decimal
    tax_rate: Decimal
    tax: Decimal
    total: Decimal
    paid: Decimal
    outstanding: Decimal
    status: str
    state: str
    notes: str | None
    client_snapshot: dict
    issuer_snapshot: dict | None
    items: list[ItemOut]
    created_at: datetime
    updated_at: datetime


class PaymentInput(InputModel):
    invoice_id: int = Field(gt=0)
    amount: Money = Field(gt=0)
    date: date
    method: str = Field(min_length=1, max_length=80)
    reference: str | None = Field(None, max_length=200)
    notes: str | None = Field(None, max_length=10000)
    request_id: str = Field(min_length=8, max_length=100)

    @field_validator("reference")
    @classmethod
    def normalized_reference_fits(cls, value):
        # Unicode case-folding can expand characters (for example, ß -> ss).
        # Bound the duplicate-detection key before any database write.
        if value and len(value.casefold()) > 200:
            raise ValueError("Payment reference must fit 200 characters after case-folding")
        return value


class PaymentOut(InputModel):
    id: int
    invoice_id: int
    client_id: int
    amount: Decimal
    currency: str
    date: date
    method: str
    reference: str | None
    notes: str | None
    recorded_by: int
    created_at: datetime
    status: Literal["recorded", "reversed"]
    reversal_reason: str | None


class ReversalInput(InputModel):
    reason: str = Field(min_length=5, max_length=5000)


class ExpenseCategoryInput(InputModel):
    name: str = Field(min_length=1, max_length=120)
    is_active: bool = True


class ExpenseCategoryOut(ExpenseCategoryInput):
    id: int


class ExpenseInput(InputModel):
    date: date
    amount: Money = Field(gt=0)
    currency: Currency = "INR"
    category_id: int = Field(gt=0)
    vendor: str = Field(min_length=1, max_length=200)
    method: str = Field(min_length=1, max_length=80)
    paid_by: int = Field(gt=0)
    reference: str | None = Field(None, max_length=200)
    notes: str | None = Field(None, max_length=10000)


class ExpenseOut(ExpenseInput):
    id: int
    status: str
    created_by: int
    created_at: datetime
    updated_at: datetime
