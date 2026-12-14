import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.submission import ContentSubmission
from app.schemas.analysis import StructuredAnalysisPayload


class AnalysisRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_or_replace_analysis(
        self, submission_id: uuid.UUID, payload: StructuredAnalysisPayload
    ) -> tuple[AnalysisResult, list[Requirement]]:
        existing = await self.get_by_submission_id(submission_id)
        if existing is not None:
            await self.db.delete(existing)
            await self.db.flush()

        analysis = AnalysisResult(
            submission_id=submission_id,
            total_requirements=len(payload.requirements),
            confirmed_count=payload.summary_counts.confirmed,
            unclear_count=payload.summary_counts.unclear,
            missing_count=payload.summary_counts.missing,
            analysis_summary=payload.project_summary,
        )
        self.db.add(analysis)
        await self.db.flush()

        req_models: list[Requirement] = []
        for item in payload.requirements:
            req = Requirement(
                analysis_id=analysis.id,
                title=item.title,
                description=item.description,
                category=item.category,
                classification=item.classification,
                source_excerpt=item.source_excerpt,
                explanation=item.explanation,
                priority=item.priority.lower(),
                is_resolved=False,
            )
            self.db.add(req)
            req_models.append(req)

        await self.db.commit()
        await self.db.refresh(analysis)
        for req in req_models:
            await self.db.refresh(req)
        return analysis, req_models

    async def get_requirement_with_project(
        self, requirement_id: uuid.UUID
    ) -> Requirement | None:
        stmt = (
            select(Requirement)
            .options(
                selectinload(Requirement.analysis)
                .selectinload(AnalysisResult.submission)
                .selectinload(ContentSubmission.project)
            )
            .where(Requirement.id == requirement_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def update_requirement(
        self, requirement: Requirement, updates: dict
    ) -> Requirement:
        for key, value in updates.items():
            setattr(requirement, key, value)
        if "classification" in updates and requirement.analysis is not None:
            await self.db.flush()
            reqs = list(
                (
                    await self.db.execute(
                        select(Requirement).where(
                            Requirement.analysis_id == requirement.analysis_id
                        )
                    )
                )
                .scalars()
                .all()
            )
            requirement.analysis.total_requirements = len(reqs)
            requirement.analysis.confirmed_count = sum(
                1 for r in reqs if r.classification == RequirementClassification.CONFIRMED
            )
            requirement.analysis.unclear_count = sum(
                1 for r in reqs if r.classification == RequirementClassification.UNCLEAR
            )
            requirement.analysis.missing_count = sum(
                1 for r in reqs if r.classification == RequirementClassification.MISSING
            )
        await self.db.commit()
        await self.db.refresh(requirement)
        return requirement

    async def get_by_id_with_project(
        self, analysis_id: uuid.UUID
    ) -> AnalysisResult | None:
        stmt = (
            select(AnalysisResult)
            .options(
                selectinload(AnalysisResult.submission).selectinload(
                    ContentSubmission.project
                )
            )
            .where(AnalysisResult.id == analysis_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_by_submission_id(
        self, submission_id: uuid.UUID
    ) -> AnalysisResult | None:
        stmt = (
            select(AnalysisResult)
            .options(
                selectinload(AnalysisResult.submission).selectinload(
                    ContentSubmission.project
                )
            )
            .where(AnalysisResult.submission_id == submission_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_requirements(
        self, analysis_id: uuid.UUID, skip: int = 0, limit: int = 50
    ) -> tuple[list[Requirement], int]:
        count_stmt = (
            select(func.count())
            .select_from(Requirement)
            .where(Requirement.analysis_id == analysis_id)
        )
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = (
            select(Requirement)
            .where(Requirement.analysis_id == analysis_id)
            .order_by(Requirement.created_at.asc())
            .offset(skip)
            .limit(limit)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total
