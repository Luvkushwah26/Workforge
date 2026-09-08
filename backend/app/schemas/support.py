from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, EmailStr, Field, field_validator

from app.schemas.customers import InputModel

Priority = Literal["low", "normal", "high", "urgent"]
TicketStatus = Literal["open", "assigned", "in_progress", "waiting_for_client", "resolved", "closed"]


class SupportCategoryInput(InputModel):
    name: str = Field(min_length=1, max_length=100)
    sla_hours: int = Field(24, ge=1, le=8760)
    is_active: bool = True


class SupportCategoryOut(SupportCategoryInput):
    id: int


class TicketInput(InputModel):
    client_id: int = Field(gt=0)
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=20000)
    category_id: int = Field(gt=0)
    priority: Priority = "normal"
    assigned_to: int | None = Field(None, gt=0)


class TicketOut(TicketInput):
    id: int
    number: str
    status: TicketStatus
    created_by: int | None
    source: str
    source_metadata: dict
    contact: dict
    created_at: datetime
    updated_at: datetime
    sla_due_at: datetime | None
    resolved_at: datetime | None
    first_response_at: datetime | None


class ExternalTicketOut(InputModel):
    id: int
    number: str
    subject: str
    description: str
    priority: Priority
    status: TicketStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class AssignmentInput(InputModel):
    assigned_to: int | None = Field(None, gt=0)


class StatusInput(InputModel):
    status: TicketStatus


class MessageInput(InputModel):
    content: str = Field(min_length=1, max_length=20000)
    is_internal: bool = False


class ExternalMessageInput(InputModel):
    content: str = Field(min_length=1, max_length=20000)


class MessageOut(MessageInput):
    id: int
    ticket_id: int
    author_id: int | None
    source: str
    created_at: datetime


class CredentialInput(InputModel):
    name: str = Field(min_length=1, max_length=120)
    expires_at: AwareDatetime | None = None


class CredentialOut(CredentialInput):
    id: int
    client_id: int
    public_id: str
    is_active: bool
    last_used_at: datetime | None
    created_at: datetime


class CredentialIssued(CredentialOut):
    api_key: str


class ExternalMessageOut(InputModel):
    id: int
    content: str
    source: str
    created_at: datetime


class ExternalDocumentOut(InputModel):
    id: int
    original_filename: str
    content_type: str | None
    size: int | None
    created_at: datetime


class ContactInput(InputModel):
    name: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=40)
    email: EmailStr | None = None


class ExternalTicketInput(InputModel):
    external_client_id: str = Field(min_length=1, max_length=32)
    request_id: str = Field(min_length=1, max_length=120)
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=20000)
    category: str = Field("General", min_length=1, max_length=100)
    priority: Priority = "normal"
    contact: ContactInput = Field(default_factory=ContactInput)
    domain: str | None = Field(None, max_length=500)
    source_metadata: dict[str, str] = Field(default_factory=dict)

    @field_validator("source_metadata")
    @classmethod
    def bounded_metadata(cls, value):
        if len(value) > 20 or any(len(k) > 100 or len(v) > 1000 for k, v in value.items()):
            raise ValueError("Source metadata exceeds limits")
        if any(any(part in key.lower() for part in ["password", "secret", "token", "api_key", "authorization"]) for key in value):
            raise ValueError("Do not include credentials in source metadata")
        return value
