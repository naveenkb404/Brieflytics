import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.alignment import ClientAlignment, ClientResponse, ScopeVersion
from app.models.analysis import Requirement, RequirementClassification
from app.models.brief import ProjectBrief
from app.models.question import ClientQuestion
from app.schemas.outputs import (
    AlignmentCreateRequest,
    AlignmentCreateResponse,
    AlignmentQuestionItem,
    AlignmentRead,
    AlignmentRequirementItem,
    AlignmentSubmitRequest,
    ClientResponseRead,
    ClientResponsesSubmitRequest,
    ProjectAlignmentsListResponse,
    PublicAlignmentView,
    ScopeVersionRead,
)
from app.services.brief_service import BriefService
from app.services.project_service import ProjectService
from app.services.scope_version_service import ScopeVersionService


class AlignmentService:
    """Service for secure token-based Client Alignment Portal and versioned reviews."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.project_service = ProjectService(db)
        self.brief_service = BriefService(db)
        self.scope_version_service = ScopeVersionService(db)

    @staticmethod
    def _hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    async def create_alignment(
        self,
        project_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: AlignmentCreateRequest,
    ) -> AlignmentCreateResponse:
        await self.project_service.get_owned_project(project_id, owner_id)

        if payload.brief_id is not None:
            brief = await self.brief_service.get_owned_brief(payload.brief_id, owner_id)
            if brief.project_id != project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Brief does not belong to the specified project.",
                )
        else:
            brief = await self.brief_service.get_project_brief(project_id, owner_id)

        if payload.revoke_existing:
            existing_stmt = select(ClientAlignment).where(
                ClientAlignment.project_id == project_id,
                ClientAlignment.status != "revoked",
            )
            existing_rows = (await self.db.execute(existing_stmt)).scalars().all()
            for row in existing_rows:
                row.status = "revoked"

        raw_token = secrets.token_urlsafe(32)
        token_hash = self._hash_token(raw_token)
        expires_at = datetime.now(timezone.utc) + timedelta(days=payload.expires_in_days)

        alignment = ClientAlignment(
            project_id=project_id,
            brief_id=brief.id,
            share_token_hash=token_hash,
            status="awaiting_clarification",
            version_number=1,
            expires_at=expires_at,
        )
        self.db.add(alignment)
        await self.db.commit()
        await self.db.refresh(alignment)

        return AlignmentCreateResponse(
            alignment=AlignmentRead.model_validate(alignment),
            share_token=raw_token,
        )

    async def list_project_alignments(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ProjectAlignmentsListResponse:
        await self.project_service.get_owned_project(project_id, owner_id)

        align_stmt = (
            select(ClientAlignment)
            .where(ClientAlignment.project_id == project_id)
            .order_by(ClientAlignment.created_at.desc())
        )
        alignments = list((await self.db.execute(align_stmt)).scalars().all())

        ver_stmt = (
            select(ScopeVersion)
            .where(ScopeVersion.project_id == project_id)
            .order_by(ScopeVersion.version_number.desc())
        )
        versions = list((await self.db.execute(ver_stmt)).scalars().all())

        return ProjectAlignmentsListResponse(
            alignments=[AlignmentRead.model_validate(a) for a in alignments],
            versions=[ScopeVersionRead.model_validate(v) for v in versions],
        )

    async def _resolve_active_alignment(self, raw_token: str) -> ClientAlignment:
        token_hash = self._hash_token(raw_token)
        stmt = (
            select(ClientAlignment)
            .options(
                selectinload(ClientAlignment.project),
                selectinload(ClientAlignment.brief),
            )
            .where(ClientAlignment.share_token_hash == token_hash)
        )
        alignment = (await self.db.execute(stmt)).scalar_one_or_none()
        if alignment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alignment link is invalid or not found.",
            )
        if alignment.status == "revoked":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This alignment link has been revoked.",
            )
        if alignment.expires_at is not None:
            exp = alignment.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp < datetime.now(timezone.utc):
                raise HTTPException(
                    status_code=status.HTTP_410_GONE,
                    detail="This alignment link has expired.",
                )
        return alignment

    async def get_public_alignment(self, raw_token: str) -> PublicAlignmentView:
        alignment = await self._resolve_active_alignment(raw_token)
        brief: ProjectBrief = alignment.brief

        reqs: list[Requirement] = []
        questions: list[ClientQuestion] = []
        if brief.analysis_id is not None:
            req_stmt = (
                select(Requirement)
                .where(Requirement.analysis_id == brief.analysis_id)
                .order_by(Requirement.created_at.asc())
            )
            reqs = list((await self.db.execute(req_stmt)).scalars().all())

            q_stmt = (
                select(ClientQuestion)
                .where(ClientQuestion.analysis_id == brief.analysis_id)
                .order_by(ClientQuestion.created_at.asc())
            )
            questions = list((await self.db.execute(q_stmt)).scalars().all())

        def _to_item(r: Requirement) -> AlignmentRequirementItem:
            return AlignmentRequirementItem(
                id=r.id,
                title=r.title,
                category=r.category,
                classification=r.classification.value,
                source_excerpt=r.source_excerpt,
                explanation=r.explanation,
            )

        return PublicAlignmentView(
            project_name=alignment.project.project_name,
            brief_overview=brief.project_overview,
            status=alignment.status,
            version_number=alignment.version_number,
            expires_at=alignment.expires_at,
            confirmed_requirements=[
                _to_item(r) for r in reqs if r.classification == RequirementClassification.CONFIRMED
            ],
            unclear_requirements=[
                _to_item(r) for r in reqs if r.classification == RequirementClassification.UNCLEAR
            ],
            missing_requirements=[
                _to_item(r) for r in reqs if r.classification == RequirementClassification.MISSING
            ],
            questions=[
                AlignmentQuestionItem(
                    id=q.id,
                    question=q.question,
                    reason=q.reason,
                    priority=q.priority,
                    is_resolved=q.is_resolved,
                )
                for q in questions
            ],
        )

    async def submit_client_responses(
        self, raw_token: str, payload: ClientResponsesSubmitRequest
    ) -> list[ClientResponseRead]:
        alignment = await self._resolve_active_alignment(raw_token)

        saved: list[ClientResponse] = []
        for item in payload.responses:
            resp = ClientResponse(
                alignment_id=alignment.id,
                requirement_id=item.requirement_id,
                question_id=item.question_id,
                response_text=item.response_text.strip(),
            )
            self.db.add(resp)
            saved.append(resp)

        await self.db.commit()
        for r in saved:
            await self.db.refresh(r)
        return [ClientResponseRead.model_validate(r) for r in saved]

    async def submit_alignment_review(
        self, raw_token: str, payload: AlignmentSubmitRequest
    ) -> AlignmentRead:
        async def _op(_attempt: int) -> AlignmentRead:
            alignment = await self._resolve_active_alignment(raw_token)
            snapshot = await self.scope_version_service.create_next_version(
                project_id=alignment.project_id,
                brief_id=alignment.brief_id,
                created_by_id=None,
                version_snapshot={
                    "source": "legacy_alignment_review",
                    "alignment_id": str(alignment.id),
                    "alignment_status": payload.status,
                    "notes": payload.notes or "",
                    "brief_overview": alignment.brief.project_overview,
                    "deliverables": alignment.brief.deliverables,
                },
            )
            alignment.status = payload.status
            alignment.version_number = snapshot.version_number
            await self.db.commit()
            await self.db.refresh(alignment)
            return AlignmentRead.model_validate(alignment)

        return await self.scope_version_service.run_with_version_retry(_op)
