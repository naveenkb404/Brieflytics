import asyncio
import hashlib
import secrets
import uuid

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints.clarification import _public_clarify_limiter
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.alignment import ClientAlignment, ScopeVersion
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ChecklistItem, ProjectBrief
from app.models.clarification import (
    ApprovedClarification,
    ClarificationApplicationStatus,
    ClarificationAuditAction,
)
from app.models.project import Project
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission
from app.schemas.clarification import ApplyClarificationRequest
from app.schemas.outputs import AlignmentSubmitRequest
from app.services.alignment_service import AlignmentService
from app.services.clarification_service import ClarificationService
from app.services.scope_version_service import ScopeVersionService


@pytest.fixture()
def hardening_env(tmp_path):
    db_path = tmp_path / "hardening.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_fks(dbapi_conn, _conn_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    session_factory = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False
    )

    async def _init() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init())

    async def _override_db():
        async with session_factory() as s:
            yield s

    app.dependency_overrides[get_db] = _override_db
    _public_clarify_limiter.reset()

    yield session_factory

    app.dependency_overrides.clear()
    _public_clarify_limiter.reset()
    asyncio.run(engine.dispose())


async def _register_and_login(
    client: httpx.AsyncClient, name: str, email: str, password: str = "StrongPass123!"
) -> tuple[str, uuid.UUID]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert reg.status_code == 201, reg.text
    client.cookies.clear()
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    client.cookies.clear()
    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200, me.text
    return token, uuid.UUID(me.json()["id"])


async def _seed_project_with_alignment(
    session_factory, owner_id: uuid.UUID
) -> dict[str, object]:
    raw_align_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_align_token.encode("utf-8")).hexdigest()

    async with session_factory() as db:
        project = Project(
            owner_id=owner_id,
            project_name="Unified Versioning Project",
            description="Cross-workflow versioning test",
        )
        db.add(project)
        await db.flush()

        sub = ContentSubmission(
            project_id=project.id,
            original_request="Build a web portal with clear delivery.",
            character_count=41,
            analysis_status="COMPLETED",
        )
        db.add(sub)
        await db.flush()

        analysis = AnalysisResult(
            submission_id=sub.id,
            total_requirements=1,
            unclear_count=1,
        )
        db.add(analysis)
        await db.flush()

        req = Requirement(
            analysis_id=analysis.id,
            title="Delivery timeline",
            description="Unclear delivery phrasing",
            category="Timeline",
            classification=RequirementClassification.UNCLEAR,
            source_excerpt="clear delivery",
            explanation="Needs exact target date.",
            priority="HIGH",
        )
        db.add(req)
        await db.flush()

        brief = ProjectBrief(
            project_id=project.id,
            analysis_id=analysis.id,
            project_overview="Web portal",
            deliverables="- Portal homepage",
            timeline="To be confirmed",
            definition_of_done="All confirmed deliverables signed off.",
        )
        db.add(brief)
        await db.flush()

        checklist_item = ChecklistItem(
            brief_id=brief.id,
            title="Portal homepage",
            is_completed=False,
            is_confirmed=True,
        )
        db.add(checklist_item)

        q1 = ClientQuestion(
            analysis_id=analysis.id,
            question="What is the target launch date?",
            reason="Timeline unclear",
            priority="HIGH",
            related_requirement_id=req.id,
            is_resolved=False,
        )
        db.add(q1)

        alignment = ClientAlignment(
            project_id=project.id,
            brief_id=brief.id,
            share_token_hash=token_hash,
            status="awaiting_clarification",
            version_number=1,
        )
        db.add(alignment)

        v1 = ScopeVersion(
            project_id=project.id,
            brief_id=brief.id,
            version_number=1,
            version_snapshot={"source": "initial_baseline", "timeline": "To be confirmed"},
        )
        db.add(v1)
        await db.commit()

        return {
            "project_id": project.id,
            "brief_id": brief.id,
            "req_id": req.id,
            "q1_id": q1.id,
            "checklist_id": checklist_item.id,
            "v1_id": v1.id,
            "align_token": raw_align_token,
        }


def test_unified_sequence_across_legacy_alignment_and_clarifications(hardening_env) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            owner_token, owner_id = await _register_and_login(
                client, "Version Lead", "vlead@brieflytics.io"
            )
            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            seeded = await _seed_project_with_alignment(hardening_env, owner_id)
            project_id = seeded["project_id"]
            align_token = seeded["align_token"]

            # Step 1: Legacy alignment review creates v2 (previous_version_id -> v1)
            r_leg_1 = await client.post(
                f"/api/v1/alignment/{align_token}/submit",
                json={"status": "ready_for_review", "notes": "Legacy review #1"},
            )
            assert r_leg_1.status_code == 200, r_leg_1.text
            assert r_leg_1.json()["version_number"] == 2

            # Step 2: Create clarification form, submit, approve, and apply -> creates v3 (previous_version_id -> v2)
            r_form = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Clarification Form",
                    "publish_immediately": True,
                    "custom_items": [
                        {
                            "question_id": str(seeded["q1_id"]),
                            "requirement_id": str(seeded["req_id"]),
                            "prompt_text": "Target launch date",
                            "field_type": "DATE",
                            "is_required": True,
                        },
                        {
                            "prompt_text": "General background note",
                            "field_type": "SHORT_TEXT",
                            "is_required": True,
                        },
                    ],
                },
            )
            assert r_form.status_code == 201
            form_tok = r_form.json()["share_token"]
            items = r_form.json()["form"]["items"]

            await client.post(
                f"/api/v1/clarify/{form_tok}/submit",
                json={
                    "answers": [
                        {"form_item_id": items[0]["id"], "response_text": "2027-07-15"},
                        {"form_item_id": items[1]["id"], "response_text": "Keep brand tone warm"},
                    ]
                },
            )
            resps = (
                await client.get(
                    f"/api/v1/projects/{project_id}/clarification-responses",
                    headers=owner_headers,
                )
            ).json()[0]["responses"]
            resp_by_item = {r["form_item_id"]: r["id"] for r in resps}
            r_date_id = resp_by_item[items[0]["id"]]
            r_supp_id = resp_by_item[items[1]["id"]]

            for rid in (r_date_id, r_supp_id):
                await client.post(
                    f"/api/v1/clarification-responses/{rid}/review",
                    headers=owner_headers,
                    json={"action": ClarificationAuditAction.APPROVED.value},
                )

            r_apply_1 = await client.post(
                f"/api/v1/clarification-responses/{r_date_id}/apply",
                headers=owner_headers,
                json={"notes": "Applied date"},
            )
            assert r_apply_1.status_code == 200, r_apply_1.text
            assert r_apply_1.json()["scope_version"]["version_number"] == 3

            # Step 3: Legacy alignment review AFTER clarification application -> creates v4 (no collision!)
            r_leg_2 = await client.post(
                f"/api/v1/alignment/{align_token}/submit",
                json={"status": "agreed", "notes": "Final legacy sign-off"},
            )
            assert r_leg_2.status_code == 200, r_leg_2.text
            assert r_leg_2.json()["version_number"] == 4

            # Step 4: Supplementary clarification recorded without fabricating brief/checklist changes -> v5
            r_apply_supp = await client.post(
                f"/api/v1/clarification-responses/{r_supp_id}/apply",
                headers=owner_headers,
                json={"target_section": "supplementary_clarification"},
            )
            assert r_apply_supp.status_code == 200, r_apply_supp.text
            assert r_apply_supp.json()["updated_brief_section"] == "approved_clarifications_only"
            assert r_apply_supp.json()["scope_version"]["version_number"] == 5

            # Verify continuous version chain v1 -> v2 -> v3 -> v4 -> v5 & unchanged checklist/v1
            async with hardening_env() as db:
                versions = (
                    (
                        await db.execute(
                            select(ScopeVersion)
                            .where(ScopeVersion.project_id == project_id)
                            .order_by(ScopeVersion.version_number.asc())
                        )
                    )
                    .scalars()
                    .all()
                )
                assert [v.version_number for v in versions] == [1, 2, 3, 4, 5]
                for idx in range(1, len(versions)):
                    assert versions[idx].previous_version_id == versions[idx - 1].id

                # Historical v1 snapshot untouched
                assert versions[0].version_snapshot == {
                    "source": "initial_baseline",
                    "timeline": "To be confirmed",
                }
                # Existing checklist item untouched & no deliverables auto-created
                checklist = (
                    (
                        await db.execute(
                            select(ChecklistItem).where(
                                ChecklistItem.brief_id == seeded["brief_id"]
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                assert len(checklist) == 1
                assert checklist[0].title == "Portal homepage"

    asyncio.run(_run())


def test_concurrent_cross_workflow_and_duplicate_apply(hardening_env) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            owner_token, owner_id = await _register_and_login(
                client, "Race Dev", "race@brieflytics.io"
            )
            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            seeded = await _seed_project_with_alignment(hardening_env, owner_id)
            project_id = seeded["project_id"]
            align_token = seeded["align_token"]

            r_form = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Race Form",
                    "publish_immediately": True,
                    "custom_items": [
                        {
                            "prompt_text": "Target date",
                            "field_type": "DATE",
                            "is_required": True,
                        }
                    ],
                },
            )
            assert r_form.status_code == 201
            form_tok = r_form.json()["share_token"]
            item_id = r_form.json()["form"]["items"][0]["id"]

            await client.post(
                f"/api/v1/clarify/{form_tok}/submit",
                json={"answers": [{"form_item_id": item_id, "response_text": "2027-08-01"}]},
            )
            resp_id = uuid.UUID(
                (
                    await client.get(
                        f"/api/v1/projects/{project_id}/clarification-responses",
                        headers=owner_headers,
                    )
                ).json()[0]["responses"][0]["id"]
            )
            await client.post(
                f"/api/v1/clarification-responses/{resp_id}/review",
                headers=owner_headers,
                json={"action": ClarificationAuditAction.APPROVED.value},
            )

            # 1. Concurrent cross-workflow: legacy alignment review vs clarification apply
            async def _run_legacy():
                async with hardening_env() as s:
                    return await AlignmentService(s).submit_alignment_review(
                        align_token, AlignmentSubmitRequest(status="ready_for_review", notes="concurrent")
                    )

            async def _run_clarify():
                async with hardening_env() as s:
                    return await ClarificationService(s).apply_approved_clarification(
                        resp_id, owner_id, ApplyClarificationRequest()
                    )

            leg_res, clar_res = await asyncio.gather(_run_legacy(), _run_clarify())
            assert sorted([leg_res.version_number, clar_res.scope_version.version_number]) == [2, 3]

            # 2. Concurrent duplicate apply on another approved item -> exactly 1 succeeds, 1 raises 409
            r_form2 = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Dup Race Form",
                    "publish_immediately": True,
                    "custom_items": [
                        {
                            "prompt_text": "Target budget",
                            "field_type": "BUDGET",
                            "is_required": True,
                        }
                    ],
                },
            )
            tok2 = r_form2.json()["share_token"]
            item2_id = r_form2.json()["form"]["items"][0]["id"]
            await client.post(
                f"/api/v1/clarify/{tok2}/submit",
                json={"answers": [{"form_item_id": item2_id, "response_text": "$25,000"}]},
            )
            all_subs = (
                await client.get(
                    f"/api/v1/projects/{project_id}/clarification-responses",
                    headers=owner_headers,
                )
            ).json()
            resp2_id = uuid.UUID(all_subs[0]["responses"][0]["id"])
            await client.post(
                f"/api/v1/clarification-responses/{resp2_id}/review",
                headers=owner_headers,
                json={"action": ClarificationAuditAction.APPROVED.value},
            )

            async def _apply_dup():
                async with hardening_env() as s:
                    return await ClarificationService(s).apply_approved_clarification(
                        resp2_id, owner_id, ApplyClarificationRequest()
                    )

            results = await asyncio.gather(_apply_dup(), _apply_dup(), return_exceptions=True)
            successes = [r for r in results if not isinstance(r, Exception)]
            conflicts = [r for r in results if isinstance(r, HTTPException) and r.status_code == 409]
            assert len(successes) == 1
            assert len(conflicts) == 1

    asyncio.run(_run())


def test_non_version_integrity_error_is_not_masked(hardening_env) -> None:
    async def _run() -> None:
        async with hardening_env() as db:
            svc = ScopeVersionService(db)

            async def _bad_fk(_attempt: int) -> None:
                # Non-version IntegrityError (missing project FK) must NOT be retried/masked as 409
                raise IntegrityError(
                    "INSERT INTO scope_versions ...",
                    {},
                    Exception("FOREIGN KEY constraint failed"),
                )

            with pytest.raises(IntegrityError):
                await svc.run_with_version_retry(_bad_fk)

    asyncio.run(_run())
