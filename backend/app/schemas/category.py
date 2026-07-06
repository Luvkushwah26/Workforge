from datetime import datetime

from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)


class CategoryOut(BaseModel):
    id: int
    name: str
    is_default: bool
    created_at: datetime

    class Config:
        from_attributes = True
