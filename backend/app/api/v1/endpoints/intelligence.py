import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.rate_limit import enforce_ai_rate_limit
from app.database.session import get_db
from app.models.user import User
from app.schemas.outputs import (
    ScopeChangeAnalyzeRequest,
    ScopeChangeAnalyzeResponse,
    ScopeIntelligenceResponse,
    SowDraftResponse,
)
from app.services.scope_intelligence_service import ScopeIntelligenceService

router = APIRouter(tags=["Advanced Intelligence & SoW"])


@router.get(
    "/projects/{project_id}/scope-intelligence",
    response_model=ScopeIntelligenceResponse,
    summary="Rule-based scope risk and ambiguity heatmap estimate",
)
async def get_scope_intelligence(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScopeIntelligenceResponse:
    return await ScopeIntelligenceService(db).get_scope_intelligence(
        project_id=project_id, owner_id=current_user.id
    )


@router.post(
    "/projects/{project_id}/scope-changes/analyze",
    response_model=ScopeChangeAnalyzeResponse,
    dependencies=[Depends(enforce_ai_rate_limit)],
    summary="Compare new client request against agreed scope baseline",
)
async def analyze_scope_changes(
    project_id: uuid.UUID,
    payload: ScopeChangeAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScopeChangeAnalyzeResponse:
    return await ScopeIntelligenceService(db).analyze_scope_change(
        project_id=project_id,
        owner_id=current_user.id,
        new_request=payload.new_request,
    )


@router.post(
    "/projects/{project_id}/sow/generate",
    response_model=SowDraftResponse,
    dependencies=[Depends(enforce_ai_rate_limit)],
    summary="Generate an editable Statement of Work draft requiring human review",
)
async def generate_sow_draft(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SowDraftResponse:
    return await ScopeIntelligenceService(db).generate_sow_draft(
        project_id=project_id, owner_id=current_user.id
    )
