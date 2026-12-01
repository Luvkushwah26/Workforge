from datetime import date, datetime
from decimal import Decimal
from typing import Generic, Literal, TypeVar

from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

T = TypeVar("T")
Stage = Literal["new", "contacted", "demo_scheduled", "demo_completed", "proposal", "negotiation", "won", "lost"]


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    offset: int
    limit: int


class InputModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", from_attributes=True)


class ClientInput(InputModel):
    name: str = Field(min_length=1, max_length=200)
    legal_name: str | None = Field(None, max_length=200)
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=40)
    whatsapp: str | None = Field(None, max_length=40)
    address: str | None = Field(None, max_length=5000)
    city: str | None = Field(None, max_length=100)
    state: str | None = Field(None, max_length=100)
    postal_code: str | None = Field(None, max_length=20)
    website: str | None = Field(None, max_length=500)
    panel_url: str | None = Field(None, max_length=500)
    status: Literal["active", "inactive"] = "active"
    joining_date: date | None = None
    account_manager_id: int | None = Field(None, gt=0)
    notes: str | None = Field(None, max_length=20000)

    @field_validator("website", "panel_url")
    @classmethod
    def safe_url(cls, value):
        if value:
            from pydantic import HttpUrl, TypeAdapter
            return str(TypeAdapter(HttpUrl).validate_python(value))
        return None


class ClientOut(ClientInput):
    status: Literal["active", "inactive", "archived"]
    id: int
    code: str
    created_by: int
    created_at: datetime
    updated_at: datetime


class ContactInput(InputModel):
    name: str = Field(min_length=1, max_length=200)
    designation: str | None = Field(None, max_length=120)
    phone: str | None = Field(None, max_length=40)
    whatsapp: str | None = Field(None, max_length=40)
    email: EmailStr | None = None
    is_primary: bool = False
    notes: str | None = Field(None, max_length=5000)


class ContactOut(ContactInput):
    id: int
    client_id: int
    created_at: datetime
    updated_at: datetime


class ProductInput(InputModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(None, max_length=5000)
    is_active: bool = True


class ProductOut(ProductInput):
    id: int


class InstallationInput(InputModel):
    product_id: int = Field(gt=0)
    domain: str | None = Field(None, max_length=500)
    deployment_date: date | None = None
    status: Literal["planned", "active", "suspended", "retired"] = "active"
    version: str | None = Field(None, max_length=80)
    server_notes: str | None = Field(None, max_length=5000)
    biometric_enabled: bool = False
    whatsapp_enabled: bool = False
    mobile_app_enabled: bool = False
    notes: str | None = Field(None, max_length=10000)


class InstallationOut(InstallationInput):
    id: int
    client_id: int
    created_at: datetime
    updated_at: datetime
    product: ProductOut


class NoteInput(InputModel):
    content: str = Field(min_length=1, max_length=20000)


class NoteOut(NoteInput):
    id: int
    client_id: int
    author_id: int
    created_at: datetime
    updated_at: datetime


class LeadInput(InputModel):
    name: str = Field(min_length=1, max_length=200)
    organization: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=40)
    email: EmailStr | None = None
    source: str | None = Field(None, max_length=120)
    product_id: int | None = Field(None, gt=0)
    assigned_to: int | None = Field(None, gt=0)
    stage: Stage = "new"
    expected_value: Decimal = Field(Decimal("0.00"), ge=0, max_digits=14, decimal_places=2)
    next_follow_up: AwareDatetime | None = None
    notes: str | None = Field(None, max_length=20000)


class LeadOut(LeadInput):
    id: int
    created_by: int
    converted_client_id: int | None
    converted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class OpportunityInput(InputModel):
    title: str = Field(min_length=1, max_length=200)
    lead_id: int | None = Field(None, gt=0)
    client_id: int | None = Field(None, gt=0)
    product_id: int | None = Field(None, gt=0)
    assigned_to: int | None = Field(None, gt=0)
    stage: Stage = "new"
    expected_value: Decimal = Field(Decimal("0.00"), ge=0, max_digits=14, decimal_places=2)
    expected_close_date: date | None = None
    notes: str | None = Field(None, max_length=20000)

    @model_validator(mode="after")
    def customer_required(self):
        if not self.lead_id and not self.client_id:
            raise ValueError("Link an opportunity to a lead or client")
        return self


class OpportunityOut(OpportunityInput):
    id: int
    created_by: int
    created_at: datetime
    updated_at: datetime


class StageInput(InputModel):
    stage: Stage


class FollowUpInput(InputModel):
    lead_id: int | None = Field(None, gt=0)
    opportunity_id: int | None = Field(None, gt=0)
    assigned_to: int = Field(gt=0)
    due_at: AwareDatetime
    subject: str = Field(min_length=1, max_length=200)
    notes: str | None = Field(None, max_length=10000)

    @model_validator(mode="after")
    def one_target(self):
        if bool(self.lead_id) == bool(self.opportunity_id):
            raise ValueError("Choose exactly one lead or opportunity")
        return self


class FollowUpState(InputModel):
    status: Literal["pending", "completed", "cancelled"]


class FollowUpOut(FollowUpInput):
    id: int
    status: str
    completed_at: datetime | None
    created_by: int
    created_at: datetime
    updated_at: datetime
