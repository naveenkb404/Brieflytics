from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.alignment import ScopeVersion
from app.models.project import Project

T = TypeVar("T")


class ScopeVersionService:
    """Centralized, concurrency-safe service for creating immutable ScopeVersion records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    @staticmethod
    def is_version_conflict_error(exc: Exception) -> bool:
        """Return True only for version-sequence unique conflicts or SQLite write locks."""
        msg = str(getattr(exc, "orig", exc)).lower()
        if isinstance(exc, IntegrityError):
            return (
                "uq_scope_versions_project_version" in msg
                or "scope_versions.project_id, scope_versions.version_number" in msg
            )
        if isinstance(exc, OperationalError):
            return "database is locked" in msg
        return False

    async def lock_project_for_versioning(self, project_id: uuid.UUID) -> None:
        """Acquire a row lock on Project for dialects supporting SELECT ... FOR UPDATE."""
        bind = self.db.get_bind()
        stmt = select(Project.id).where(Project.id == project_id)
        if bind is not None and bind.dialect.name != "sqlite":
            stmt = stmt.with_for_update()
        await self.db.execute(stmt)

    async def get_latest_version(self, project_id: uuid.UUID) -> ScopeVersion | None:
        stmt = (
            select(ScopeVersion)
            .where(ScopeVersion.project_id == project_id)
            .order_by(ScopeVersion.version_number.desc(), ScopeVersion.created_at.desc())
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create_next_version(
        self,
        *,
        project_id: uuid.UUID,
        brief_id: uuid.UUID,
        version_snapshot: dict[str, Any],
        created_by_id: uuid.UUID | None = None,
    ) -> ScopeVersion:
        """Create and flush the next immutable ScopeVersion in a single project sequence."""
        await self.lock_project_for_versioning(project_id)
        latest = await self.get_latest_version(project_id)
        next_number = (latest.version_number + 1) if latest is not None else 1

        enriched_snapshot = {
            **version_snapshot,
            "previous_version_id": str(latest.id) if latest is not None else None,
            "previous_version_number": (
                latest.version_number if latest is not None else None
            ),
        }

        version = ScopeVersion(
            project_id=project_id,
            brief_id=brief_id,
            previous_version_id=latest.id if latest is not None else None,
            created_by_id=created_by_id,
            version_number=next_number,
            version_snapshot=enriched_snapshot,
        )
        self.db.add(version)
        await self.db.flush()
        return version

    async def run_with_version_retry(
        self,
        operation: Callable[[int], Awaitable[T]],
        *,
        max_attempts: int = 5,
    ) -> T:
        """Execute a transactional versioning operation, retrying only on version conflicts."""
        last_error: Exception | None = None
        for attempt in range(max_attempts):
            try:
                return await operation(attempt)
            except (IntegrityError, OperationalError) as exc:
                await self.db.rollback()
                if not self.is_version_conflict_error(exc):
                    raise
                last_error = exc
                await asyncio.sleep(0.02 * (attempt + 1))
            except Exception:
                await self.db.rollback()
                raise

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Concurrent scope version conflict. Please retry.",
        ) from last_error
