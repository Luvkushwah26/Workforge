from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Preferences(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")
    theme: Literal["light", "dark", "system"] = "system"
    accent: Literal["blue", "purple", "green", "orange", "rose"] = "orange"
    notifications_enabled: bool = True


class RoleInput(BaseModel):
    name: str = Field(min_length=1, max_length=80, pattern=r"^[a-z][a-z0-9_-]*$")
    description: str = Field(default="", max_length=255)
    permissions: list[str] = Field(default_factory=list, max_length=200)


class RoleAssignments(BaseModel):
    role_ids: list[int] = Field(max_length=30)
