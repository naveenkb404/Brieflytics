import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.brief import (
    ChecklistItemCreate,
    ChecklistItemRead,
    ChecklistItemUpdate,
)
from app.schemas.common import PaginatedResponse
from app.services.checklist_service import ChecklistService

router = APIRouter(tags=["Checklist"])


@router.get(
    "/briefs/{brief_id}/checklist",
    response_model=PaginatedResponse[ChecklistItemRead],
)
async def list_checklist_items(
    brief_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ChecklistItemRead]:
    items, total = await ChecklistService(db).list_items(
        brief_id, current_user.id, skip=skip, limit=limit
    )
    return PaginatedResponse[ChecklistItemRead](
        items=[ChecklistItemRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post(
    "/briefs/{brief_id}/checklist",
    response_model=ChecklistItemRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_checklist_item(
    brief_id: uuid.UUID,
    payload: ChecklistItemCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChecklistItemRead:
    item = await ChecklistService(db).create_item(brief_id, current_user.id, payload)
    return ChecklistItemRead.model_validate(item)


@router.patch("/checklist/{item_id}", response_model=ChecklistItemRead)
async def update_checklist_item(
    item_id: uuid.UUID,
    payload: ChecklistItemUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChecklistItemRead:
    item = await ChecklistService(db).update_item(item_id, current_user.id, payload)
    return ChecklistItemRead.model_validate(item)


@router.delete("/checklist/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_checklist_item(
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await ChecklistService(db).delete_item(item_id, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
