import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.submission import ContentSubmission


class SubmissionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        project_id: uuid.UUID,
        original_request: str,
        character_count: int,
        analysis_status: str = "PENDING",
    ) -> ContentSubmission:
        submission = ContentSubmission(
            project_id=project_id,
            original_request=original_request,
            character_count=character_count,
            analysis_status=analysis_status,
        )
        self.db.add(submission)
        await self.db.commit()
        await self.db.refresh(submission)
        return submission

    async def find_duplicate(
        self, project_id: uuid.UUID, original_request: str
    ) -> ContentSubmission | None:
        stmt = (
            select(ContentSubmission)
            .where(
                ContentSubmission.project_id == project_id,
                ContentSubmission.original_request == original_request,
            )
            .order_by(ContentSubmission.created_at.desc())
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_by_id_with_project(
        self, submission_id: uuid.UUID
    ) -> ContentSubmission | None:
        stmt = (
            select(ContentSubmission)
            .options(selectinload(ContentSubmission.project))
            .where(ContentSubmission.id == submission_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_by_owner(
        self,
        owner_id: uuid.UUID,
        project_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ContentSubmission], int]:
        base = (
            select(ContentSubmission)
            .join(Project, ContentSubmission.project_id == Project.id)
            .where(Project.owner_id == owner_id)
        )
        if project_id is not None:
            base = base.where(ContentSubmission.project_id == project_id)

        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = (
            base.order_by(ContentSubmission.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def update_status(
        self, submission: ContentSubmission, analysis_status: str
    ) -> ContentSubmission:
        submission.analysis_status = analysis_status
        await self.db.commit()
        await self.db.refresh(submission)
        return submission

    async def delete(self, submission: ContentSubmission) -> None:
        await self.db.delete(submission)
        await self.db.commit()
