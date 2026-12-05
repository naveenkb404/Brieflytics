import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectBriefUpdate(BaseModel):
    project_overview: str | None = None
    objectives: str | None = None
    deliverables: str | None = None
    technical_constraints: str | None = None
    responsibilities: str | None = None
    timeline: str | None = None
    scope_boundaries: str | None = None
    definition_of_done: str | None = None
    unresolved_decisions: str | None = None


class ProjectBriefRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    analysis_id: uuid.UUID | None
    project_overview: str | None
    objectives: str | None
    deliverables: str | None
    technical_constraints: str | None
    responsibilities: str | None
    timeline: str | None
    scope_boundaries: str | None
    definition_of_done: str | None
    unresolved_decisions: str | None
    created_at: datetime
    updated_at: datetime


class ChecklistItemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    is_completed: bool = False
    is_confirmed: bool = False


class ChecklistItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    is_completed: bool | None = None
    is_confirmed: bool | None = None


class ChecklistItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    brief_id: uuid.UUID
    title: str
    description: str | None
    is_completed: bool
    is_confirmed: bool
    created_at: datetime
