import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.analysis import AnalysisResult
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission


class QuestionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_by_analysis_id(
        self, analysis_id: uuid.UUID, skip: int = 0, limit: int = 50
    ) -> tuple[list[ClientQuestion], int]:
        count_stmt = (
            select(func.count())
            .select_from(ClientQuestion)
            .where(ClientQuestion.analysis_id == analysis_id)
        )
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = (
            select(ClientQuestion)
            .where(ClientQuestion.analysis_id == analysis_id)
            .order_by(ClientQuestion.created_at.asc())
            .offset(skip)
            .limit(limit)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def get_by_id_with_project(
        self, question_id: uuid.UUID
    ) -> ClientQuestion | None:
        stmt = (
            select(ClientQuestion)
            .options(
                selectinload(ClientQuestion.analysis)
                .selectinload(AnalysisResult.submission)
                .selectinload(ContentSubmission.project)
            )
            .where(ClientQuestion.id == question_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def update(self, question: ClientQuestion, updates: dict) -> ClientQuestion:
        for key, value in updates.items():
            setattr(question, key, value)
        await self.db.commit()
        await self.db.refresh(question)
        return question
