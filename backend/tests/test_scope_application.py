import asyncio
import io
import uuid
from contextlib import redirect_stdout

import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints.clarification import _public_clarify_limiter
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.alignment import ScopeVersion
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ChecklistItem, ProjectBrief
from app.models.clarification import (
    ApprovedClarification,
    ClarificationApplicationStatus,
    ClarificationAuditAction,
    ClarificationAuditLog,
)
from app.models.project import Project
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission
from app.schemas.clarification import ApplyClarificationRequest
from app.services.clarification_service import ClarificationService


@pytest.fixture()
def scope_env(tmp_path):
    db_path = tmp_path / "scope_application.db"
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


async def _seed_project(session_factory, owner_id: uuid.UUID) -> dict[str, uuid.UUID]:
    async with session_factory() as db:
        project = Project(
            owner_id=owner_id,
            project_name="Scope Application Project",
            description="Phase 5 scope application tests",
        )
        db.add(project)
        await db.flush()

        sub = ContentSubmission(
            project_id=project.id,
            original_request="Build a modern fitness site quickly.",
            character_count=36,
            analysis_status="COMPLETED",
        )
        db.add(sub)
        await db.flush()

        analysis = AnalysisResult(
            submission_id=sub.id,
            total_requirements=2,
            unclear_count=1,
            missing_count=1,
        )
        db.add(analysis)
        await db.flush()

        req_unclear = Requirement(
            analysis_id=analysis.id,
            title="Modern website timeline",
            description="Original unclear timeline wording",
            category="Timeline",
            classification=RequirementClassification.UNCLEAR,
            source_excerpt="quickly",
            explanation="Vague timeline wording.",
            priority="HIGH",
        )
        req_missing = Requirement(
            analysis_id=analysis.id,
            title="Approved budget",
            description="No budget stated",
            category="Budget",
            classification=RequirementClassification.MISSING,
            source_excerpt=None,
            explanation="Budget is absent.",
            priority="HIGH",
        )
        db.add_all([req_unclear, req_missing])
        await db.flush()

        brief = ProjectBrief(
            project_id=project.id,
            analysis_id=analysis.id,
            project_overview="Fitness website",
            timeline="To be confirmed",
            scope_boundaries="Standard MVP scope",
            definition_of_done="All confirmed deliverables signed off.",
        )
        db.add(brief)
        await db.flush()

        checklist_item = ChecklistItem(
            brief_id=brief.id,
            title="Homepage build",
            is_completed=False,
            is_confirmed=True,
        )
        db.add(checklist_item)

        q1 = ClientQuestion(
            analysis_id=analysis.id,
            question="What is the target completion date?",
            reason="Timeline is vague.",
            priority="HIGH",
            related_requirement_id=req_unclear.id,
            is_resolved=False,
        )
        q2 = ClientQuestion(
            analysis_id=analysis.id,
            question="What is the approved project budget?",
            reason="Budget is missing.",
            priority="HIGH",
            related_requirement_id=req_missing.id,
            is_resolved=False,
        )
        db.add_all([q1, q2])
        await db.flush()

        initial_version = ScopeVersion(
            project_id=project.id,
            brief_id=brief.id,
            version_number=1,
            version_snapshot={
                "brief_overview": "Fitness website",
                "timeline": "To be confirmed",
            },
        )
        db.add(initial_version)
        await db.commit()

        return {
            "project_id": project.id,
            "brief_id": brief.id,
            "req_unclear_id": req_unclear.id,
            "req_missing_id": req_missing.id,
            "q1_id": q1.id,
            "q2_id": q2.id,
            "initial_version_id": initial_version.id,
        }


def test_scope_application_lifecycle_and_integrity(scope_env) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            owner_token, owner_id = await _register_and_login(
                client, "Lead Dev", "lead@brieflytics.io"
            )
            other_token, _ = await _register_and_login(
                client, "Intruder", "intruder@brieflytics.io"
            )
            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            other_headers = {"Authorization": f"Bearer {other_token}"}

            ids = await _seed_project(scope_env, owner_id)
            project_id = ids["project_id"]

            # Create & publish form with 4 items (timeline, budget, 2 extra for reject & clarify)
            r_form = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Scope Finalization",
                    "publish_immediately": True,
                    "custom_items": [
                        {
                            "question_id": str(ids["q1_id"]),
                            "requirement_id": str(ids["req_unclear_id"]),
                            "prompt_text": "Target completion date",
                            "field_type": "DATE",
                            "is_required": True,
                            "display_order": 0,
                        },
                        {
                            "question_id": str(ids["q2_id"]),
                            "requirement_id": str(ids["req_missing_id"]),
                            "prompt_text": "Approved budget",
                            "field_type": "BUDGET",
                            "is_required": True,
                            "display_order": 1,
                        },
                        {
                            "prompt_text": "Extra mobile app deliverable?",
                            "field_type": "SHORT_TEXT",
                            "is_required": True,
                            "display_order": 2,
                        },
                        {
                            "prompt_text": "Preferred analytics tool?",
                            "field_type": "SHORT_TEXT",
                            "is_required": True,
                            "display_order": 3,
                        },
                    ],
                },
            )
            assert r_form.status_code == 201, r_form.text
            share_token = r_form.json()["share_token"]
            items = r_form.json()["form"]["items"]

            # Client submits answers
            r_sub = await client.post(
                f"/api/v1/clarify/{share_token}/submit",
                json={
                    "respondent_name": "Client Bob",
                    "answers": [
                        {"form_item_id": items[0]["id"], "response_text": "2027-04-01"},
                        {"form_item_id": items[1]["id"], "response_text": "$15,000"},
                        {"form_item_id": items[2]["id"], "response_text": "Also build iOS app"},
                        {"form_item_id": items[3]["id"], "response_text": "Maybe GA4"},
                    ],
                },
            )
            assert r_sub.status_code == 201, r_sub.text

            r_resps = await client.get(
                f"/api/v1/projects/{project_id}/clarification-responses",
                headers=owner_headers,
            )
            assert r_resps.status_code == 200
            responses = r_resps.json()[0]["responses"]
            resp_by_item = {r["form_item_id"]: r["id"] for r in responses}
            r_date_id = resp_by_item[items[0]["id"]]
            r_budget_id = resp_by_item[items[1]["id"]]
            r_reject_id = resp_by_item[items[2]["id"]]
            r_clarify_id = resp_by_item[items[3]["id"]]

            # 1. Unapproved (PENDING_REVIEW) response cannot be applied -> 409
            assert (
                await client.post(
                    f"/api/v1/clarification-responses/{r_date_id}/apply",
                    headers=owner_headers,
                    json={},
                )
            ).status_code == 409

            # 2. Reject r_reject_id and request clarification on r_clarify_id -> neither can be applied
            assert (
                await client.post(
                    f"/api/v1/clarification-responses/{r_reject_id}/review",
                    headers=owner_headers,
                    json={"action": ClarificationAuditAction.REJECTED.value, "notes": "Out of budget"},
                )
            ).status_code == 200
            assert (
                await client.post(
                    f"/api/v1/clarification-responses/{r_clarify_id}/review",
                    headers=owner_headers,
                    json={"action": ClarificationAuditAction.REQUESTED_CLARIFICATION.value},
                )
            ).status_code == 200

            assert (
                await client.post(
                    f"/api/v1/clarification-responses/{r_reject_id}/apply",
                    headers=owner_headers,
                    json={},
                )
            ).status_code == 409
            assert (
                await client.post(
                    f"/api/v1/clarification-responses/{r_clarify_id}/apply",
                    headers=owner_headers,
                    json={},
                )
            ).status_code == 409

            # 3. Approve r_date_id -> creates ApprovedClarification in PENDING_APPLICATION
            r_app_date = await client.post(
                f"/api/v1/clarification-responses/{r_date_id}/review",
                headers=owner_headers,
                json={"action": ClarificationAuditAction.APPROVED.value, "notes": "Timeline OK"},
            )
            assert r_app_date.status_code == 200

            # Non-owner cannot view approved clarifications, apply, view versions, or traceability
            assert (
                await client.get(
                    f"/api/v1/projects/{project_id}/approved-clarifications",
                    headers=other_headers,
                )
            ).status_code == 403
            assert (
                await client.post(
                    f"/api/v1/clarification-responses/{r_date_id}/apply",
                    headers=other_headers,
                    json={},
                )
            ).status_code == 403
            assert (
                await client.get(
                    f"/api/v1/projects/{project_id}/scope-versions",
                    headers=other_headers,
                )
            ).status_code == 403
            assert (
                await client.get(
                    f"/api/v1/projects/{project_id}/clarification-traceability",
                    headers=other_headers,
                )
            ).status_code == 403

            # Owner lists pending approved clarifications
            r_pending_list = await client.get(
                f"/api/v1/projects/{project_id}/approved-clarifications?application_status=PENDING_APPLICATION",
                headers=owner_headers,
            )
            assert r_pending_list.status_code == 200
            assert len(r_pending_list.json()) == 1
            assert (
                r_pending_list.json()[0]["application_status"]
                == ClarificationApplicationStatus.PENDING_APPLICATION.value
            )

            # 4. Apply approved r_date_id -> updates brief.timeline, creates ScopeVersion v2, leaves v1 & Requirement untouched
            r_apply = await client.post(
                f"/api/v1/clarification-responses/{r_date_id}/apply",
                headers=owner_headers,
                json={"notes": "Applied target launch date"},
            )
            assert r_apply.status_code == 200, r_apply.text
            apply_data = r_apply.json()
            assert apply_data["updated_brief_section"] == "timeline"
            assert apply_data["scope_version"]["version_number"] == 2
            assert (
                apply_data["approved_clarification"]["application_status"]
                == ClarificationApplicationStatus.APPLIED.value
            )

            # 5. Duplicate application is prevented -> 409
            r_dup_apply = await client.post(
                f"/api/v1/clarification-responses/{r_date_id}/apply",
                headers=owner_headers,
                json={},
            )
            assert r_dup_apply.status_code == 409

            # 6. Approve and apply r_budget_id as scope change -> creates ScopeVersion v3
            assert (
                await client.post(
                    f"/api/v1/clarification-responses/{r_budget_id}/review",
                    headers=owner_headers,
                    json={"action": ClarificationAuditAction.APPROVED.value},
                )
            ).status_code == 200
            r_apply_budget = await client.post(
                f"/api/v1/clarification-responses/{r_budget_id}/apply",
                headers=owner_headers,
                json={"mark_as_scope_change": True, "notes": "Budget confirmed as scope update"},
            )
            assert r_apply_budget.status_code == 200, r_apply_budget.text
            assert r_apply_budget.json()["is_scope_change"] is True
            assert r_apply_budget.json()["scope_version"]["version_number"] == 3

            # Verify DB integrity: original Requirement text, source_excerpt, classification UNCHANGED; v1 UNCHANGED
            async with scope_env() as db:
                req_u = (
                    await db.execute(
                        select(Requirement).where(Requirement.id == ids["req_unclear_id"])
                    )
                ).scalar_one()
                assert req_u.title == "Modern website timeline"
                assert req_u.description == "Original unclear timeline wording"
                assert req_u.source_excerpt == "quickly"
                assert req_u.classification == RequirementClassification.UNCLEAR
                assert req_u.is_resolved is True

                req_m = (
                    await db.execute(
                        select(Requirement).where(Requirement.id == ids["req_missing_id"])
                    )
                ).scalar_one()
                assert req_m.classification == RequirementClassification.MISSING
                assert req_m.source_excerpt is None
                assert req_m.is_resolved is True

                v1 = (
                    await db.execute(
                        select(ScopeVersion).where(
                            ScopeVersion.id == ids["initial_version_id"]
                        )
                    )
                ).scalar_one()
                assert v1.version_number == 1
                assert v1.version_snapshot == {
                    "brief_overview": "Fitness website",
                    "timeline": "To be confirmed",
                }

                brief = (
                    await db.execute(
                        select(ProjectBrief).where(ProjectBrief.id == ids["brief_id"])
                    )
                ).scalar_one()
                assert "2027-04-01" in brief.timeline
                assert "[Scope Change Flagged" in brief.scope_boundaries
                assert "$15,000" in brief.scope_boundaries

            # Verify scope-versions, traceability, and audit endpoints
            r_versions = await client.get(
                f"/api/v1/projects/{project_id}/scope-versions",
                headers=owner_headers,
            )
            assert r_versions.status_code == 200
            assert [v["version_number"] for v in r_versions.json()] == [3, 2, 1]

            r_trace = await client.get(
                f"/api/v1/projects/{project_id}/clarification-traceability",
                headers=owner_headers,
            )
            assert r_trace.status_code == 200
            assert len(r_trace.json()) == 2
            excerpts = {t["original_source_excerpt"] for t in r_trace.json()}
            assert "quickly" in excerpts

            r_audit = await client.get(
                f"/api/v1/projects/{project_id}/clarification-audit",
                headers=owner_headers,
            )
            assert r_audit.status_code == 200
            actions = [a["action"] for a in r_audit.json()]
            assert actions.count(ClarificationAuditAction.SCOPE_APPLIED.value) == 2

    asyncio.run(_run())


def test_transaction_rollback_on_failure(scope_env, monkeypatch) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            owner_token, owner_id = await _register_and_login(
                client, "Rollback Dev", "rollback@brieflytics.io"
            )
            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            ids = await _seed_project(scope_env, owner_id)
            project_id = ids["project_id"]

            r_form = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Rollback Form",
                    "publish_immediately": True,
                    "custom_items": [
                        {
                            "question_id": str(ids["q1_id"]),
                            "requirement_id": str(ids["req_unclear_id"]),
                            "prompt_text": "Launch date",
                            "field_type": "DATE",
                            "is_required": True,
                        }
                    ],
                },
            )
            assert r_form.status_code == 201
            tok = r_form.json()["share_token"]
            item_id = r_form.json()["form"]["items"][0]["id"]

            await client.post(
                f"/api/v1/clarify/{tok}/submit",
                json={"answers": [{"form_item_id": item_id, "response_text": "2027-05-01"}]},
            )
            resps = (
                await client.get(
                    f"/api/v1/projects/{project_id}/clarification-responses",
                    headers=owner_headers,
                )
            ).json()
            resp_id = uuid.UUID(resps[0]["responses"][0]["id"])

            await client.post(
                f"/api/v1/clarification-responses/{resp_id}/review",
                headers=owner_headers,
                json={"action": ClarificationAuditAction.APPROVED.value},
            )

        # Force an unexpected error right after brief/requirement mutation inside service
        async with scope_env() as db:
            svc = ClarificationService(db)

            async def _boom(*_args, **_kwargs):
                raise RuntimeError("Simulated DB failure before commit")

            monkeypatch.setattr(db, "commit", _boom)
            with pytest.raises(RuntimeError, match="Simulated DB failure"):
                await svc.apply_approved_clarification(
                    resp_id, owner_id, ApplyClarificationRequest()
                )

        # Confirm rollback left brief, requirement, approved_clarification, and scope_versions untouched
        async with scope_env() as db:
            brief = (
                await db.execute(
                    select(ProjectBrief).where(ProjectBrief.id == ids["brief_id"])
                )
            ).scalar_one()
            assert brief.timeline == "To be confirmed"

            req_u = (
                await db.execute(
                    select(Requirement).where(Requirement.id == ids["req_unclear_id"])
                )
            ).scalar_one()
            assert req_u.is_resolved is False

            app_row = (
                await db.execute(
                    select(ApprovedClarification).where(
                        ApprovedClarification.response_id == resp_id
                    )
                )
            ).scalar_one()
            assert (
                app_row.application_status
                == ClarificationApplicationStatus.PENDING_APPLICATION
            )

            ver_count = len(
                (
                    await db.execute(
                        select(ScopeVersion).where(ScopeVersion.project_id == project_id)
                    )
                )
                .scalars()
                .all()
            )
            assert ver_count == 1

    asyncio.run(_run())


def test_concurrent_scope_version_creation_unique(scope_env) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            owner_token, owner_id = await _register_and_login(
                client, "Concurrent Dev", "concurrent@brieflytics.io"
            )
            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            ids = await _seed_project(scope_env, owner_id)
            project_id = ids["project_id"]

            r_form = await client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=owner_headers,
                json={
                    "title": "Concurrent Form",
                    "publish_immediately": True,
                    "custom_items": [
                        {
                            "prompt_text": "Target date",
                            "field_type": "DATE",
                            "is_required": True,
                        },
                        {
                            "prompt_text": "Target budget",
                            "field_type": "BUDGET",
                            "is_required": True,
                        },
                    ],
                },
            )
            assert r_form.status_code == 201
            tok = r_form.json()["share_token"]
            items = r_form.json()["form"]["items"]

            await client.post(
                f"/api/v1/clarify/{tok}/submit",
                json={
                    "answers": [
                        {"form_item_id": items[0]["id"], "response_text": "2027-06-01"},
                        {"form_item_id": items[1]["id"], "response_text": "$20,000"},
                    ]
                },
            )
            resps = (
                await client.get(
                    f"/api/v1/projects/{project_id}/clarification-responses",
                    headers=owner_headers,
                )
            ).json()[0]["responses"]

            for r in resps:
                await client.post(
                    f"/api/v1/clarification-responses/{r['id']}/review",
                    headers=owner_headers,
                    json={"action": ClarificationAuditAction.APPROVED.value},
                )

            # Apply both concurrently using separate DB sessions
            async def _apply_one(rid: uuid.UUID) -> int:
                async with scope_env() as s:
                    svc = ClarificationService(s)
                    res = await svc.apply_approved_clarification(
                        rid, owner_id, ApplyClarificationRequest()
                    )
                    return res.scope_version.version_number

            v_nums = await asyncio.gather(
                _apply_one(uuid.UUID(resps[0]["id"])),
                _apply_one(uuid.UUID(resps[1]["id"])),
            )
            assert sorted(v_nums) == [2, 3]

    asyncio.run(_run())


def test_alembic_0003_postgresql_sql_upgrade_and_downgrade() -> None:
    alembic_cfg = Config("backend/alembic.ini")
    alembic_cfg.set_main_option("script_location", "backend/alembic")
    alembic_cfg.set_main_option(
        "sqlalchemy.url", "postgresql+asyncpg://user:pass@localhost:5432/briefready"
    )

    up_buf = io.StringIO()
    with redirect_stdout(up_buf):
        command.upgrade(alembic_cfg, "0003_approved_clarifications", sql=True)
    up_sql = up_buf.getvalue()
    assert "CREATE TABLE approved_clarifications" in up_sql
    assert "uq_scope_versions_project_version" in up_sql

    down_buf = io.StringIO()
    with redirect_stdout(down_buf):
        command.downgrade(
            alembic_cfg,
            "0003_approved_clarifications:0002_smart_clarify",
            sql=True,
        )
    down_sql = down_buf.getvalue()
    assert "DROP TABLE approved_clarifications" in down_sql
