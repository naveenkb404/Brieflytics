import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ClientQuestionUpdate(BaseModel):
    question: str | None = Field(default=None, min_length=5, max_length=2000)
    reason: str | None = Field(default=None, max_length=2000)
    priority: str | None = Field(default=None, max_length=30)
    is_resolved: bool | None = None


class ClientQuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    question: str
    reason: str | None
    priority: str
    related_requirement_id: uuid.UUID | None
    is_resolved: bool
    created_at: datetime
