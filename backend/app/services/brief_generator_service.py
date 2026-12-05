import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alignment import ScopeVersion
from app.models.analysis import Requirement, RequirementClassification
from app.models.brief import ChecklistItem, ProjectBrief
from app.models.question import ClientQuestion
from app.schemas.brief import ChecklistItemRead, ProjectBriefRead
from app.schemas.outputs import ChecklistProgressRead, GenerateBriefResponse
from app.schemas.question import ClientQuestionRead
from app.services.analysis_service import AnalysisService


class BriefGeneratorService:
    """Core MVP output generator: creates structured Brief, Checklist, and Client Questions."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.analysis_service = AnalysisService(db)

    @staticmethod
    def _format_bullets(items: list[str], fallback: str) -> str:
        if not items:
            return fallback
        return "\n".join(f"- {item}" for item in items)

    @staticmethod
    def _build_question_for_requirement(req: Requirement) -> tuple[str, str, str]:
        title_lower = req.title.lower()
        priority = req.priority.upper() if req.priority else "MEDIUM"
        if priority not in {"HIGH", "MEDIUM", "LOW"}:
            priority = "MEDIUM"

        if req.classification == RequirementClassification.MISSING:
            if "deadline" in title_lower or "timeline" in title_lower:
                return (
                    "What is the expected project completion date?",
                    "No target deadline or milestone schedule was specified in the request.",
                    "HIGH",
                )
            if "budget" in title_lower or "cost" in title_lower:
                return (
                    "What is the approved project budget?",
                    "Budget constraints were not provided and affect scope and technical choices.",
                    "HIGH",
                )
            if "hosting" in title_lower:
                return (
                    "Which hosting provider should be used and who will manage it?",
                    "Hosting ownership and infrastructure expectations were omitted.",
                    "MEDIUM",
                )
            if "revision" in title_lower:
                return (
                    "How many revision rounds are expected?",
                    "Revision limits were not specified in the original request.",
                    "MEDIUM",
                )
            if "approval" in title_lower or "sign-off" in title_lower:
                return (
                    "Who will approve the final deliverables and what are the sign-off criteria?",
                    "Final approval stakeholders and acceptance criteria are missing.",
                    "MEDIUM",
                )
            return (
                f"Could you clarify the requirements for: {req.title}?",
                req.explanation or f"Information regarding '{req.title}' was not provided.",
                priority,
            )

        # UNCLEAR requirement
        if "content" in title_lower:
            return (
                "Who will provide the final website content and copy?",
                "The request mentions needing help with content, so copywriting ownership is unclear.",
                "HIGH",
            )
        if "modern" in title_lower or "design" in title_lower:
            return (
                "Are there preferred design references or brand guidelines?",
                "Subjective design wording requires visual examples before UI design begins.",
                "LOW",
            )
        if "quickly" in title_lower or "asap" in title_lower:
            return (
                "What target launch window does 'as quickly as possible' correspond to?",
                "Urgent phrasing does not provide a concrete calendar date.",
                "HIGH",
            )
        return (
            f"Could you provide specific details for '{req.title}'?",
            req.explanation or "The wording in the request is ambiguous and needs clarification.",
            priority,
        )

    async def generate_from_analysis(
        self, analysis_id: uuid.UUID, owner_id: uuid.UUID
    ) -> GenerateBriefResponse:
        analysis = await self.analysis_service.get_owned_analysis(analysis_id, owner_id)
        project = analysis.submission.project

        stmt = (
            select(Requirement)
            .where(Requirement.analysis_id == analysis.id)
            .order_by(Requirement.created_at.asc())
        )
        requirements = list((await self.db.execute(stmt)).scalars().all())

        confirmed = [
            r for r in requirements if r.classification == RequirementClassification.CONFIRMED
        ]
        unclear = [
            r for r in requirements if r.classification == RequirementClassification.UNCLEAR
        ]
        missing = [
            r for r in requirements if r.classification == RequirementClassification.MISSING
        ]

        confirmed_deliverable_titles = [
            r.title for r in confirmed if r.category.lower() in {"deliverables", "core scope", "pages", "features"}
        ] or [r.title for r in confirmed]

        confirmed_features = [
            f"{r.title}: {r.description or r.source_excerpt or 'Confirmed in request'}"
            for r in confirmed
        ]
        technical_confirmed = [
            r.title for r in confirmed if r.category.lower() in {"technical constraints", "responsiveness", "security"}
        ]
        responsibility_confirmed = [
            r.title for r in confirmed if r.category.lower() in {"responsibilities", "brand assets"}
        ]
        unresolved_list = [
            f"{r.title} ({r.classification.value}) — To be confirmed"
            for r in [*unclear, *missing]
        ]

        brief = ProjectBrief(
            project_id=project.id,
            analysis_id=analysis.id,
            project_overview=analysis.analysis_summary
            or f"Structured brief for {project.project_name} based on verified client requirements.",
            objectives=self._format_bullets(
                [r.title for r in confirmed[:4]],
                "Deliver confirmed project scope — additional objectives To be confirmed.",
            ),
            deliverables=self._format_bullets(
                confirmed_deliverable_titles,
                "Confirmed deliverables: To be confirmed.",
            ),
            technical_constraints=(
                self._format_bullets(technical_confirmed, "")
                + ("\n- Additional hosting/technical constraints: To be confirmed." if technical_confirmed else "Hosting, browser support, and technical constraints: To be confirmed.")
            ).strip(),
            responsibilities=(
                (self._format_bullets(responsibility_confirmed, "") + "\n" if responsibility_confirmed else "")
                + "- Remaining content & asset responsibilities: To be confirmed."
            ).strip(),
            timeline="Target launch date and milestone schedule: To be confirmed.",
            scope_boundaries=(
                "Included (Confirmed):\n"
                + self._format_bullets(confirmed_deliverable_titles, "- None confirmed yet")
                + "\n\nExcluded / Unresolved:\n- Unspecified features, revisions, and third-party integrations: To be confirmed."
            ),
            definition_of_done=(
                "- All confirmed deliverables implemented and verified.\n"
                "- Final client approval criteria and sign-off stakeholders: To be confirmed."
            ),
            unresolved_decisions=self._format_bullets(
                unresolved_list, "No unresolved decisions."
            ),
        )
        self.db.add(brief)
        await self.db.flush()

        # Part 2: Generate Checklist Items from confirmed deliverables
        checklist_models: list[ChecklistItem] = []
        for req in confirmed:
            item = ChecklistItem(
                brief_id=brief.id,
                title=req.title,
                description=req.description or f"Source: {req.source_excerpt}" if req.source_excerpt else "Confirmed requirement",
                is_completed=False,
                is_confirmed=True,
            )
            self.db.add(item)
            checklist_models.append(item)

        # Part 3: Generate Client Questions from unclear and missing requirements
        question_models: list[ClientQuestion] = []
        for req in [*unclear, *missing]:
            q_text, reason, prio = self._build_question_for_requirement(req)
            question = ClientQuestion(
                analysis_id=analysis.id,
                question=q_text,
                reason=reason,
                priority=prio,
                related_requirement_id=req.id,
                is_resolved=False,
            )
            self.db.add(question)
            question_models.append(question)

        # Create baseline ScopeVersion snapshot
        ver_count_stmt = (
            select(func.count())
            .select_from(ScopeVersion)
            .where(ScopeVersion.project_id == project.id)
        )
        next_ver = (await self.db.execute(ver_count_stmt)).scalar_one() + 1

        snapshot = ScopeVersion(
            project_id=project.id,
            brief_id=brief.id,
            version_number=next_ver,
            version_snapshot={
                "project_overview": brief.project_overview,
                "confirmed_deliverables": confirmed_deliverable_titles,
                "confirmed_features": confirmed_features,
                "unresolved_decisions": unresolved_list,
            },
        )
        self.db.add(snapshot)

        await self.db.commit()
        await self.db.refresh(brief)
        for item in checklist_models:
            await self.db.refresh(item)
        for q in question_models:
            await self.db.refresh(q)

        total_items = len(checklist_models)
        completed_items = sum(1 for c in checklist_models if c.is_completed)
        confirmed_items = sum(1 for c in checklist_models if c.is_confirmed)
        pct = round((completed_items / total_items) * 100, 1) if total_items else 0.0

        return GenerateBriefResponse(
            brief=ProjectBriefRead.model_validate(brief),
            checklist_items=[ChecklistItemRead.model_validate(c) for c in checklist_models],
            checklist_progress=ChecklistProgressRead(
                total_items=total_items,
                completed_items=completed_items,
                confirmed_items=confirmed_items,
                completion_percentage=pct,
            ),
            client_questions=[ClientQuestionRead.model_validate(q) for q in question_models],
        )
