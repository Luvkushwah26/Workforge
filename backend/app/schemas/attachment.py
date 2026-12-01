from datetime import datetime
from typing import Optional

from pydantic import ConfigDict, BaseModel


class AttachmentOut(BaseModel):
    id: int
    task_id: int
    uploaded_by: int
    original_filename: str
    file_type: Optional[str] = None
    file_size: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
