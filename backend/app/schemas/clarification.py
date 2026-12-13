import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.clarification import (
    ClarificationApplicationStatus,
    ClarificationAuditAction,
    ClarificationFieldType,
    ClarificationFormStatus,
    ClarificationSubmissionStatus,
    ClientResponseReviewStatus,
)
from app.schemas.outputs import ScopeVersionRead


class ClarificationFormItemInput(BaseModel):
    question_id: uuid.UUID | None = None
    requirement_id: uuid.UUID | None = None
    prompt_text: str = Field(..., min_length=3, max_length=2000)
    helper_text: str | None = Field(default=None, max_length=1000)
    field_type: ClarificationFieldType = ClarificationFieldType.LONG_TEXT
    options_json: list[str] | None = None
    is_required: bool = True
    display_order: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_choice_options(self) -> "ClarificationFormItemInput":
        if self.field_type == ClarificationFieldType.SINGLE_CHOICE:
            if not self.options_json or len(self.options_json) < 2:
                raise ValueError(
                    "SINGLE_CHOICE items require at least 2 options in options_json."
                )
        return self


class ClarificationFormCreateRequest(BaseModel):
    brief_id: uuid.UUID | None = None
    title: str = Field(
        default="Project Scope Clarification Form", min_length=3, max_length=255
    )
    description: str | None = Field(default=None, max_length=2000)
    allow_multiple_submissions: bool = False
    expires_in_days: int = Field(default=7, ge=1, le=90)
    publish_immediately: bool = True
    question_ids: list[uuid.UUID] | None = None
    requirement_ids: list[uuid.UUID] | None = None
    custom_items: list[ClarificationFormItemInput] = Field(default_factory=list)


class ClarificationFormItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    form_id: uuid.UUID
    question_id: uuid.UUID | None
    requirement_id: uuid.UUID | None
    prompt_text: str
    helper_text: str | None
    field_type: ClarificationFieldType
    options_json: list[str] | dict[str, Any] | None
    is_required: bool
    display_order: int
    created_at: datetime
    updated_at: datetime


class ClarificationFormRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    brief_id: uuid.UUID | None
    alignment_id: uuid.UUID
    title: str
    description: str | None
    status: ClarificationFormStatus
    allow_multiple_submissions: bool
    created_at: datetime
    updated_at: datetime
    items: list[ClarificationFormItemRead] = Field(default_factory=list)


class ClarificationFormCreateResponse(BaseModel):
    form: ClarificationFormRead
    share_token: str
    expires_at: datetime | None


# --- Public Client Schemas (Strictly Sanitized) ---
class PublicClarificationItemView(BaseModel):
    id: uuid.UUID
    prompt_text: str
    helper_text: str | None
    field_type: ClarificationFieldType
    options_json: list[str] | dict[str, Any] | None
    is_required: bool
    display_order: int


class PublicClarificationFormView(BaseModel):
    title: str
    description: str | None
    project_name: str
    status: ClarificationFormStatus
    allow_multiple_submissions: bool
    expires_at: datetime | None
    items: list[PublicClarificationItemView]
    non_binding_notice: str = (
        "This clarification form collects project details for developer review and does "
        "not constitute a legally binding agreement."
    )


class PublicAnswerInput(BaseModel):
    form_item_id: uuid.UUID
    response_text: str = Field(..., min_length=1, max_length=5000)


class PublicFormSubmitRequest(BaseModel):
    respondent_name: str | None = Field(default=None, max_length=120)
    respondent_email: str | None = Field(default=None, max_length=255)
    answers: list[PublicAnswerInput] = Field(..., min_length=1)


class PublicFormSubmitResponse(BaseModel):
    submission_id: uuid.UUID
    status: ClarificationSubmissionStatus
    submitted_at: datetime
    answer_count: int
    message: str = "Clarification responses submitted for developer review."


# --- Developer Review & Audit Schemas ---
class DeveloperClientResponseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    alignment_id: uuid.UUID
    submission_id: uuid.UUID | None
    form_item_id: uuid.UUID | None
    requirement_id: uuid.UUID | None
    question_id: uuid.UUID | None
    response_text: str
    review_status: ClientResponseReviewStatus
    reviewed_by_id: uuid.UUID | None
    reviewed_at: datetime | None
    reviewer_notes: str | None
    created_at: datetime


class ClarificationSubmissionWithResponsesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    form_id: uuid.UUID
    alignment_id: uuid.UUID
    respondent_name: str | None
    respondent_email: str | None
    status: ClarificationSubmissionStatus
    submitted_at: datetime
    responses: list[DeveloperClientResponseRead] = Field(default_factory=list)


class ReviewDecisionRequest(BaseModel):
    action: ClarificationAuditAction
    notes: str | None = Field(default=None, max_length=2000)


class ClarificationAuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    response_id: uuid.UUID
    actor_id: uuid.UUID | None
    action: ClarificationAuditAction
    previous_state: dict[str, Any]
    new_state: dict[str, Any]
    notes: str | None
    created_at: datetime


# --- Phase 5: Approved Clarifications & Scope Application Schemas ---
class ApprovedClarificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    brief_id: uuid.UUID | None
    response_id: uuid.UUID
    requirement_id: uuid.UUID | None
    question_id: uuid.UUID | None
    original_source_excerpt: str | None
    approved_text: str
    approved_by_id: uuid.UUID | None
    approved_at: datetime
    application_status: ClarificationApplicationStatus
    applied_scope_version_id: uuid.UUID | None
    applied_by_id: uuid.UUID | None
    applied_at: datetime | None
    target_section: str | None
    is_scope_change: bool
    audit_metadata: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


class ApplyClarificationRequest(BaseModel):
    target_section: str | None = Field(default=None, max_length=60)
    mark_as_scope_change: bool = False
    create_checklist_item: bool = False
    checklist_title: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)


class ScopeApplicationResult(BaseModel):
    approved_clarification: ApprovedClarificationRead
    scope_version: ScopeVersionRead
    updated_brief_section: str
    is_scope_change: bool


class ClarificationTraceabilityItem(BaseModel):
    approved_clarification: ApprovedClarificationRead
    requirement_title: str | None = None
    requirement_classification: str | None = None
    original_source_excerpt: str | None = None
    question_text: str | None = None
    scope_version_number: int | None = None
