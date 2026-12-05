import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.analysis import RequirementClassification


class AnalysisResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    submission_id: uuid.UUID
    total_requirements: int
    confirmed_count: int
    unclear_count: int
    missing_count: int
    analysis_summary: str | None
    created_at: datetime


class RequirementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    title: str
    description: str | None
    category: str
    classification: RequirementClassification
    source_excerpt: str | None
    explanation: str | None
    priority: str
    is_resolved: bool
    created_at: datetime
    updated_at: datetime


class RequirementUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=100)
    classification: RequirementClassification | None = None
    explanation: str | None = None
    priority: str | None = Field(default=None, max_length=30)
    is_resolved: bool | None = None


class ExtractedRequirementSchema(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(default="")
    category: str = Field(..., min_length=1, max_length=100)
    classification: RequirementClassification
    source_excerpt: str | None = None
    explanation: str = Field(default="")
    priority: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"

    @model_validator(mode="after")
    def enforce_missing_no_excerpt(self) -> "ExtractedRequirementSchema":
        if self.classification == RequirementClassification.MISSING:
            self.source_excerpt = None
        return self


class AmbiguityItemSchema(BaseModel):
    phrase: str
    reason: str
    source_excerpt: str | None = None


class SummaryCountsSchema(BaseModel):
    confirmed: int = Field(default=0, ge=0)
    unclear: int = Field(default=0, ge=0)
    missing: int = Field(default=0, ge=0)


class StructuredAnalysisPayload(BaseModel):
    project_summary: str = Field(..., min_length=1)
    requirements: list[ExtractedRequirementSchema] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    ambiguities: list[AmbiguityItemSchema] = Field(default_factory=list)
    summary_counts: SummaryCountsSchema = Field(default_factory=SummaryCountsSchema)


class AnalysisRunResponse(BaseModel):
    analysis: AnalysisResultRead
    requirements: list[RequirementRead]
    structured_output: StructuredAnalysisPayload
