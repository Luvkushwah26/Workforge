from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.schemas.task import TaskCreate
from app.models.task import TaskPriority, TaskStatus


class BulkTasks(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tasks: list[TaskCreate] = Field(min_length=1, max_length=100)


class BulkAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ids: list[int] = Field(min_length=1, max_length=100)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assigned_to: int | None = Field(default=None, gt=0)
    category_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_changes(self):
        fields = self.model_fields_set - {"ids"}
        if not fields or any(getattr(self, f) is None for f in fields & {"status", "priority"}):
            raise ValueError("Provide at least one valid change")
        return self


class ChecklistInput(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    completed: bool = False


class ChecklistUpdate(BaseModel):
    items: list[ChecklistInput] = Field(max_length=200)


class DependencyInput(BaseModel):
    depends_on_id: int = Field(gt=0)


class TagsInput(BaseModel):
    names: list[str] = Field(max_length=30)


class RecurrenceInput(BaseModel):
    frequency: Literal["daily", "weekly", "monthly", "custom"]
    interval: int = Field(default=1, ge=1, le=365)
    next_at: datetime
    enabled: bool = True

    @model_validator(mode="after")
    def timezone_required(self):
        if self.next_at.tzinfo is None:
            raise ValueError("next_at must include timezone")
        return self


class FilterInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    filters: dict[str, str | int] = Field(default_factory=dict)

    @model_validator(mode="after")
    def known_filters(self):
        if set(self.filters) - {"project_id", "category_id", "client_id", "assigned_to", "status", "priority", "search", "tag"}:
            raise ValueError("Unknown task filter")
        if any(len(str(value)) > 200 for value in self.filters.values()):
            raise ValueError("Filter value too long")
        return self


class TemplateTask(TaskCreate):
    project_id: int | None = Field(default=None, gt=0)


class TemplateInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    tasks: list[TemplateTask] = Field(min_length=1, max_length=100)
