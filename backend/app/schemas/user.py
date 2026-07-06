from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole


class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    username: str = Field(..., min_length=3, max_length=60)
    email: EmailStr
    role: UserRole = UserRole.member


class UserCreate(UserBase):
    password: str = Field(..., min_length=8)


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[UserRole] = None
    profile_picture: Optional[str] = None


class UserOut(UserBase):
    id: int
    profile_picture: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
