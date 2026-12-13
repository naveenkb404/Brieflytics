import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.rate_limit import InMemoryRateLimiter
from app.database.session import get_db
from app.models.clarification import ClarificationApplicationStatus
from app.models.user import User
from app.schemas.clarification import (
    ApplyClarificationRequest,
    ApprovedClarificationRead,
    ClarificationAuditLogRead,
    ClarificationFormCreateRequest,
    ClarificationFormCreateResponse,
    ClarificationFormRead,
    ClarificationSubmissionWithResponsesRead,
    ClarificationTraceabilityItem,
    DeveloperClientResponseRead,
    PublicClarificationFormView,
    PublicFormSubmitRequest,
    PublicFormSubmitResponse,
    ReviewDecisionRequest,
    ScopeApplicationResult,
)
from app.schemas.outputs import ScopeVersionRead
from app.services.clarification_service import ClarificationService

router = APIRouter(tags=["Clarification Workflow"])

_public_clarify_limiter = InMemoryRateLimiter(max_requests=20, window_seconds=60)


def _enforce_public_rate_limit(request: Request) -> None:
    client_host = request.client.host if request.client else "unknown"
    _public_clarify_limiter.check(f"clarify:{client_host}")


# --- Public Client Endpoints (Token-Protected, No Account Required) ---


@router.get(
    "/clarify/{token}",
    response_model=PublicClarificationFormView,
)
async def get_public_clarification_form(
    token: str,
    _: None = Depends(_enforce_public_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> PublicClarificationFormView:
    service = ClarificationService(db)
    return await service.get_public_form(token)


@router.post(
    "/clarify/{token}/submit",
    response_model=PublicFormSubmitResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_public_clarification_form(
    token: str,
    payload: PublicFormSubmitRequest,
    _: None = Depends(_enforce_public_rate_limit),
    db: AsyncSession = Depends(get_db),
) -> PublicFormSubmitResponse:
    service = ClarificationService(db)
    return await service.submit_public_response(token, payload)


# --- Authenticated Developer Endpoints ---


@router.post(
    "/projects/{project_id}/clarification-forms",
    response_model=ClarificationFormCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_clarification_form(
    project_id: uuid.UUID,
    payload: ClarificationFormCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClarificationFormCreateResponse:
    service = ClarificationService(db)
    return await service.create_clarification_form(project_id, current_user.id, payload)


@router.get(
    "/projects/{project_id}/clarification-forms",
    response_model=list[ClarificationFormRead],
)
async def list_project_clarification_forms(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClarificationFormRead]:
    service = ClarificationService(db)
    return await service.list_project_forms(project_id, current_user.id)


@router.post(
    "/clarification-forms/{form_id}/publish",
    response_model=ClarificationFormRead,
)
async def publish_clarification_form(
    form_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClarificationFormRead:
    service = ClarificationService(db)
    return await service.publish_clarification_form(form_id, current_user.id)


@router.get(
    "/projects/{project_id}/clarification-responses",
    response_model=list[ClarificationSubmissionWithResponsesRead],
)
async def list_project_clarification_responses(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClarificationSubmissionWithResponsesRead]:
    service = ClarificationService(db)
    return await service.list_project_responses(project_id, current_user.id)


@router.post(
    "/clarification-responses/{response_id}/review",
    response_model=DeveloperClientResponseRead,
)
async def review_clarification_response(
    response_id: uuid.UUID,
    payload: ReviewDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DeveloperClientResponseRead:
    service = ClarificationService(db)
    return await service.review_client_response(response_id, current_user.id, payload)


@router.get(
    "/projects/{project_id}/clarification-audit",
    response_model=list[ClarificationAuditLogRead],
)
async def get_project_clarification_audit(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClarificationAuditLogRead]:
    service = ClarificationService(db)
    return await service.get_clarification_audit_history(project_id, current_user.id)


@router.get(
    "/projects/{project_id}/approved-clarifications",
    response_model=list[ApprovedClarificationRead],
)
async def list_project_approved_clarifications(
    project_id: uuid.UUID,
    application_status: ClarificationApplicationStatus | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ApprovedClarificationRead]:
    service = ClarificationService(db)
    return await service.list_approved_clarifications(
        project_id, current_user.id, status_filter=application_status
    )


@router.post(
    "/clarification-responses/{response_id}/apply",
    response_model=ScopeApplicationResult,
)
async def apply_approved_clarification_to_scope(
    response_id: uuid.UUID,
    payload: ApplyClarificationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScopeApplicationResult:
    service = ClarificationService(db)
    return await service.apply_approved_clarification(
        response_id, current_user.id, payload
    )


@router.get(
    "/projects/{project_id}/scope-versions",
    response_model=list[ScopeVersionRead],
)
async def list_project_scope_versions(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ScopeVersionRead]:
    service = ClarificationService(db)
    return await service.list_scope_versions(project_id, current_user.id)


@router.get(
    "/projects/{project_id}/clarification-traceability",
    response_model=list[ClarificationTraceabilityItem],
)
async def get_project_clarification_traceability(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClarificationTraceabilityItem]:
    service = ClarificationService(db)
    return await service.get_clarification_traceability(project_id, current_user.id)
