import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.outputs import (
    AlignmentCreateRequest,
    AlignmentCreateResponse,
    AlignmentRead,
    AlignmentSubmitRequest,
    ClientResponseRead,
    ClientResponsesSubmitRequest,
    ProjectAlignmentsListResponse,
    PublicAlignmentView,
)
from app.services.alignment_service import AlignmentService

router = APIRouter(tags=["Client Alignment Portal"])


@router.post(
    "/projects/{project_id}/alignment",
    response_model=AlignmentCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a secure shareable client alignment link",
)
async def create_project_alignment(
    project_id: uuid.UUID,
    payload: AlignmentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AlignmentCreateResponse:
    return await AlignmentService(db).create_alignment(
        project_id=project_id, owner_id=current_user.id, payload=payload
    )


@router.get(
    "/projects/{project_id}/alignment",
    response_model=ProjectAlignmentsListResponse,
    summary="List project alignment links and scope version history",
)
async def list_project_alignments(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectAlignmentsListResponse:
    return await AlignmentService(db).list_project_alignments(
        project_id=project_id, owner_id=current_user.id
    )


@router.get(
    "/alignment/{token}",
    response_model=PublicAlignmentView,
    summary="Client view of alignment portal via share token",
)
async def get_public_alignment(
    token: str, db: AsyncSession = Depends(get_db)
) -> PublicAlignmentView:
    return await AlignmentService(db).get_public_alignment(token)


@router.post(
    "/alignment/{token}/responses",
    response_model=list[ClientResponseRead],
    status_code=status.HTTP_201_CREATED,
    summary="Submit client clarification responses via share token",
)
async def submit_alignment_responses(
    token: str,
    payload: ClientResponsesSubmitRequest,
    db: AsyncSession = Depends(get_db),
) -> list[ClientResponseRead]:
    return await AlignmentService(db).submit_client_responses(token, payload)


@router.post(
    "/alignment/{token}/submit",
    response_model=AlignmentRead,
    summary="Submit client scope review status and record version snapshot",
)
async def submit_alignment_review(
    token: str,
    payload: AlignmentSubmitRequest,
    db: AsyncSession = Depends(get_db),
) -> AlignmentRead:
    return await AlignmentService(db).submit_alignment_review(token, payload)
