import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.rate_limit import enforce_ai_rate_limit
from app.database.session import get_db
from app.models.user import User
from app.schemas.analysis import (
    AnalysisResultRead,
    AnalysisRunResponse,
    RequirementRead,
    RequirementUpdate,
)
from app.schemas.common import PaginatedResponse
from app.services.ai_service import AIService
from app.services.analysis_service import AnalysisService

router = APIRouter(tags=["Analysis"])


def get_ai_service() -> AIService:
    """Dependency provider for the AI requirement-extraction service."""
    return AIService()


@router.post(
    "/submissions/{submission_id}/analyze",
    response_model=AnalysisRunResponse,
    dependencies=[Depends(enforce_ai_rate_limit)],
    summary="Run AI requirement analysis on a submission",
)
async def analyze_submission(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    ai_service: AIService = Depends(get_ai_service),
) -> AnalysisRunResponse:
    return await AnalysisService(db).analyze_submission(
        submission_id=submission_id,
        owner_id=current_user.id,
        ai_service=ai_service,
    )


@router.get("/analysis/{analysis_id}", response_model=AnalysisResultRead)
async def get_analysis(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisResultRead:
    analysis = await AnalysisService(db).get_owned_analysis(
        analysis_id, current_user.id
    )
    return AnalysisResultRead.model_validate(analysis)


@router.get("/submissions/{submission_id}/analysis", response_model=AnalysisResultRead)
async def get_analysis_by_submission(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisResultRead:
    analysis = await AnalysisService(db).get_analysis_by_submission(
        submission_id, current_user.id
    )
    return AnalysisResultRead.model_validate(analysis)


@router.get(
    "/analysis/{analysis_id}/requirements",
    response_model=PaginatedResponse[RequirementRead],
)
async def list_analysis_requirements(
    analysis_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[RequirementRead]:
    items, total = await AnalysisService(db).list_requirements(
        analysis_id, current_user.id, skip=skip, limit=limit
    )
    return PaginatedResponse[RequirementRead](
        items=[RequirementRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.patch("/requirements/{requirement_id}", response_model=RequirementRead)
async def update_requirement(
    requirement_id: uuid.UUID,
    payload: RequirementUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RequirementRead:
    req = await AnalysisService(db).update_requirement(
        requirement_id, current_user.id, payload
    )
    return RequirementRead.model_validate(req)
