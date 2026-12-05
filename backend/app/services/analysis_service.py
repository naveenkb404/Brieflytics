import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.repositories.analysis_repo import AnalysisRepository
from app.repositories.submission_repo import SubmissionRepository
from app.schemas.analysis import (
    AnalysisResultRead,
    AnalysisRunResponse,
    RequirementRead,
    RequirementUpdate,
)
from app.services.ai_service import AIService, AIServiceError
from app.services.submission_service import SubmissionService


class AnalysisService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = AnalysisRepository(db)
        self.submission_repo = SubmissionRepository(db)
        self.submission_service = SubmissionService(db)

    async def analyze_submission(
        self,
        submission_id: uuid.UUID,
        owner_id: uuid.UUID,
        ai_service: AIService,
    ) -> AnalysisRunResponse:
        # 1. Retrieve submission & 2. Verify user ownership
        submission = await self.submission_service.get_owned_submission(
            submission_id, owner_id
        )

        # 3. Set analysis status to PROCESSING
        await self.submission_repo.update_status(submission, "PROCESSING")

        # 4. Run extraction, 5. Validate evidence, 6. Classify requirements
        try:
            structured_payload = await ai_service.extract_requirements(
                submission.original_request
            )
        except AIServiceError as exc:
            await self.submission_repo.update_status(submission, "FAILED")
            raise HTTPException(
                status_code=exc.status_code,
                detail=exc.message,
            ) from exc

        # 7. Persist analysis results & 8. Set analysis status to COMPLETED
        analysis, requirements = await self.repo.create_or_replace_analysis(
            submission.id, structured_payload
        )
        await self.submission_repo.update_status(submission, "COMPLETED")

        # 9. Return analysis results
        return AnalysisRunResponse(
            analysis=AnalysisResultRead.model_validate(analysis),
            requirements=[RequirementRead.model_validate(r) for r in requirements],
            structured_output=structured_payload,
        )

    async def get_owned_analysis(
        self, analysis_id: uuid.UUID, owner_id: uuid.UUID
    ) -> AnalysisResult:
        analysis = await self.repo.get_by_id_with_project(analysis_id)
        if analysis is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis result not found.",
            )
        if analysis.submission.project.owner_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this analysis.",
            )
        return analysis

    async def get_analysis_by_submission(
        self, submission_id: uuid.UUID, owner_id: uuid.UUID
    ) -> AnalysisResult:
        await self.submission_service.get_owned_submission(submission_id, owner_id)
        analysis = await self.repo.get_by_submission_id(submission_id)
        if analysis is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis result for this submission was not found.",
            )
        return analysis

    async def list_requirements(
        self,
        analysis_id: uuid.UUID,
        owner_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[Requirement], int]:
        await self.get_owned_analysis(analysis_id, owner_id)
        return await self.repo.list_requirements(analysis_id, skip=skip, limit=limit)

    async def update_requirement(
        self,
        requirement_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: RequirementUpdate,
    ) -> Requirement:
        req = await self.repo.get_requirement_with_project(requirement_id)
        if req is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Requirement not found.",
            )
        if req.analysis.submission.project.owner_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to modify this requirement.",
            )
        updates = payload.model_dump(exclude_unset=True)
        if updates.get("classification") == RequirementClassification.MISSING:
            updates["source_excerpt"] = None
        return await self.repo.update_requirement(req, updates)
