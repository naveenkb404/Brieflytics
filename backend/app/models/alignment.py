import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.database.base import Base
from app.models.clarification import ClientResponseReviewStatus


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ClientAlignment(Base):
    __tablename__ = "client_alignments"
    __table_args__ = (
        CheckConstraint("version_number >= 1", name="ck_alignment_version_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    brief_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_briefs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    share_token_hash: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(50), default="awaiting_clarification", index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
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

    project: Mapped["Project"] = relationship("Project", back_populates="alignments")
    brief: Mapped["ProjectBrief"] = relationship(
        "ProjectBrief", back_populates="alignments"
    )
    responses: Mapped[list["ClientResponse"]] = relationship(
        "ClientResponse", back_populates="alignment", cascade="all, delete-orphan"
    )
    clarification_form: Mapped["ClarificationForm | None"] = relationship(
        "ClarificationForm",
        back_populates="alignment",
        uselist=False,
        cascade="all, delete-orphan",
    )
    clarification_submissions: Mapped[list["ClarificationSubmission"]] = relationship(
        "ClarificationSubmission",
        back_populates="alignment",
        cascade="all, delete-orphan",
    )


class ClientResponse(Base):
    __tablename__ = "client_responses"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    alignment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("client_alignments.id", ondelete="CASCADE"),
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
    submission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("clarification_submissions.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    form_item_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("clarification_form_items.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    response_text: Mapped[str] = mapped_column(Text, nullable=False)
    review_status: Mapped[ClientResponseReviewStatus] = mapped_column(
        Enum(ClientResponseReviewStatus, name="client_response_review_status"),
        default=ClientResponseReviewStatus.PENDING_REVIEW,
        server_default=ClientResponseReviewStatus.PENDING_REVIEW.value,
        index=True,
        nullable=False,
    )
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )

    alignment: Mapped["ClientAlignment"] = relationship(
        "ClientAlignment", back_populates="responses"
    )
    requirement: Mapped["Requirement | None"] = relationship(
        "Requirement", back_populates="client_responses"
    )
    question: Mapped["ClientQuestion | None"] = relationship(
        "ClientQuestion", back_populates="client_responses"
    )
    submission: Mapped["ClarificationSubmission | None"] = relationship(
        "ClarificationSubmission", back_populates="responses"
    )
    form_item: Mapped["ClarificationFormItem | None"] = relationship(
        "ClarificationFormItem", back_populates="responses"
    )
    reviewed_by: Mapped["User | None"] = relationship("User")
    audit_logs: Mapped[list["ClarificationAuditLog"]] = relationship(
        "ClarificationAuditLog",
        back_populates="response",
        cascade="all, delete-orphan",
    )


class ScopeVersion(Base):
    __tablename__ = "scope_versions"
    __table_args__ = (
        CheckConstraint("version_number >= 1", name="ck_scope_version_positive"),
        UniqueConstraint(
            "project_id", "version_number", name="uq_scope_versions_project_version"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    brief_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("project_briefs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    previous_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scope_versions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    version_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )

    project: Mapped["Project"] = relationship(
        "Project", back_populates="scope_versions"
    )
    brief: Mapped["ProjectBrief"] = relationship(
        "ProjectBrief", back_populates="scope_versions"
    )
