from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.task import TaskPriority, TaskStatus
from app.schemas.user import UserOut


class ProjectSummary(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class CategorySummary(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class TaskBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    project_id: int = Field(gt=0)
    category_id: Optional[int] = Field(default=None, gt=0)
    client_id: Optional[int] = Field(default=None, gt=0)
    assigned_to: Optional[int] = Field(default=None, gt=0)
    priority: TaskPriority = TaskPriority.medium
    status: TaskStatus = TaskStatus.todo
    deadline: Optional[datetime] = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    project_id: Optional[int] = Field(default=None, gt=0)
    category_id: Optional[int] = Field(default=None, gt=0)
    client_id: Optional[int] = Field(default=None, gt=0)
    assigned_to: Optional[int] = Field(default=None, gt=0)
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    deadline: Optional[datetime] = None

    @model_validator(mode="after")
    def non_nullable_fields(self):
        for field in self.model_fields_set & {"title", "project_id", "priority", "status"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class TaskOut(TaskBase):
    id: int
    created_by: int
    created_at: datetime
    updated_at: datetime
    assignee: Optional[UserOut] = None
    creator: Optional[UserOut] = None
    project: Optional[ProjectSummary] = None
    category: Optional[CategorySummary] = None

    model_config = ConfigDict(from_attributes=True)
