import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.brief import ProjectBriefRead, ProjectBriefUpdate
from app.schemas.outputs import GenerateBriefResponse
from app.services.brief_generator_service import BriefGeneratorService
from app.services.brief_service import BriefService

router = APIRouter(tags=["Project Briefs"])


@router.post(
    "/analysis/{analysis_id}/generate-brief",
    response_model=GenerateBriefResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate structured brief, checklist, and client questions from analysis",
)
async def generate_brief_from_analysis(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GenerateBriefResponse:
    return await BriefGeneratorService(db).generate_from_analysis(
        analysis_id=analysis_id, owner_id=current_user.id
    )


@router.get("/briefs/{brief_id}", response_model=ProjectBriefRead)
async def get_brief(
    brief_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectBriefRead:
    brief = await BriefService(db).get_owned_brief(brief_id, current_user.id)
    return ProjectBriefRead.model_validate(brief)


@router.patch("/briefs/{brief_id}", response_model=ProjectBriefRead)
async def update_brief(
    brief_id: uuid.UUID,
    payload: ProjectBriefUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectBriefRead:
    brief = await BriefService(db).update_brief(brief_id, current_user.id, payload)
    return ProjectBriefRead.model_validate(brief)


@router.get("/projects/{project_id}/brief", response_model=ProjectBriefRead)
async def get_project_brief(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectBriefRead:
    brief = await BriefService(db).get_project_brief(project_id, current_user.id)
    return ProjectBriefRead.model_validate(brief)
