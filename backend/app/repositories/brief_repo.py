import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.brief import ProjectBrief


class BriefRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id_with_project(self, brief_id: uuid.UUID) -> ProjectBrief | None:
        stmt = (
            select(ProjectBrief)
            .options(selectinload(ProjectBrief.project))
            .where(ProjectBrief.id == brief_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_latest_by_project_id(
        self, project_id: uuid.UUID
    ) -> ProjectBrief | None:
        stmt = (
            select(ProjectBrief)
            .where(ProjectBrief.project_id == project_id)
            .order_by(ProjectBrief.created_at.desc())
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def update(self, brief: ProjectBrief, updates: dict) -> ProjectBrief:
        for key, value in updates.items():
            setattr(brief, key, value)
        await self.db.commit()
        await self.db.refresh(brief)
        return brief
