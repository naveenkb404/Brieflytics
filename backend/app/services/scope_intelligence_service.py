import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alignment import ScopeVersion
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ProjectBrief
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission
from app.schemas.outputs import (
    RiskCategoryItem,
    RiskIssueItem,
    ScopeChangeAnalyzeResponse,
    ScopeChangeFinding,
    ScopeIntelligenceResponse,
    SowDraftResponse,
)
from app.services.project_service import ProjectService

HIGH_IMPACT_KEYWORDS = {
    "payment",
    "stripe",
    "checkout",
    "booking",
    "calendar",
    "ecommerce",
    "blog",
    "cms",
    "mobile app",
    "ios",
    "android",
    "crm",
    "api integration",
    "authentication",
    "login",
    "portal",
}


class ScopeIntelligenceService:
    """Advanced services: Scope Risk Heatmap, Scope Creep Guardian, and SoW Draft Generator."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.project_service = ProjectService(db)

    async def _get_latest_project_context(
        self, project_id: uuid.UUID
    ) -> tuple[ProjectBrief | None, list[Requirement], list[ClientQuestion], ScopeVersion | None]:
        brief_stmt = (
            select(ProjectBrief)
            .where(ProjectBrief.project_id == project_id)
            .order_by(ProjectBrief.created_at.desc())
            .limit(1)
        )
        brief = (await self.db.execute(brief_stmt)).scalar_one_or_none()

        ver_stmt = (
            select(ScopeVersion)
            .where(ScopeVersion.project_id == project_id)
            .order_by(ScopeVersion.version_number.desc())
            .limit(1)
        )
        scope_version = (await self.db.execute(ver_stmt)).scalar_one_or_none()

        analysis_id = brief.analysis_id if brief else None
        if analysis_id is None:
            sub_stmt = (
                select(AnalysisResult.id)
                .join(ContentSubmission, AnalysisResult.submission_id == ContentSubmission.id)
                .where(ContentSubmission.project_id == project_id)
                .order_by(AnalysisResult.created_at.desc())
                .limit(1)
            )
            analysis_id = (await self.db.execute(sub_stmt)).scalar_one_or_none()

        reqs: list[Requirement] = []
        questions: list[ClientQuestion] = []
        if analysis_id is not None:
            reqs = list(
                (
                    await self.db.execute(
                        select(Requirement).where(Requirement.analysis_id == analysis_id)
                    )
                )
                .scalars()
                .all()
            )
            questions = list(
                (
                    await self.db.execute(
                        select(ClientQuestion).where(ClientQuestion.analysis_id == analysis_id)
                    )
                )
                .scalars()
                .all()
            )

        return brief, reqs, questions, scope_version

    async def get_scope_intelligence(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ScopeIntelligenceResponse:
        await self.project_service.get_owned_project(project_id, owner_id)
        brief, reqs, questions, _ = await self._get_latest_project_context(project_id)

        missing = [
            r
            for r in reqs
            if r.classification == RequirementClassification.MISSING and not r.is_resolved
        ]
        unclear = [
            r
            for r in reqs
            if r.classification == RequirementClassification.UNCLEAR and not r.is_resolved
        ]
        high_unresolved_q = [
            q for q in questions if not q.is_resolved and q.priority.upper() == "HIGH"
        ]

        deadline_unspecified = (
            brief is None
            or not brief.timeline
            or "to be confirmed" in brief.timeline.lower()
        )
        responsibilities_unspecified = (
            brief is None
            or not brief.responsibilities
            or "to be confirmed" in brief.responsibilities.lower()
        )
        acceptance_unspecified = (
            brief is None
            or not brief.definition_of_done
            or "to be confirmed" in brief.definition_of_done.lower()
        )

        pts_missing = min(len(missing) * 8, 40)
        pts_unclear = min(len(unclear) * 6, 24)
        pts_questions = min(len(high_unresolved_q) * 5, 15)
        pts_deadline = 8 if deadline_unspecified else 0
        pts_resp = 7 if responsibilities_unspecified else 0
        pts_accept = 6 if acceptance_unspecified else 0

        overall = min(
            pts_missing + pts_unclear + pts_questions + pts_deadline + pts_resp + pts_accept,
            100,
        )
        level = "HIGH" if overall >= 65 else "MODERATE" if overall >= 35 else "LOW"

        categories = [
            RiskCategoryItem(
                category="Missing Requirements",
                score=min(len(missing) * 20, 100),
                level="HIGH" if len(missing) >= 3 else "MODERATE" if missing else "LOW",
                explanation=f"{len(missing)} critical requirement(s) were absent from the request.",
            ),
            RiskCategoryItem(
                category="Ambiguous Language",
                score=min(len(unclear) * 25, 100),
                level="HIGH" if len(unclear) >= 3 else "MODERATE" if unclear else "LOW",
                explanation=f"{len(unclear)} phrase(s) require concrete client clarification.",
            ),
            RiskCategoryItem(
                category="Timeline & Deadlines",
                score=85 if deadline_unspecified else 15,
                level="HIGH" if deadline_unspecified else "LOW",
                explanation=(
                    "Target launch date is marked To be confirmed."
                    if deadline_unspecified
                    else "Timeline parameters are documented."
                ),
            ),
            RiskCategoryItem(
                category="Responsibilities & Acceptance",
                score=75 if (responsibilities_unspecified or acceptance_unspecified) else 15,
                level="MODERATE" if (responsibilities_unspecified or acceptance_unspecified) else "LOW",
                explanation=(
                    "Content ownership or final sign-off criteria remain To be confirmed."
                    if (responsibilities_unspecified or acceptance_unspecified)
                    else "Responsibilities and acceptance criteria are defined."
                ),
            ),
        ]

        issues: list[RiskIssueItem] = []
        for r in missing:
            issues.append(
                RiskIssueItem(
                    title=f"Missing: {r.title}",
                    priority="HIGH" if r.priority.upper() == "HIGH" else "MEDIUM",
                    explanation=r.explanation or "Information was not provided in the client request.",
                    requirement_id=r.id,
                    source_excerpt=r.source_excerpt,
                )
            )
        for r in unclear:
            issues.append(
                RiskIssueItem(
                    title=f"Unclear: {r.title}",
                    priority="MEDIUM",
                    explanation=r.explanation or "Subjective or underspecified wording needs clarification.",
                    requirement_id=r.id,
                    source_excerpt=r.source_excerpt,
                )
            )

        actions: list[str] = []
        if high_unresolved_q:
            actions.append(
                f"Resolve {len(high_unresolved_q)} high-priority open client question(s) before committing to estimates."
            )
        if deadline_unspecified:
            actions.append("Confirm a concrete launch date and milestone review schedule.")
        if responsibilities_unspecified:
            actions.append("Clarify who owns website copywriting, assets, and hosting setup.")
        if acceptance_unspecified:
            actions.append("Define final approval stakeholders and launch acceptance criteria.")
        if not actions:
            actions.append("Proceed to Statement of Work review with stakeholders.")

        return ScopeIntelligenceResponse(
            project_id=project_id,
            overall_risk_score=overall,
            risk_level=level,
            score_breakdown={
                "missing_requirements_pts": pts_missing,
                "unclear_requirements_pts": pts_unclear,
                "high_priority_questions_pts": pts_questions,
                "unspecified_deadline_pts": pts_deadline,
                "unspecified_responsibilities_pts": pts_resp,
                "unspecified_acceptance_pts": pts_accept,
            },
            risk_categories=categories,
            identified_issues=issues,
            recommended_actions=actions,
        )

    async def analyze_scope_change(
        self,
        project_id: uuid.UUID,
        owner_id: uuid.UUID,
        new_request: str,
    ) -> ScopeChangeAnalyzeResponse:
        await self.project_service.get_owned_project(project_id, owner_id)
        brief, reqs, _, scope_version = await self._get_latest_project_context(project_id)

        baseline_version = scope_version.version_number if scope_version else 1
        baseline_terms: set[str] = set()
        for r in reqs:
            if r.classification == RequirementClassification.CONFIRMED:
                for token in re.findall(r"[a-zA-Z]{4,}", r.title.lower()):
                    baseline_terms.add(token)
        if brief and brief.deliverables:
            for token in re.findall(r"[a-zA-Z]{4,}", brief.deliverables.lower()):
                baseline_terms.add(token)

        clauses = [
            c.strip()
            for c in re.split(r"[.!?\n;]+", new_request)
            if c.strip()
        ]

        covered: list[ScopeChangeFinding] = []
        modified: list[ScopeChangeFinding] = []
        new_items: list[ScopeChangeFinding] = []
        out_of_scope: list[ScopeChangeFinding] = []

        for clause in clauses:
            clause_lower = clause.lower()
            clause_tokens = set(re.findall(r"[a-zA-Z]{4,}", clause_lower))
            overlap = clause_tokens & baseline_terms
            has_high_impact = any(kw in clause_lower for kw in HIGH_IMPACT_KEYWORDS if kw not in baseline_terms)
            is_modifier = any(
                w in clause_lower
                for w in ("update", "change", "modify", "replace", "toggle", "redesign", "also")
            )

            if overlap and not has_high_impact and not is_modifier:
                covered.append(
                    ScopeChangeFinding(
                        requirement=clause[:100],
                        evidence_excerpt=clause,
                        explanation=f"Aligns with existing confirmed scope terms ({', '.join(sorted(overlap)[:3])}).",
                    )
                )
            elif overlap and is_modifier and not has_high_impact:
                modified.append(
                    ScopeChangeFinding(
                        requirement=clause[:100],
                        evidence_excerpt=clause,
                        explanation=f"Modifies existing scope area ({', '.join(sorted(overlap)[:3])}). Effort impact: To be confirmed.",
                    )
                )
            elif has_high_impact:
                out_of_scope.append(
                    ScopeChangeFinding(
                        requirement=clause[:100],
                        evidence_excerpt=clause,
                        explanation="Introduces net-new functional capability not present in the agreed baseline scope.",
                    )
                )
            else:
                new_items.append(
                    ScopeChangeFinding(
                        requirement=clause[:100],
                        evidence_excerpt=clause,
                        explanation="New request item not explicitly listed in the baseline scope. To be confirmed.",
                    )
                )

        suggested_reply = (
            "Thank you for sharing these updates. We compared them against our current project brief:\n"
            f"- Covered in baseline: {len(covered)} item(s)\n"
            f"- Modifications to existing scope: {len(modified)} item(s)\n"
            f"- New / potentially out-of-scope additions: {len(new_items) + len(out_of_scope)} item(s)\n\n"
            "Could you confirm whether you would like to include the new additions in Phase 1 (with timeline and budget impact To be confirmed) or schedule them for Phase 2?"
        )

        return ScopeChangeAnalyzeResponse(
            project_id=project_id,
            baseline_version=baseline_version,
            covered_requirements=covered,
            modified_requirements=modified,
            new_requirements=new_items,
            potentially_out_of_scope=out_of_scope,
            suggested_client_response=suggested_reply,
        )

    async def generate_sow_draft(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> SowDraftResponse:
        project = await self.project_service.get_owned_project(project_id, owner_id)
        brief, _, _, _ = await self._get_latest_project_context(project_id)

        if brief is None:
            return SowDraftResponse(
                project_id=project_id,
                project_overview=f"Statement of Work draft for {project.project_name}. Detailed scope: To be confirmed.",
                objectives="Project objectives: To be confirmed.",
                scope_of_work="Scope of work: To be confirmed.",
                deliverables="Deliverables: To be confirmed.",
                responsibilities="Client and delivery responsibilities: To be confirmed.",
                timeline="Target timeline and milestones: To be confirmed.",
                exclusions="Items outside confirmed scope: To be confirmed.",
                acceptance_criteria="Final acceptance criteria: To be confirmed.",
                pending_decisions="Generate and review a Project Brief from an analyzed submission first.",
            )

        return SowDraftResponse(
            project_id=project_id,
            project_overview=brief.project_overview or "To be confirmed.",
            objectives=brief.objectives or "To be confirmed.",
            scope_of_work=(
                f"{brief.deliverables or 'To be confirmed.'}\n\n"
                f"Technical Constraints:\n{brief.technical_constraints or 'To be confirmed.'}"
            ),
            deliverables=brief.deliverables or "To be confirmed.",
            responsibilities=brief.responsibilities or "To be confirmed.",
            timeline=brief.timeline or "To be confirmed.",
            exclusions=brief.scope_boundaries or "To be confirmed.",
            acceptance_criteria=brief.definition_of_done or "To be confirmed.",
            pending_decisions=brief.unresolved_decisions or "None pending.",
        )
