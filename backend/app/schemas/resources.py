from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from pydantic import Field, field_validator, model_validator
from app.schemas.customers import InputModel
from app.schemas.finance import Currency, Money


class CategoryInput(InputModel):
    name: str = Field(min_length=1, max_length=100)
    is_active: bool = True


class CategoryOut(CategoryInput):
    id: int


class ArticleInput(InputModel):
    title: str = Field(min_length=1, max_length=250)
    category_id: int = Field(gt=0)
    content: str = Field(min_length=1, max_length=100000)
    status: Literal["draft", "published", "archived"] = "draft"
    tags: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("tags")
    @classmethod
    def tags_valid(cls, value):
        tags = sorted({item.strip().lower() for item in value if item.strip()})
        if any(len(item) > 60 for item in tags):
            raise ValueError("Tags must fit 60 characters each")
        return tags


class ArticleOut(ArticleInput):
    id: int
    author_id: int
    created_at: datetime
    updated_at: datetime


class ArticleLink(InputModel):
    article_id: int = Field(gt=0)


class AssetInput(InputModel):
    name: str = Field(min_length=1, max_length=200)
    category_id: int = Field(gt=0)
    provider: str | None = Field(None, max_length=200)
    reference: str | None = Field(None, max_length=250)
    employee_id: int | None = Field(None, gt=0)
    client_id: int | None = Field(None, gt=0)
    start_date: date | None = None
    expiry_date: date | None = None
    cost: Money | None = None
    currency: Currency = "INR"
    status: Literal["active", "in_stock", "maintenance", "retired", "lost"] = "active"
    notes: str | None = Field(None, max_length=10000)

    @model_validator(mode="after")
    def dates_valid(self):
        if self.start_date and self.expiry_date and self.expiry_date < self.start_date:
            raise ValueError("Expiry must be on or after start date")
        return self


class AssetOut(AssetInput):
    cost: Decimal | None
    id: int
    code: str
    created_at: datetime
    updated_at: datetime
