import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.question import ClientQuestionRead, ClientQuestionUpdate
from app.services.question_service import QuestionService

router = APIRouter(tags=["Client Questions"])


@router.get(
    "/analysis/{analysis_id}/questions",
    response_model=PaginatedResponse[ClientQuestionRead],
)
async def list_client_questions(
    analysis_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ClientQuestionRead]:
    items, total = await QuestionService(db).list_questions(
        analysis_id, current_user.id, skip=skip, limit=limit
    )
    return PaginatedResponse[ClientQuestionRead](
        items=[ClientQuestionRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.patch("/questions/{question_id}", response_model=ClientQuestionRead)
async def update_client_question(
    question_id: uuid.UUID,
    payload: ClientQuestionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClientQuestionRead:
    question = await QuestionService(db).update_question(
        question_id, current_user.id, payload
    )
    return ClientQuestionRead.model_validate(question)


@router.post("/questions/{question_id}/resolve", response_model=ClientQuestionRead)
async def resolve_client_question(
    question_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClientQuestionRead:
    question = await QuestionService(db).resolve_question(
        question_id, current_user.id
    )
    return ClientQuestionRead.model_validate(question)
