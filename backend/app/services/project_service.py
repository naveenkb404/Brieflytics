import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.repositories.project_repo import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectUpdate


class ProjectService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = ProjectRepository(db)

    async def create_project(
        self, owner_id: uuid.UUID, payload: ProjectCreate
    ) -> Project:
        return await self.repo.create(
            owner_id=owner_id,
            project_name=payload.project_name.strip(),
            description=payload.description,
            status=payload.status,
        )

    async def list_projects(
        self, owner_id: uuid.UUID, skip: int = 0, limit: int = 20
    ) -> tuple[list[Project], int]:
        return await self.repo.list_by_owner(owner_id=owner_id, skip=skip, limit=limit)

    async def get_owned_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Project:
        project = await self.repo.get_by_id(project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )
        if project.owner_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this project.",
            )
        return project

    async def update_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID, payload: ProjectUpdate
    ) -> Project:
        project = await self.get_owned_project(project_id, owner_id)
        updates = payload.model_dump(exclude_unset=True)
        if "project_name" in updates and updates["project_name"] is not None:
            updates["project_name"] = updates["project_name"].strip()
        return await self.repo.update(project, updates)

    async def delete_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> None:
        project = await self.get_owned_project(project_id, owner_id)
        await self.repo.delete(project)
