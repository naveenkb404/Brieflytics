import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RequirementClassification(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    UNCLEAR = "UNCLEAR"
    MISSING = "MISSING"


class AnalysisResult(Base):
    __tablename__ = "analysis_results"
    __table_args__ = (
        CheckConstraint("total_requirements >= 0", name="ck_analysis_total_non_negative"),
        CheckConstraint("confirmed_count >= 0", name="ck_analysis_confirmed_non_negative"),
        CheckConstraint("unclear_count >= 0", name="ck_analysis_unclear_non_negative"),
        CheckConstraint("missing_count >= 0", name="ck_analysis_missing_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("content_submissions.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    total_requirements: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    confirmed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unclear_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    missing_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    analysis_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )

    submission: Mapped["ContentSubmission"] = relationship(
        "ContentSubmission", back_populates="analysis_result"
    )
    requirements: Mapped[list["Requirement"]] = relationship(
        "Requirement", back_populates="analysis", cascade="all, delete-orphan"
    )
    briefs: Mapped[list["ProjectBrief"]] = relationship(
        "ProjectBrief", back_populates="analysis"
    )
    client_questions: Mapped[list["ClientQuestion"]] = relationship(
        "ClientQuestion", back_populates="analysis", cascade="all, delete-orphan"
    )


class Requirement(Base):
    __tablename__ = "requirements"
    __table_args__ = (
        CheckConstraint(
            "classification != 'MISSING' OR source_excerpt IS NULL",
            name="ck_requirements_missing_no_excerpt",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_results.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    classification: Mapped[RequirementClassification] = mapped_column(
        Enum(RequirementClassification, name="requirement_classification"),
        index=True,
        nullable=False,
    )
    source_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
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

    analysis: Mapped["AnalysisResult"] = relationship(
        "AnalysisResult", back_populates="requirements"
    )
    client_questions: Mapped[list["ClientQuestion"]] = relationship(
        "ClientQuestion", back_populates="related_requirement"
    )
    client_responses: Mapped[list["ClientResponse"]] = relationship(
        "ClientResponse", back_populates="requirement"
    )
