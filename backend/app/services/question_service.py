import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.question import ClientQuestion
from app.repositories.question_repo import QuestionRepository
from app.schemas.question import ClientQuestionUpdate
from app.services.analysis_service import AnalysisService


class QuestionService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = QuestionRepository(db)
        self.analysis_service = AnalysisService(db)

    async def list_questions(
        self,
        analysis_id: uuid.UUID,
        owner_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[ClientQuestion], int]:
        await self.analysis_service.get_owned_analysis(analysis_id, owner_id)
        return await self.repo.list_by_analysis_id(analysis_id, skip=skip, limit=limit)

    async def get_owned_question(
        self, question_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ClientQuestion:
        question = await self.repo.get_by_id_with_project(question_id)
        if question is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client question not found.",
            )
        if question.analysis.submission.project.owner_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this client question.",
            )
        return question

    async def update_question(
        self,
        question_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: ClientQuestionUpdate,
    ) -> ClientQuestion:
        question = await self.get_owned_question(question_id, owner_id)
        updates = payload.model_dump(exclude_unset=True)
        return await self.repo.update(question, updates)

    async def resolve_question(
        self, question_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ClientQuestion:
        question = await self.get_owned_question(question_id, owner_id)
        return await self.repo.update(question, {"is_resolved": True})
