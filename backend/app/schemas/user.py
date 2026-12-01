from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.user import UserRole


class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    username: str = Field(..., min_length=3, max_length=60)
    email: EmailStr
    role: UserRole = UserRole.member


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

    @field_validator("password")
    @classmethod
    def password_bytes(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    is_active: int | None = Field(default=None, ge=0, le=1)
    profile_picture: Optional[str] = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def required_fields_not_null(self):
        if any(getattr(self, field) is None for field in self.model_fields_set & {"name", "email", "role", "is_active"}):
            raise ValueError("Name, email and role cannot be null")
        if self.name is not None and not self.name.strip():
            raise ValueError("Name cannot be blank")
        return self


class UserOut(UserBase):
    id: int
    is_active: int = 1
    profile_picture: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
