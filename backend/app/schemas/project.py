import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    project_name: str = Field(..., min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: str = Field(default="draft", max_length=50)


class ProjectUpdate(BaseModel):
    project_name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: str | None = Field(default=None, max_length=50)


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    project_name: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime
