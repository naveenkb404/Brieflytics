import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.brief import ChecklistItem
from app.repositories.checklist_repo import ChecklistRepository
from app.schemas.brief import ChecklistItemCreate, ChecklistItemUpdate
from app.services.brief_service import BriefService


class ChecklistService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = ChecklistRepository(db)
        self.brief_service = BriefService(db)

    async def list_items(
        self,
        brief_id: uuid.UUID,
        owner_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[ChecklistItem], int]:
        await self.brief_service.get_owned_brief(brief_id, owner_id)
        return await self.repo.list_by_brief_id(brief_id, skip=skip, limit=limit)

    async def create_item(
        self,
        brief_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: ChecklistItemCreate,
    ) -> ChecklistItem:
        await self.brief_service.get_owned_brief(brief_id, owner_id)
        return await self.repo.create(
            brief_id=brief_id,
            title=payload.title.strip(),
            description=payload.description,
            is_completed=payload.is_completed,
            is_confirmed=payload.is_confirmed,
        )

    async def get_owned_item(
        self, item_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ChecklistItem:
        item = await self.repo.get_by_id_with_project(item_id)
        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Checklist item not found.",
            )
        if item.brief.project.owner_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this checklist item.",
            )
        return item

    async def update_item(
        self,
        item_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: ChecklistItemUpdate,
    ) -> ChecklistItem:
        item = await self.get_owned_item(item_id, owner_id)
        updates = payload.model_dump(exclude_unset=True)
        if "title" in updates and updates["title"] is not None:
            updates["title"] = updates["title"].strip()
        return await self.repo.update(item, updates)

    async def delete_item(self, item_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        item = await self.get_owned_item(item_id, owner_id)
        await self.repo.delete(item)
