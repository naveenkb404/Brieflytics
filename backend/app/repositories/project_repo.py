import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project


class ProjectRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        owner_id: uuid.UUID,
        project_name: str,
        description: str | None,
        status: str,
    ) -> Project:
        project = Project(
            owner_id=owner_id,
            project_name=project_name,
            description=description,
            status=status,
        )
        self.db.add(project)
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        stmt = select(Project).where(Project.id == project_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_by_owner(
        self, owner_id: uuid.UUID, skip: int = 0, limit: int = 20
    ) -> tuple[list[Project], int]:
        count_stmt = select(func.count()).select_from(Project).where(Project.owner_id == owner_id)
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = (
            select(Project)
            .where(Project.owner_id == owner_id)
            .order_by(Project.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def update(self, project: Project, updates: dict) -> Project:
        for key, value in updates.items():
            setattr(project, key, value)
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def delete(self, project: Project) -> None:
        await self.db.delete(project)
        await self.db.commit()
