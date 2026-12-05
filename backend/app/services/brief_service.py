import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.brief import ProjectBrief
from app.repositories.brief_repo import BriefRepository
from app.schemas.brief import ProjectBriefUpdate
from app.services.project_service import ProjectService


class BriefService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = BriefRepository(db)
        self.project_service = ProjectService(db)

    async def get_owned_brief(
        self, brief_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ProjectBrief:
        brief = await self.repo.get_by_id_with_project(brief_id)
        if brief is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project brief not found.",
            )
        if brief.project.owner_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this project brief.",
            )
        return brief

    async def update_brief(
        self, brief_id: uuid.UUID, owner_id: uuid.UUID, payload: ProjectBriefUpdate
    ) -> ProjectBrief:
        brief = await self.get_owned_brief(brief_id, owner_id)
        updates = payload.model_dump(exclude_unset=True)
        return await self.repo.update(brief, updates)

    async def get_project_brief(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ProjectBrief:
        await self.project_service.get_owned_project(project_id, owner_id)
        brief = await self.repo.get_latest_by_project_id(project_id)
        if brief is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No project brief found for this project.",
            )
        return brief
