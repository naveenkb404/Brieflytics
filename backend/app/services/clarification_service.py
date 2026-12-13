from __future__ import annotations

import hashlib
import json
import re
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.alignment import ClientAlignment, ClientResponse, ScopeVersion
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ChecklistItem, ProjectBrief
from app.models.clarification import (
    ApprovedClarification,
    ClarificationApplicationStatus,
    ClarificationAuditAction,
    ClarificationAuditLog,
    ClarificationFieldType,
    ClarificationForm,
    ClarificationFormItem,
    ClarificationFormStatus,
    ClarificationSubmission,
    ClarificationSubmissionStatus,
    ClientResponseReviewStatus,
)
from app.models.project import Project
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission
from app.schemas.clarification import (
    ApplyClarificationRequest,
    ApprovedClarificationRead,
    ClarificationAuditLogRead,
    ClarificationFormCreateRequest,
    ClarificationFormCreateResponse,
    ClarificationFormItemInput,
    ClarificationFormRead,
    ClarificationSubmissionWithResponsesRead,
    ClarificationTraceabilityItem,
    DeveloperClientResponseRead,
    PublicClarificationFormView,
    PublicClarificationItemView,
    PublicFormSubmitRequest,
    PublicFormSubmitResponse,
    ReviewDecisionRequest,
    ScopeApplicationResult,
)
from app.schemas.outputs import ScopeVersionRead
from app.services.alignment_service import AlignmentService
from app.services.brief_service import BriefService
from app.services.project_service import ProjectService
from app.services.scope_version_service import ScopeVersionService

_BUDGET_RE = re.compile(
    r"^\s*(?:[$€£]|USD|EUR|GBP)?\s*\d[\d,]*(?:\.\d{1,2})?(?:\s*[-–to]+\s*(?:[$€£]|USD|EUR|GBP)?\s*\d[\d,]*(?:\.\d{1,2})?)?\s*(?:USD|EUR|GBP|k|K)?\s*$"
)


class ClarificationService:
    """Service for Smart Client Clarification forms, public submissions, and developer review."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.project_service = ProjectService(db)
        self.brief_service = BriefService(db)
        self.alignment_service = AlignmentService(db)
        self.scope_version_service = ScopeVersionService(db)

    @staticmethod
    def _suggest_field_type(text: str, category: str | None = None) -> ClarificationFieldType:
        lower = f"{text} {category or ''}".lower()
        if any(
            kw in lower
            for kw in ("budget", "cost", "price", "pricing", "spend", "funding", "fee")
        ):
            return ClarificationFieldType.BUDGET
        if any(
            kw in lower
            for kw in (
                "deadline",
                "target date",
                "completion date",
                "due date",
                "launch date",
                "exact date",
                "timeline",
                "when",
            )
        ):
            return ClarificationFieldType.DATE
        if len(text) <= 80 and any(
            kw in lower for kw in ("which ", "how many", "who ", "name of")
        ):
            return ClarificationFieldType.SHORT_TEXT
        return ClarificationFieldType.LONG_TEXT

    async def _load_project_questions(
        self, project_id: uuid.UUID
    ) -> list[ClientQuestion]:
        stmt = (
            select(ClientQuestion)
            .join(AnalysisResult, ClientQuestion.analysis_id == AnalysisResult.id)
            .join(ContentSubmission, AnalysisResult.submission_id == ContentSubmission.id)
            .where(ContentSubmission.project_id == project_id)
            .order_by(ClientQuestion.created_at.asc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def _load_project_requirements(
        self, project_id: uuid.UUID
    ) -> list[Requirement]:
        stmt = (
            select(Requirement)
            .join(AnalysisResult, Requirement.analysis_id == AnalysisResult.id)
            .join(ContentSubmission, AnalysisResult.submission_id == ContentSubmission.id)
            .where(ContentSubmission.project_id == project_id)
            .order_by(Requirement.created_at.asc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def generate_form_items(
        self,
        form: ClarificationForm,
        project_id: uuid.UUID,
        question_ids: list[uuid.UUID] | None = None,
        requirement_ids: list[uuid.UUID] | None = None,
        custom_items: list[ClarificationFormItemInput] | None = None,
    ) -> list[ClarificationFormItem]:
        project_questions = await self._load_project_questions(project_id)
        project_requirements = await self._load_project_requirements(project_id)
        questions_by_id = {q.id: q for q in project_questions}
        reqs_by_id = {r.id: r for r in project_requirements}

        items_to_create: list[ClarificationFormItem] = []
        order = 0
        covered_req_ids: set[uuid.UUID] = set()

        auto_mode = (
            question_ids is None
            and requirement_ids is None
            and not custom_items
        )

        if question_ids is not None:
            for q_id in question_ids:
                q = questions_by_id.get(q_id)
                if q is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Selected question does not belong to this project.",
                    )
                if q.related_requirement_id:
                    covered_req_ids.add(q.related_requirement_id)
                items_to_create.append(
                    ClarificationFormItem(
                        form_id=form.id,
                        question_id=q.id,
                        requirement_id=q.related_requirement_id,
                        prompt_text=q.question,
                        helper_text=q.reason,
                        field_type=self._suggest_field_type(q.question),
                        is_required=True,
                        display_order=order,
                    )
                )
                order += 1
        elif auto_mode:
            for q in project_questions:
                if not q.is_resolved:
                    if q.related_requirement_id:
                        covered_req_ids.add(q.related_requirement_id)
                    items_to_create.append(
                        ClarificationFormItem(
                            form_id=form.id,
                            question_id=q.id,
                            requirement_id=q.related_requirement_id,
                            prompt_text=q.question,
                            helper_text=q.reason,
                            field_type=self._suggest_field_type(q.question),
                            is_required=True,
                            display_order=order,
                        )
                    )
                    order += 1

        if requirement_ids is not None:
            for r_id in requirement_ids:
                req = reqs_by_id.get(r_id)
                if req is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Selected requirement does not belong to this project.",
                    )
                items_to_create.append(
                    ClarificationFormItem(
                        form_id=form.id,
                        requirement_id=req.id,
                        prompt_text=f"Please clarify: {req.title}",
                        helper_text=req.explanation or req.description,
                        field_type=self._suggest_field_type(req.title, req.category),
                        is_required=True,
                        display_order=order,
                    )
                )
                order += 1
        elif auto_mode:
            for req in project_requirements:
                if (
                    not req.is_resolved
                    and req.classification
                    in (
                        RequirementClassification.UNCLEAR,
                        RequirementClassification.MISSING,
                    )
                    and req.id not in covered_req_ids
                ):
                    items_to_create.append(
                        ClarificationFormItem(
                            form_id=form.id,
                            requirement_id=req.id,
                            prompt_text=f"Please clarify: {req.title}",
                            helper_text=req.explanation or req.description,
                            field_type=self._suggest_field_type(req.title, req.category),
                            is_required=True,
                            display_order=order,
                        )
                    )
                    order += 1

        for custom in custom_items or []:
            if custom.question_id and custom.question_id not in questions_by_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Custom item question_id does not belong to this project.",
                )
            if custom.requirement_id and custom.requirement_id not in reqs_by_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Custom item requirement_id does not belong to this project.",
                )
            items_to_create.append(
                ClarificationFormItem(
                    form_id=form.id,
                    question_id=custom.question_id,
                    requirement_id=custom.requirement_id,
                    prompt_text=custom.prompt_text.strip(),
                    helper_text=custom.helper_text.strip() if custom.helper_text else None,
                    field_type=custom.field_type,
                    options_json=custom.options_json,
                    is_required=custom.is_required,
                    display_order=custom.display_order if custom.display_order else order,
                )
            )
            order += 1

        for item in items_to_create:
            self.db.add(item)
        return items_to_create

    async def create_clarification_form(
        self,
        project_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: ClarificationFormCreateRequest,
    ) -> ClarificationFormCreateResponse:
        await self.project_service.get_owned_project(project_id, owner_id)

        resolved_brief_id: uuid.UUID | None = None
        if payload.brief_id is not None:
            brief = await self.brief_service.get_owned_brief(payload.brief_id, owner_id)
            if brief.project_id != project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Brief does not belong to the specified project.",
                )
            resolved_brief_id = brief.id
        else:
            brief_stmt = (
                select(ProjectBrief.id)
                .where(ProjectBrief.project_id == project_id)
                .order_by(ProjectBrief.created_at.desc())
                .limit(1)
            )
            resolved_brief_id = (await self.db.execute(brief_stmt)).scalar_one_or_none()

        raw_token = secrets.token_urlsafe(32)
        token_hash = AlignmentService._hash_token(raw_token)
        expires_at = datetime.now(timezone.utc) + timedelta(days=payload.expires_in_days)

        alignment = ClientAlignment(
            project_id=project_id,
            brief_id=resolved_brief_id,
            share_token_hash=token_hash,
            status="awaiting_clarification",
            version_number=1,
            expires_at=expires_at,
        )
        self.db.add(alignment)
        await self.db.flush()

        form = ClarificationForm(
            project_id=project_id,
            brief_id=resolved_brief_id,
            alignment_id=alignment.id,
            created_by_id=owner_id,
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            status=(
                ClarificationFormStatus.PUBLISHED
                if payload.publish_immediately
                else ClarificationFormStatus.DRAFT
            ),
            allow_multiple_submissions=payload.allow_multiple_submissions,
        )
        self.db.add(form)
        await self.db.flush()

        items = await self.generate_form_items(
            form=form,
            project_id=project_id,
            question_ids=payload.question_ids,
            requirement_ids=payload.requirement_ids,
            custom_items=payload.custom_items,
        )
        if not items:
            await self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No unresolved questions, requirements, or custom items found to create a clarification form.",
            )

        await self.db.commit()

        reload_stmt = (
            select(ClarificationForm)
            .where(ClarificationForm.id == form.id)
            .options(selectinload(ClarificationForm.items))
        )
        loaded_form = (await self.db.execute(reload_stmt)).scalar_one()

        return ClarificationFormCreateResponse(
            form=ClarificationFormRead.model_validate(loaded_form),
            share_token=raw_token,
            expires_at=expires_at,
        )

    async def publish_clarification_form(
        self, form_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ClarificationFormRead:
        stmt = (
            select(ClarificationForm)
            .where(ClarificationForm.id == form_id)
            .options(selectinload(ClarificationForm.items))
        )
        form = (await self.db.execute(stmt)).scalar_one_or_none()
        if form is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clarification form not found.",
            )
        await self.project_service.get_owned_project(form.project_id, owner_id)
        if form.status == ClarificationFormStatus.CLOSED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Closed clarification forms cannot be republished.",
            )
        form.status = ClarificationFormStatus.PUBLISHED
        await self.db.commit()
        await self.db.refresh(form)
        return ClarificationFormRead.model_validate(form)

    async def list_project_forms(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[ClarificationFormRead]:
        await self.project_service.get_owned_project(project_id, owner_id)
        stmt = (
            select(ClarificationForm)
            .where(ClarificationForm.project_id == project_id)
            .options(selectinload(ClarificationForm.items))
            .order_by(ClarificationForm.created_at.desc())
        )
        forms = (await self.db.execute(stmt)).scalars().all()
        return [ClarificationFormRead.model_validate(f) for f in forms]

    async def get_public_form(self, raw_token: str) -> PublicClarificationFormView:
        alignment = await self.alignment_service._resolve_active_alignment(raw_token)
        stmt = (
            select(ClarificationForm)
            .where(ClarificationForm.alignment_id == alignment.id)
            .options(selectinload(ClarificationForm.items))
        )
        form = (await self.db.execute(stmt)).scalar_one_or_none()
        if form is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clarification form not found for this link.",
            )
        if form.status != ClarificationFormStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This clarification form is not currently accepting responses.",
            )

        project_name = (
            await self.db.execute(
                select(Project.project_name).where(Project.id == form.project_id)
            )
        ).scalar_one()

        sorted_items = sorted(form.items, key=lambda i: (i.display_order, i.created_at))
        return PublicClarificationFormView(
            id=form.id,
            title=form.title,
            description=form.description,
            project_name=project_name,
            status=form.status,
            allow_multiple_submissions=form.allow_multiple_submissions,
            expires_at=alignment.expires_at,
            items=[
                PublicClarificationItemView(
                    id=item.id,
                    prompt_text=item.prompt_text,
                    helper_text=item.helper_text,
                    field_type=item.field_type,
                    options_json=item.options_json,
                    is_required=item.is_required,
                    display_order=item.display_order,
                )
                for item in sorted_items
            ],
        )

    @staticmethod
    def _validate_answer_value(item: ClarificationFormItem, raw_text: str) -> str:
        cleaned = raw_text.strip()
        if not cleaned:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Response for '{item.prompt_text}' cannot be empty.",
            )

        if item.field_type == ClarificationFieldType.SINGLE_CHOICE:
            allowed_options = item.options_json if isinstance(item.options_json, list) else []
            if cleaned not in allowed_options:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid choice for '{item.prompt_text}'.",
                )
        elif item.field_type == ClarificationFieldType.DATE:
            try:
                date.fromisoformat(cleaned)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid date format for '{item.prompt_text}'. Use YYYY-MM-DD.",
                ) from exc
        elif item.field_type == ClarificationFieldType.BUDGET:
            if not _BUDGET_RE.match(cleaned):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid budget value for '{item.prompt_text}'. Provide a numeric amount or range.",
                )
        return cleaned

    async def submit_public_response(
        self, raw_token: str, payload: PublicFormSubmitRequest
    ) -> PublicFormSubmitResponse:
        alignment = await self.alignment_service._resolve_active_alignment(raw_token)
        stmt = (
            select(ClarificationForm)
            .where(ClarificationForm.alignment_id == alignment.id)
            .options(selectinload(ClarificationForm.items))
        )
        form = (await self.db.execute(stmt)).scalar_one_or_none()
        if form is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clarification form not found for this link.",
            )
        if form.status != ClarificationFormStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This clarification form is not currently accepting responses.",
            )

        if not form.allow_multiple_submissions:
            existing_sub = (
                await self.db.execute(
                    select(ClarificationSubmission.id)
                    .where(ClarificationSubmission.form_id == form.id)
                    .limit(1)
                )
            ).scalar_one_or_none()
            if existing_sub is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A response has already been submitted for this clarification form.",
                )

        items_by_id = {item.id: item for item in form.items}
        seen_item_ids: set[uuid.UUID] = set()
        validated_answers: list[tuple[ClarificationFormItem, str]] = []

        for ans in payload.answers:
            if ans.form_item_id in seen_item_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Duplicate answers for the same form item are not allowed.",
                )
            seen_item_ids.add(ans.form_item_id)

            item = items_by_id.get(ans.form_item_id)
            if item is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Submitted form_item_id does not belong to this clarification form.",
                )
            cleaned = self._validate_answer_value(item, ans.response_text)
            validated_answers.append((item, cleaned))

        for item in form.items:
            if item.is_required and item.id not in seen_item_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Required question '{item.prompt_text}' must be answered.",
                )

        normalized_email = (
            payload.respondent_email.strip().lower()
            if payload.respondent_email
            else ""
        )
        hash_payload = json.dumps(
            {
                "form_id": str(form.id),
                "email": normalized_email,
                "answers": sorted(
                    [(str(item.id), text) for item, text in validated_answers],
                    key=lambda pair: pair[0],
                ),
            },
            sort_keys=True,
        )
        submission_hash = hashlib.sha256(hash_payload.encode("utf-8")).hexdigest()

        dup_sub = (
            await self.db.execute(
                select(ClarificationSubmission.id)
                .where(
                    ClarificationSubmission.form_id == form.id,
                    ClarificationSubmission.submission_hash == submission_hash,
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        if dup_sub is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Duplicate clarification submission detected.",
            )

        submission = ClarificationSubmission(
            form_id=form.id,
            alignment_id=alignment.id,
            respondent_name=payload.respondent_name.strip()
            if payload.respondent_name
            else None,
            respondent_email=payload.respondent_email.strip()
            if payload.respondent_email
            else None,
            submission_hash=submission_hash,
            status=ClarificationSubmissionStatus.PENDING_REVIEW,
        )
        self.db.add(submission)
        await self.db.flush()

        for item, cleaned_text in validated_answers:
            self.db.add(
                ClientResponse(
                    alignment_id=alignment.id,
                    submission_id=submission.id,
                    form_item_id=item.id,
                    requirement_id=item.requirement_id,
                    question_id=item.question_id,
                    response_text=cleaned_text,
                    review_status=ClientResponseReviewStatus.PENDING_REVIEW,
                )
            )

        await self.db.commit()
        await self.db.refresh(submission)

        return PublicFormSubmitResponse(
            submission_id=submission.id,
            status=submission.status,
            submitted_at=submission.submitted_at,
            answer_count=len(validated_answers),
        )

    async def list_project_responses(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[ClarificationSubmissionWithResponsesRead]:
        await self.project_service.get_owned_project(project_id, owner_id)
        stmt = (
            select(ClarificationSubmission)
            .join(ClarificationForm, ClarificationSubmission.form_id == ClarificationForm.id)
            .where(ClarificationForm.project_id == project_id)
            .options(selectinload(ClarificationSubmission.responses))
            .order_by(ClarificationSubmission.submitted_at.desc())
        )
        submissions = (await self.db.execute(stmt)).scalars().all()
        return [
            ClarificationSubmissionWithResponsesRead.model_validate(s)
            for s in submissions
        ]

    async def review_client_response(
        self,
        response_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: ReviewDecisionRequest,
    ) -> DeveloperClientResponseRead:
        resp_stmt = select(ClientResponse).where(ClientResponse.id == response_id)
        response = (await self.db.execute(resp_stmt)).scalar_one_or_none()
        if response is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clarification response not found.",
            )

        align_stmt = select(ClientAlignment).where(
            ClientAlignment.id == response.alignment_id
        )
        alignment = (await self.db.execute(align_stmt)).scalar_one()
        await self.project_service.get_owned_project(alignment.project_id, owner_id)

        action_to_status = {
            ClarificationAuditAction.APPROVED: ClientResponseReviewStatus.APPROVED,
            ClarificationAuditAction.REJECTED: ClientResponseReviewStatus.REJECTED,
            ClarificationAuditAction.REQUESTED_CLARIFICATION: ClientResponseReviewStatus.NEEDS_CLARIFICATION,
        }
        target_status = action_to_status[payload.action]

        if response.review_status == target_status:
            return DeveloperClientResponseRead.model_validate(response)

        if response.review_status in (
            ClientResponseReviewStatus.APPROVED,
            ClientResponseReviewStatus.REJECTED,
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A finalized review decision cannot be overwritten.",
            )

        previous_state = {
            "review_status": response.review_status.value,
            "reviewer_notes": response.reviewer_notes,
        }

        response.review_status = target_status
        response.reviewed_by_id = owner_id
        response.reviewed_at = datetime.now(timezone.utc)
        response.reviewer_notes = payload.notes.strip() if payload.notes else None

        new_state = {
            "review_status": target_status.value,
            "reviewer_notes": response.reviewer_notes,
        }

        self.db.add(
            ClarificationAuditLog(
                project_id=alignment.project_id,
                response_id=response.id,
                actor_id=owner_id,
                action=payload.action,
                previous_state=previous_state,
                new_state=new_state,
                notes=response.reviewer_notes,
            )
        )

        if response.submission_id is not None:
            sub_stmt = select(ClarificationSubmission).where(
                ClarificationSubmission.id == response.submission_id
            )
            submission = (await self.db.execute(sub_stmt)).scalar_one_or_none()
            if submission is not None:
                siblings_stmt = select(ClientResponse.review_status).where(
                    ClientResponse.submission_id == submission.id
                )
                sibling_statuses = list((await self.db.execute(siblings_stmt)).scalars().all())
                if all(
                    s != ClientResponseReviewStatus.PENDING_REVIEW
                    for s in sibling_statuses
                ):
                    submission.status = ClarificationSubmissionStatus.REVIEWED
                elif any(
                    s != ClientResponseReviewStatus.PENDING_REVIEW
                    for s in sibling_statuses
                ):
                    submission.status = ClarificationSubmissionStatus.PARTIALLY_REVIEWED

        if target_status == ClientResponseReviewStatus.APPROVED:
            existing_approved = (
                await self.db.execute(
                    select(ApprovedClarification.id).where(
                        ApprovedClarification.response_id == response.id
                    )
                )
            ).scalar_one_or_none()
            if existing_approved is None:
                linked_req = None
                if response.requirement_id is not None:
                    linked_req = (
                        await self.db.execute(
                            select(Requirement).where(Requirement.id == response.requirement_id)
                        )
                    ).scalar_one_or_none()
                self.db.add(
                    ApprovedClarification(
                        project_id=alignment.project_id,
                        brief_id=alignment.brief_id,
                        response_id=response.id,
                        requirement_id=response.requirement_id,
                        question_id=response.question_id,
                        original_source_excerpt=linked_req.source_excerpt if linked_req else None,
                        approved_text=response.response_text,
                        approved_by_id=owner_id,
                        approved_at=response.reviewed_at or datetime.now(timezone.utc),
                        application_status=ClarificationApplicationStatus.PENDING_APPLICATION,
                        audit_metadata={
                            "reviewer_notes": response.reviewer_notes,
                            "original_classification": (
                                linked_req.classification.value if linked_req else None
                            ),
                            "original_title": linked_req.title if linked_req else None,
                        },
                    )
                )

        await self.db.commit()
        await self.db.refresh(response)
        return DeveloperClientResponseRead.model_validate(response)

    async def get_clarification_audit_history(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[ClarificationAuditLogRead]:
        await self.project_service.get_owned_project(project_id, owner_id)
        stmt = (
            select(ClarificationAuditLog)
            .where(ClarificationAuditLog.project_id == project_id)
            .order_by(ClarificationAuditLog.created_at.desc())
        )
        logs = (await self.db.execute(stmt)).scalars().all()
        return [ClarificationAuditLogRead.model_validate(log) for log in logs]

    # --- Phase 5: Approved Clarifications & Transactional Scope Application ---

    @staticmethod
    def _infer_target_section(
        req: Requirement | None,
        question: ClientQuestion | None,
        form_item: ClarificationFormItem | None,
        requested_section: str | None,
        mark_as_scope_change: bool,
    ) -> str:
        allowed_sections = {
            "timeline",
            "budget",
            "responsibilities",
            "technical_constraints",
            "definition_of_done",
            "scope_boundaries",
            "scope_change",
            "supplementary_clarification",
        }
        if mark_as_scope_change:
            return "scope_change"
        if requested_section:
            normalized = requested_section.strip().lower()
            if normalized not in allowed_sections:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported target_section '{requested_section}'.",
                )
            return normalized

        if form_item is not None:
            if form_item.field_type == ClarificationFieldType.DATE:
                return "timeline"
            if form_item.field_type == ClarificationFieldType.BUDGET:
                return "budget"

        combined = " ".join(
            part
            for part in [
                req.title if req else "",
                req.category if req else "",
                question.question if question else "",
                form_item.prompt_text if form_item else "",
            ]
            if part
        ).lower()
        if any(kw in combined for kw in ("timeline", "deadline", "launch", "date")):
            return "timeline"
        if any(kw in combined for kw in ("budget", "cost", "price", "funding")):
            return "budget"
        if any(kw in combined for kw in ("hosting", "content", "responsib", "owner")):
            return "responsibilities"
        if any(kw in combined for kw in ("technical", "stack", "integration", "browser")):
            return "technical_constraints"
        return "definition_of_done"

    @staticmethod
    def _append_clarification_line(existing: str | None, line: str) -> str:
        base = (existing or "").strip()
        if not base or base.lower() == "to be confirmed":
            return line
        if line in base:
            return base
        return f"{base}\n{line}"

    def _apply_answer_to_brief(
        self,
        brief: ProjectBrief,
        section: str,
        answer_text: str,
        ref_label: str,
        is_scope_change: bool,
    ) -> str:
        if section == "supplementary_clarification":
            return "approved_clarifications_only"
        if is_scope_change or section == "scope_change":
            brief.scope_boundaries = self._append_clarification_line(
                brief.scope_boundaries,
                f"[Scope Change Flagged - {ref_label}] {answer_text}",
            )
            return "scope_boundaries"

        if section == "timeline":
            brief.timeline = self._append_clarification_line(
                brief.timeline,
                f"Confirmed clarification ({ref_label}): {answer_text}",
            )
            return "timeline"
        if section == "budget":
            brief.scope_boundaries = self._append_clarification_line(
                brief.scope_boundaries,
                f"Approved budget clarification ({ref_label}): {answer_text}",
            )
            return "scope_boundaries"
        if section == "responsibilities":
            brief.responsibilities = self._append_clarification_line(
                brief.responsibilities,
                f"Clarified responsibility ({ref_label}): {answer_text}",
            )
            return "responsibilities"
        if section == "technical_constraints":
            brief.technical_constraints = self._append_clarification_line(
                brief.technical_constraints,
                f"Clarified technical constraint ({ref_label}): {answer_text}",
            )
            return "technical_constraints"
        if section == "scope_boundaries":
            brief.scope_boundaries = self._append_clarification_line(
                brief.scope_boundaries,
                f"Clarified boundary ({ref_label}): {answer_text}",
            )
            return "scope_boundaries"

        brief.definition_of_done = self._append_clarification_line(
            brief.definition_of_done,
            f"Approved clarification ({ref_label}): {answer_text}",
        )
        return "definition_of_done"

    async def list_approved_clarifications(
        self,
        project_id: uuid.UUID,
        owner_id: uuid.UUID,
        status_filter: ClarificationApplicationStatus | None = None,
    ) -> list[ApprovedClarificationRead]:
        await self.project_service.get_owned_project(project_id, owner_id)
        stmt = select(ApprovedClarification).where(
            ApprovedClarification.project_id == project_id
        )
        if status_filter is not None:
            stmt = stmt.where(ApprovedClarification.application_status == status_filter)
        stmt = stmt.order_by(ApprovedClarification.approved_at.desc())
        rows = (await self.db.execute(stmt)).scalars().all()
        return [ApprovedClarificationRead.model_validate(r) for r in rows]

    async def list_scope_versions(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[ScopeVersionRead]:
        await self.project_service.get_owned_project(project_id, owner_id)
        stmt = (
            select(ScopeVersion)
            .where(ScopeVersion.project_id == project_id)
            .order_by(ScopeVersion.version_number.desc(), ScopeVersion.created_at.desc())
        )
        rows = (await self.db.execute(stmt)).scalars().all()
        return [ScopeVersionRead.model_validate(r) for r in rows]

    async def get_clarification_traceability(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[ClarificationTraceabilityItem]:
        await self.project_service.get_owned_project(project_id, owner_id)
        stmt = (
            select(ApprovedClarification)
            .where(ApprovedClarification.project_id == project_id)
            .order_by(ApprovedClarification.approved_at.desc())
        )
        approved_rows = (await self.db.execute(stmt)).scalars().all()

        req_ids = {r.requirement_id for r in approved_rows if r.requirement_id}
        q_ids = {r.question_id for r in approved_rows if r.question_id}
        ver_ids = {
            r.applied_scope_version_id for r in approved_rows if r.applied_scope_version_id
        }

        reqs_by_id: dict[uuid.UUID, Requirement] = {}
        if req_ids:
            reqs_by_id = {
                r.id: r
                for r in (
                    await self.db.execute(
                        select(Requirement).where(Requirement.id.in_(req_ids))
                    )
                )
                .scalars()
                .all()
            }

        qs_by_id: dict[uuid.UUID, ClientQuestion] = {}
        if q_ids:
            qs_by_id = {
                q.id: q
                for q in (
                    await self.db.execute(
                        select(ClientQuestion).where(ClientQuestion.id.in_(q_ids))
                    )
                )
                .scalars()
                .all()
            }

        vers_by_id: dict[uuid.UUID, ScopeVersion] = {}
        if ver_ids:
            vers_by_id = {
                v.id: v
                for v in (
                    await self.db.execute(
                        select(ScopeVersion).where(ScopeVersion.id.in_(ver_ids))
                    )
                )
                .scalars()
                .all()
            }

        items: list[ClarificationTraceabilityItem] = []
        for row in approved_rows:
            req = reqs_by_id.get(row.requirement_id) if row.requirement_id else None
            q = qs_by_id.get(row.question_id) if row.question_id else None
            ver = (
                vers_by_id.get(row.applied_scope_version_id)
                if row.applied_scope_version_id
                else None
            )
            items.append(
                ClarificationTraceabilityItem(
                    approved_clarification=ApprovedClarificationRead.model_validate(row),
                    requirement_title=req.title if req else None,
                    requirement_classification=(
                        req.classification.value if req else None
                    ),
                    original_source_excerpt=(
                        row.original_source_excerpt
                        or (req.source_excerpt if req else None)
                    ),
                    question_text=q.question if q else None,
                    scope_version_number=ver.version_number if ver else None,
                )
            )
        return items

    async def apply_approved_clarification(
        self,
        target_id: uuid.UUID,
        owner_id: uuid.UUID,
        payload: ApplyClarificationRequest,
    ) -> ScopeApplicationResult:
        # Locate ApprovedClarification by its id OR its linked response_id
        approved = (
            await self.db.execute(
                select(ApprovedClarification).where(
                    or_(
                        ApprovedClarification.id == target_id,
                        ApprovedClarification.response_id == target_id,
                    )
                )
            )
        ).scalar_one_or_none()

        if approved is None:
            resp = (
                await self.db.execute(
                    select(ClientResponse).where(ClientResponse.id == target_id)
                )
            ).scalar_one_or_none()
            if resp is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Clarification response or approved record not found.",
                )
            align = (
                await self.db.execute(
                    select(ClientAlignment).where(ClientAlignment.id == resp.alignment_id)
                )
            ).scalar_one()
            await self.project_service.get_owned_project(align.project_id, owner_id)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only developer-approved responses can be applied to project scope.",
            )

        await self.project_service.get_owned_project(approved.project_id, owner_id)

        response = (
            await self.db.execute(
                select(ClientResponse).where(ClientResponse.id == approved.response_id)
            )
        ).scalar_one()
        if response.review_status != ClientResponseReviewStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only developer-approved responses can be applied to project scope.",
            )

        if approved.application_status == ClarificationApplicationStatus.APPLIED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This approved clarification has already been applied to project scope.",
            )

        brief = None
        if approved.brief_id is not None:
            brief = (
                await self.db.execute(
                    select(ProjectBrief).where(ProjectBrief.id == approved.brief_id)
                )
            ).scalar_one_or_none()
        if brief is None:
            brief = (
                await self.db.execute(
                    select(ProjectBrief)
                    .where(ProjectBrief.project_id == approved.project_id)
                    .order_by(ProjectBrief.created_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
        if brief is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Generate a Project Brief before applying clarifications to scope.",
            )

        linked_req = None
        if approved.requirement_id is not None:
            linked_req = (
                await self.db.execute(
                    select(Requirement).where(Requirement.id == approved.requirement_id)
                )
            ).scalar_one_or_none()

        linked_q = None
        if approved.question_id is not None:
            linked_q = (
                await self.db.execute(
                    select(ClientQuestion).where(ClientQuestion.id == approved.question_id)
                )
            ).scalar_one_or_none()

        form_item = None
        if response.form_item_id is not None:
            form_item = (
                await self.db.execute(
                    select(ClarificationFormItem).where(
                        ClarificationFormItem.id == response.form_item_id
                    )
                )
            ).scalar_one_or_none()

        section = self._infer_target_section(
            req=linked_req,
            question=linked_q,
            form_item=form_item,
            requested_section=payload.target_section,
            mark_as_scope_change=payload.mark_as_scope_change,
        )
        is_scope_change = payload.mark_as_scope_change or section == "scope_change"
        ref_label = (
            linked_req.title
            if linked_req
            else (form_item.prompt_text[:60] if form_item else "Client Clarification")
        )

        approved_id = approved.id
        brief_id = brief.id
        req_id = linked_req.id if linked_req is not None else None
        q_id = linked_q.id if linked_q is not None else None

        async def _op(attempt: int) -> ScopeApplicationResult:
            nonlocal approved, brief, linked_req, linked_q

            if attempt > 0:
                approved = (
                    await self.db.execute(
                        select(ApprovedClarification).where(
                            ApprovedClarification.id == approved_id
                        )
                    )
                ).scalar_one()
                if approved.application_status == ClarificationApplicationStatus.APPLIED:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This approved clarification has already been applied to project scope.",
                    )
                brief = (
                    await self.db.execute(
                        select(ProjectBrief).where(ProjectBrief.id == brief_id)
                    )
                ).scalar_one()
                linked_req = (
                    (
                        await self.db.execute(
                            select(Requirement).where(Requirement.id == req_id)
                        )
                    ).scalar_one_or_none()
                    if req_id is not None
                    else None
                )
                linked_q = (
                    (
                        await self.db.execute(
                            select(ClientQuestion).where(ClientQuestion.id == q_id)
                        )
                    ).scalar_one_or_none()
                    if q_id is not None
                    else None
                )

            # Atomically claim PENDING_APPLICATION inside this transaction so concurrent duplicates fail
            claim_stmt = (
                update(ApprovedClarification)
                .where(
                    ApprovedClarification.id == approved_id,
                    ApprovedClarification.application_status
                    == ClarificationApplicationStatus.PENDING_APPLICATION,
                )
                .values(application_status=ClarificationApplicationStatus.APPLIED)
            )
            claim_res = await self.db.execute(claim_stmt)
            if claim_res.rowcount != 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This approved clarification has already been applied to project scope.",
                )

            # Lock project first so concurrent updates serialize on PostgreSQL
            await self.scope_version_service.lock_project_for_versioning(
                approved.project_id
            )
            latest_ver = await self.scope_version_service.get_latest_version(
                approved.project_id
            )

            updated_section = self._apply_answer_to_brief(
                brief=brief,
                section=section,
                answer_text=approved.approved_text,
                ref_label=ref_label,
                is_scope_change=is_scope_change,
            )

            if linked_req is not None:
                # Only update resolution flag; NEVER mutate title, description, source_excerpt, or classification
                linked_req.is_resolved = True
            if linked_q is not None:
                linked_q.is_resolved = True

            if (
                payload.create_checklist_item
                and payload.checklist_title
                and payload.checklist_title.strip()
                and not is_scope_change
            ):
                self.db.add(
                    ChecklistItem(
                        brief_id=brief.id,
                        title=payload.checklist_title.strip(),
                        description=f"Derived from approved clarification {approved.id}",
                        is_completed=False,
                        is_confirmed=True,
                    )
                )
                await self.db.flush()

            checklist_rows = (
                (
                    await self.db.execute(
                        select(ChecklistItem)
                        .where(ChecklistItem.brief_id == brief.id)
                        .order_by(ChecklistItem.created_at.asc())
                    )
                )
                .scalars()
                .all()
            )

            previously_applied_ids = [
                str(cid)
                for cid in (
                    await self.db.execute(
                        select(ApprovedClarification.id).where(
                            ApprovedClarification.project_id == approved.project_id,
                            ApprovedClarification.application_status
                            == ClarificationApplicationStatus.APPLIED,
                        )
                    )
                )
                .scalars()
                .all()
            ]
            previously_applied_ids.append(str(approved.id))

            now_ts = datetime.now(timezone.utc)
            new_version = await self.scope_version_service.create_next_version(
                project_id=approved.project_id,
                brief_id=brief.id,
                created_by_id=owner_id,
                version_snapshot={
                    "source": "clarification_application",
                    "applied_clarification_id": str(approved.id),
                    "approved_clarification_ids": previously_applied_ids,
                    "is_scope_change": is_scope_change,
                    "updated_brief_section": updated_section,
                    "notes": payload.notes.strip() if payload.notes else "",
                    "applied_by_id": str(owner_id),
                    "applied_at": now_ts.isoformat(),
                    "brief_snapshot": {
                        "project_overview": brief.project_overview,
                        "objectives": brief.objectives,
                        "deliverables": brief.deliverables,
                        "technical_constraints": brief.technical_constraints,
                        "responsibilities": brief.responsibilities,
                        "timeline": brief.timeline,
                        "scope_boundaries": brief.scope_boundaries,
                        "definition_of_done": brief.definition_of_done,
                        "unresolved_decisions": brief.unresolved_decisions,
                    },
                    "checklist_snapshot": [
                        {
                            "id": str(c.id),
                            "title": c.title,
                            "is_confirmed": c.is_confirmed,
                            "is_completed": c.is_completed,
                        }
                        for c in checklist_rows
                    ],
                },
            )

            previous_state = {
                "application_status": ClarificationApplicationStatus.PENDING_APPLICATION.value,
                "scope_version_id": str(latest_ver.id) if latest_ver else None,
                "scope_version_number": (
                    latest_ver.version_number if latest_ver else None
                ),
            }

            approved.brief_id = brief.id
            approved.application_status = ClarificationApplicationStatus.APPLIED
            approved.applied_scope_version_id = new_version.id
            approved.applied_by_id = owner_id
            approved.applied_at = now_ts
            approved.target_section = updated_section
            approved.is_scope_change = is_scope_change

            new_state = {
                "application_status": ClarificationApplicationStatus.APPLIED.value,
                "scope_version_id": str(new_version.id),
                "scope_version_number": new_version.version_number,
                "updated_brief_section": updated_section,
                "is_scope_change": is_scope_change,
            }

            self.db.add(
                ClarificationAuditLog(
                    project_id=approved.project_id,
                    response_id=approved.response_id,
                    actor_id=owner_id,
                    action=ClarificationAuditAction.SCOPE_APPLIED,
                    previous_state=previous_state,
                    new_state=new_state,
                    notes=payload.notes.strip() if payload.notes else None,
                )
            )

            await self.db.commit()
            await self.db.refresh(approved)
            await self.db.refresh(new_version)

            return ScopeApplicationResult(
                approved_clarification=ApprovedClarificationRead.model_validate(
                    approved
                ),
                scope_version=ScopeVersionRead.model_validate(new_version),
                updated_brief_section=updated_section,
                is_scope_change=is_scope_change,
            )

        return await self.scope_version_service.run_with_version_retry(_op)
