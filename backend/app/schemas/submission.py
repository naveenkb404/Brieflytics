import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SubmissionCreate(BaseModel):
    project_id: uuid.UUID
    original_request: str = Field(..., min_length=20, max_length=25000)

    @field_validator("original_request")
    @classmethod
    def ensure_non_blank_request(cls, value: str) -> str:
        # Preserve original text verbatim while rejecting whitespace-only payloads.
        if len(value.strip()) < 20:
            raise ValueError("Project request must contain at least 20 non-whitespace characters.")
        return value


class SubmissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    original_request: str
    character_count: int
    analysis_status: str
    created_at: datetime
    updated_at: datetime
