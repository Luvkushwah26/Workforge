from datetime import datetime

from pydantic import ConfigDict, BaseModel, Field


class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=20000)


class CommentOut(BaseModel):
    id: int
    task_id: int
    user_id: int
    author_name: str | None = None
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
