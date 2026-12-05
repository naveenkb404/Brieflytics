import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.brief import ChecklistItem, ProjectBrief


class ChecklistRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_by_brief_id(
        self, brief_id: uuid.UUID, skip: int = 0, limit: int = 50
    ) -> tuple[list[ChecklistItem], int]:
        count_stmt = (
            select(func.count())
            .select_from(ChecklistItem)
            .where(ChecklistItem.brief_id == brief_id)
        )
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = (
            select(ChecklistItem)
            .where(ChecklistItem.brief_id == brief_id)
            .order_by(ChecklistItem.created_at.asc())
            .offset(skip)
            .limit(limit)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def create(
        self,
        brief_id: uuid.UUID,
        title: str,
        description: str | None,
        is_completed: bool,
        is_confirmed: bool,
    ) -> ChecklistItem:
        item = ChecklistItem(
            brief_id=brief_id,
            title=title,
            description=description,
            is_completed=is_completed,
            is_confirmed=is_confirmed,
        )
        self.db.add(item)
        await self.db.commit()
        await self.db.refresh(item)
        return item

    async def get_by_id_with_project(
        self, item_id: uuid.UUID
    ) -> ChecklistItem | None:
        stmt = (
            select(ChecklistItem)
            .options(
                selectinload(ChecklistItem.brief).selectinload(ProjectBrief.project)
            )
            .where(ChecklistItem.id == item_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def update(self, item: ChecklistItem, updates: dict) -> ChecklistItem:
        for key, value in updates.items():
            setattr(item, key, value)
        await self.db.commit()
        await self.db.refresh(item)
        return item

    async def delete(self, item: ChecklistItem) -> None:
        await self.db.delete(item)
        await self.db.commit()
