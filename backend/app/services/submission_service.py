import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.submission import ContentSubmission
from app.repositories.submission_repo import SubmissionRepository
from app.schemas.submission import SubmissionCreate
from app.services.project_service import ProjectService


class SubmissionService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = SubmissionRepository(db)
        self.project_service = ProjectService(db)

    async def create_submission(
        self, owner_id: uuid.UUID, payload: SubmissionCreate
    ) -> ContentSubmission:
        # Verify user owns the target project
        await self.project_service.get_owned_project(payload.project_id, owner_id)

        # Duplicate submission protection for identical project requests
        existing = await self.repo.find_duplicate(
            payload.project_id, payload.original_request
        )
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An identical project request has already been submitted for this project.",
            )

        # Save original request verbatim without modifying its meaning
        return await self.repo.create(
            project_id=payload.project_id,
            original_request=payload.original_request,
            character_count=len(payload.original_request),
            analysis_status="PENDING",
        )

    async def list_submissions(
        self,
        owner_id: uuid.UUID,
        project_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[ContentSubmission], int]:
        if project_id is not None:
            await self.project_service.get_owned_project(project_id, owner_id)
        return await self.repo.list_by_owner(
            owner_id=owner_id, project_id=project_id, skip=skip, limit=limit
        )

    async def get_owned_submission(
        self, submission_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ContentSubmission:
        submission = await self.repo.get_by_id_with_project(submission_id)
        if submission is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Submission not found.",
            )
        if submission.project.owner_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this submission.",
            )
        return submission

    async def delete_submission(
        self, submission_id: uuid.UUID, owner_id: uuid.UUID
    ) -> None:
        submission = await self.get_owned_submission(submission_id, owner_id)
        await self.repo.delete(submission)
