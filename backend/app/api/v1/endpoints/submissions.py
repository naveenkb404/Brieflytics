import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.submission import SubmissionCreate, SubmissionRead
from app.services.submission_service import SubmissionService

router = APIRouter(prefix="/submissions", tags=["Submissions"])


@router.post("", response_model=SubmissionRead, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=SubmissionRead, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_submission(
    payload: SubmissionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubmissionRead:
    submission = await SubmissionService(db).create_submission(current_user.id, payload)
    return SubmissionRead.model_validate(submission)


@router.get("", response_model=PaginatedResponse[SubmissionRead])
@router.get("/", response_model=PaginatedResponse[SubmissionRead], include_in_schema=False)
async def list_submissions(
    project_id: uuid.UUID | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[SubmissionRead]:
    items, total = await SubmissionService(db).list_submissions(
        current_user.id, project_id=project_id, skip=skip, limit=limit
    )
    return PaginatedResponse[SubmissionRead](
        items=[SubmissionRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{submission_id}", response_model=SubmissionRead)
async def get_submission(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubmissionRead:
    submission = await SubmissionService(db).get_owned_submission(
        submission_id, current_user.id
    )
    return SubmissionRead.model_validate(submission)


@router.delete("/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_submission(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await SubmissionService(db).delete_submission(submission_id, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
