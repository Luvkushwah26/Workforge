from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator
from app.schemas.customers import InputModel

DocumentEntity = Literal["company", "task", "client", "support_ticket", "project", "invoice", "expense", "employee", "knowledge_article", "asset"]


class DocumentInput(InputModel):
    title: str = Field(min_length=1, max_length=255)
    category_id: int | None = Field(None, gt=0)
    tags: list[str] = Field(default_factory=list, max_length=30)
    details: dict[str, str] = Field(default_factory=dict)
    notes: str | None = Field(None, max_length=10000)

    @field_validator("tags")
    @classmethod
    def valid_tags(cls, values):
        tags = sorted({v.strip().lower() for v in values if v.strip()})
        if any(len(v) > 60 for v in tags):
            raise ValueError("Tags must be at most 60 characters")
        return tags

    @field_validator("details")
    @classmethod
    def valid_details(cls, value):
        if len(value) > 30 or any(len(k) > 80 or len(v) > 1000 for k, v in value.items()):
            raise ValueError("Document metadata exceeds limits")
        return value


class DocumentOut(DocumentInput):
    id: int
    entity_type: str
    entity_id: int | None
    original_filename: str
    content_type: str | None
    size: int | None
    uploaded_by: int | None
    is_internal: bool
    created_at: datetime
    updated_at: datetime


class DocumentCategoryInput(InputModel):
    name: str = Field(min_length=1, max_length=100)


class DocumentCategoryOut(DocumentCategoryInput):
    id: int
