import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.database.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    project_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft", index=True, nullable=False)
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

    owner: Mapped["User"] = relationship("User", back_populates="projects")
    submissions: Mapped[list["ContentSubmission"]] = relationship(
        "ContentSubmission", back_populates="project", cascade="all, delete-orphan"
    )
    briefs: Mapped[list["ProjectBrief"]] = relationship(
        "ProjectBrief", back_populates="project", cascade="all, delete-orphan"
    )
    alignments: Mapped[list["ClientAlignment"]] = relationship(
        "ClientAlignment", back_populates="project", cascade="all, delete-orphan"
    )
    scope_versions: Mapped[list["ScopeVersion"]] = relationship(
        "ScopeVersion", back_populates="project", cascade="all, delete-orphan"
    )
