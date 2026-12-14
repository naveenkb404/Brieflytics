import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.brief import ChecklistItemRead, ProjectBriefRead
from app.schemas.question import ClientQuestionRead


class ChecklistProgressRead(BaseModel):
    total_items: int
    completed_items: int
    confirmed_items: int
    completion_percentage: float


class GenerateBriefResponse(BaseModel):
    brief: ProjectBriefRead
    checklist_items: list[ChecklistItemRead]
    checklist_progress: ChecklistProgressRead
    client_questions: list[ClientQuestionRead]


# --- Client Alignment Portal ---
class AlignmentCreateRequest(BaseModel):
    brief_id: uuid.UUID | None = None
    expires_in_days: int = Field(default=7, ge=1, le=90)
    revoke_existing: bool = True


class AlignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    brief_id: uuid.UUID
    status: str
    version_number: int
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AlignmentCreateResponse(BaseModel):
    alignment: AlignmentRead
    share_token: str
    notice: str = "Store this share token securely; it will not be shown again."


class AlignmentRequirementItem(BaseModel):
    id: uuid.UUID
    title: str
    category: str
    classification: str
    source_excerpt: str | None
    explanation: str | None


class AlignmentQuestionItem(BaseModel):
    id: uuid.UUID
    question: str
    reason: str | None
    priority: str
    is_resolved: bool


class PublicAlignmentView(BaseModel):
    project_name: str
    brief_overview: str | None
    status: str
    version_number: int
    expires_at: datetime | None
    confirmed_requirements: list[AlignmentRequirementItem]
    unclear_requirements: list[AlignmentRequirementItem]
    missing_requirements: list[AlignmentRequirementItem]
    questions: list[AlignmentQuestionItem]
    non_binding_notice: str = (
        "This alignment portal is for collaborative scope clarification only and does not "
        "constitute a legally binding agreement."
    )


class ClientResponseItemInput(BaseModel):
    requirement_id: uuid.UUID | None = None
    question_id: uuid.UUID | None = None
    response_text: str = Field(..., min_length=1, max_length=5000)


class ClientResponsesSubmitRequest(BaseModel):
    responses: list[ClientResponseItemInput] = Field(..., min_length=1)


class ClientResponseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    alignment_id: uuid.UUID
    requirement_id: uuid.UUID | None
    question_id: uuid.UUID | None
    response_text: str
    created_at: datetime


class AlignmentSubmitRequest(BaseModel):
    status: Literal["ready_for_review", "changes_requested", "agreed"] = "ready_for_review"
    notes: str | None = Field(default=None, max_length=2000)


class ScopeVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    brief_id: uuid.UUID
    previous_version_id: uuid.UUID | None = None
    created_by_id: uuid.UUID | None = None
    version_number: int
    version_snapshot: dict
    created_at: datetime


class ProjectAlignmentsListResponse(BaseModel):
    alignments: list[AlignmentRead]
    versions: list[ScopeVersionRead]


# --- Scope Intelligence ---
class RiskCategoryItem(BaseModel):
    category: str
    score: int
    level: Literal["LOW", "MODERATE", "HIGH"]
    explanation: str


class RiskIssueItem(BaseModel):
    title: str
    priority: Literal["HIGH", "MEDIUM", "LOW"]
    explanation: str
    requirement_id: uuid.UUID | None = None
    source_excerpt: str | None = None


class ScopeIntelligenceResponse(BaseModel):
    project_id: uuid.UUID
    overall_risk_score: int
    risk_level: Literal["LOW", "MODERATE", "HIGH"]
    is_estimate: bool = True
    disclaimer: str = (
        "Transparent rule-based estimate derived from current missing, unclear, and "
        "unresolved items. Not a validated statistical prediction."
    )
    score_breakdown: dict[str, int]
    risk_categories: list[RiskCategoryItem]
    identified_issues: list[RiskIssueItem]
    recommended_actions: list[str]


# --- Scope Creep Guardian ---
class ScopeChangeAnalyzeRequest(BaseModel):
    new_request: str = Field(..., min_length=10, max_length=25000)


class ScopeChangeFinding(BaseModel):
    requirement: str
    evidence_excerpt: str
    explanation: str


class ScopeChangeAnalyzeResponse(BaseModel):
    project_id: uuid.UUID
    baseline_version: int
    covered_requirements: list[ScopeChangeFinding]
    modified_requirements: list[ScopeChangeFinding]
    new_requirements: list[ScopeChangeFinding]
    potentially_out_of_scope: list[ScopeChangeFinding]
    suggested_client_response: str
    contractual_notice: str = (
        "Advisory comparison only. This tool does not automatically reject client "
        "requests or make contractual decisions."
    )


# --- Statement of Work Generator ---
class SowDraftResponse(BaseModel):
    project_id: uuid.UUID
    project_overview: str
    objectives: str
    scope_of_work: str
    deliverables: str
    responsibilities: str
    timeline: str
    exclusions: str
    acceptance_criteria: str
    pending_decisions: str
    requires_human_review: bool = True
    legal_notice: str = (
        "This generated Statement of Work draft requires human review and is not legal "
        "advice or an automatically binding contract."
    )
