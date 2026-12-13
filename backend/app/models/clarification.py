import enum
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates
from sqlalchemy.types import Uuid

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ClarificationFormStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    CLOSED = "CLOSED"


class ClarificationFieldType(str, enum.Enum):
    SHORT_TEXT = "SHORT_TEXT"
    LONG_TEXT = "LONG_TEXT"
    SINGLE_CHOICE = "SINGLE_CHOICE"
    DATE = "DATE"
    BUDGET = "BUDGET"


class ClarificationSubmissionStatus(str, enum.Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    PARTIALLY_REVIEWED = "PARTIALLY_REVIEWED"
    REVIEWED = "REVIEWED"


class ClientResponseReviewStatus(str, enum.Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"


class ClarificationAuditAction(str, enum.Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    REQUESTED_CLARIFICATION = "REQUESTED_CLARIFICATION"
    SCOPE_APPLIED = "SCOPE_APPLIED"
    SCOPE_APPLICATION_FAILED = "SCOPE_APPLICATION_FAILED"


class ClarificationApplicationStatus(str, enum.Enum):
    PENDING_APPLICATION = "PENDING_APPLICATION"
    APPLIED = "APPLIED"


class ClarificationForm(Base):
    __tablename__ = "clarification_forms"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    brief_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_briefs.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    alignment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("client_alignments.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ClarificationFormStatus] = mapped_column(
        Enum(ClarificationFormStatus, name="clarification_form_status"),
        default=ClarificationFormStatus.DRAFT,
        server_default=ClarificationFormStatus.DRAFT.value,
        index=True,
        nullable=False,
    )
    allow_multiple_submissions: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
        nullable=False,
    )

    project: Mapped["Project"] = relationship("Project")
    brief: Mapped["ProjectBrief | None"] = relationship("ProjectBrief")
    alignment: Mapped["ClientAlignment"] = relationship(
        "ClientAlignment", back_populates="clarification_form"
    )
    created_by: Mapped["User"] = relationship("User")
    items: Mapped[list["ClarificationFormItem"]] = relationship(
        "ClarificationFormItem",
        back_populates="form",
        cascade="all, delete-orphan",
        order_by="ClarificationFormItem.display_order",
    )
    submissions: Mapped[list["ClarificationSubmission"]] = relationship(
        "ClarificationSubmission",
        back_populates="form",
        cascade="all, delete-orphan",
    )


class ClarificationFormItem(Base):
    __tablename__ = "clarification_form_items"
    __table_args__ = (
        CheckConstraint(
            "display_order >= 0", name="ck_clarification_item_order_non_negative"
        ),
        CheckConstraint(
            "field_type != 'SINGLE_CHOICE' OR options_json IS NOT NULL",
            name="ck_clarification_item_single_choice_options",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    form_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("clarification_forms.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("client_questions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    requirement_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("requirements.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    helper_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    field_type: Mapped[ClarificationFieldType] = mapped_column(
        Enum(ClarificationFieldType, name="clarification_field_type"),
        default=ClarificationFieldType.LONG_TEXT,
        server_default=ClarificationFieldType.LONG_TEXT.value,
        nullable=False,
    )
    options_json: Mapped[list[str] | dict[str, Any] | None] = mapped_column(
        JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql"),
        nullable=True,
    )
    is_required: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    display_order: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
        nullable=False,
    )

    form: Mapped["ClarificationForm"] = relationship(
        "ClarificationForm", back_populates="items"
    )
    question: Mapped["ClientQuestion | None"] = relationship("ClientQuestion")
    requirement: Mapped["Requirement | None"] = relationship("Requirement")
    responses: Mapped[list["ClientResponse"]] = relationship(
        "ClientResponse", back_populates="form_item"
    )

    @validates("options_json")
    def _validate_options_json(
        self, _key: str, value: list[str] | dict[str, Any] | None
    ) -> list[str] | dict[str, Any] | None:
        if value is not None and isinstance(value, list) and len(value) == 0:
            raise ValueError("options_json cannot be an empty list.")
        return value


class ClarificationSubmission(Base):
    __tablename__ = "clarification_submissions"
    __table_args__ = (
        UniqueConstraint(
            "form_id",
            "submission_hash",
            name="uq_clarification_submission_form_hash",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    form_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("clarification_forms.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    alignment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("client_alignments.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    respondent_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    respondent_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    submission_hash: Mapped[str] = mapped_column(
        String(128), index=True, nullable=False
    )
    status: Mapped[ClarificationSubmissionStatus] = mapped_column(
        Enum(ClarificationSubmissionStatus, name="clarification_submission_status"),
        default=ClarificationSubmissionStatus.PENDING_REVIEW,
        server_default=ClarificationSubmissionStatus.PENDING_REVIEW.value,
        index=True,
        nullable=False,
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )

    form: Mapped["ClarificationForm"] = relationship(
        "ClarificationForm", back_populates="submissions"
    )
    alignment: Mapped["ClientAlignment"] = relationship(
        "ClientAlignment", back_populates="clarification_submissions"
    )
    responses: Mapped[list["ClientResponse"]] = relationship(
        "ClientResponse",
        back_populates="submission",
        cascade="all, delete-orphan",
    )


class ClarificationAuditLog(Base):
    __tablename__ = "clarification_audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    response_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("client_responses.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    action: Mapped[ClarificationAuditAction] = mapped_column(
        Enum(ClarificationAuditAction, name="clarification_audit_action"),
        index=True,
        nullable=False,
    )
    previous_state: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    new_state: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )

    project: Mapped["Project"] = relationship("Project")
    response: Mapped["ClientResponse"] = relationship(
        "ClientResponse", back_populates="audit_logs"
    )
    actor: Mapped["User | None"] = relationship("User")


class ApprovedClarification(Base):
    __tablename__ = "approved_clarifications"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    brief_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_briefs.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    response_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("client_responses.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    requirement_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("requirements.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    question_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("client_questions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    original_source_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_text: Mapped[str] = mapped_column(Text, nullable=False)
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    application_status: Mapped[ClarificationApplicationStatus] = mapped_column(
        Enum(ClarificationApplicationStatus, name="clarification_application_status"),
        default=ClarificationApplicationStatus.PENDING_APPLICATION,
        server_default=ClarificationApplicationStatus.PENDING_APPLICATION.value,
        index=True,
        nullable=False,
    )
    applied_scope_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scope_versions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    applied_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    applied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    target_section: Mapped[str | None] = mapped_column(String(60), nullable=True)
    is_scope_change: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    audit_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
        nullable=False,
    )

    project: Mapped["Project"] = relationship("Project")
    brief: Mapped["ProjectBrief | None"] = relationship("ProjectBrief")
    response: Mapped["ClientResponse"] = relationship("ClientResponse")
    requirement: Mapped["Requirement | None"] = relationship("Requirement")
    question: Mapped["ClientQuestion | None"] = relationship("ClientQuestion")
    approved_by: Mapped["User | None"] = relationship(
        "User", foreign_keys=[approved_by_id]
    )
    applied_by: Mapped["User | None"] = relationship(
        "User", foreign_keys=[applied_by_id]
    )
    applied_scope_version: Mapped["ScopeVersion | None"] = relationship("ScopeVersion")
