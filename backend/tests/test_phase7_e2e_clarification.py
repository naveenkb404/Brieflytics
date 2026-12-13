import asyncio
import uuid

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints.analysis import get_ai_service
from app.api.v1.endpoints.clarification import _public_clarify_limiter
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.analysis import RequirementClassification
from app.schemas.analysis import ExtractedRequirementSchema, StructuredAnalysisPayload
from app.services.ai_service import AIService

SAMPLE_REQUEST = (
    "Build a modern website for our fitness studio. We need a homepage and membership plans. "
    "We want it completed as quickly as possible."
)


@pytest.fixture()
def phase7_env(tmp_path):
    db_path = tmp_path / "phase7_e2e.db"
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

    class _StubLLM(AIService):
        async def extract_requirements(
            self, original_request: str
        ) -> StructuredAnalysisPayload:
            return StructuredAnalysisPayload(
                project_summary="Fitness studio website with membership plans.",
                requirements=[
                    ExtractedRequirementSchema(
                        title="Homepage",
                        category="Deliverables",
                        classification=RequirementClassification.CONFIRMED,
                        source_excerpt="We need a homepage",
                        explanation="Explicitly requested.",
                        priority="HIGH",
                    ),
                    ExtractedRequirementSchema(
                        title="Target completion date",
                        category="Timeline",
                        classification=RequirementClassification.UNCLEAR,
                        source_excerpt="as quickly as possible",
                        explanation="Timeline is vague.",
                        priority="HIGH",
                    ),
                    ExtractedRequirementSchema(
                        title="Approved budget",
                        category="Budget",
                        classification=RequirementClassification.MISSING,
                        source_excerpt=None,
                        explanation="Budget not stated.",
                        priority="HIGH",
                    ),
                ],
                missing_information=["Approved budget"],
                ambiguities=[],
            )

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_ai_service] = lambda: _StubLLM()
    _public_clarify_limiter.reset()

    yield session_factory

    app.dependency_overrides.clear()
    _public_clarify_limiter.reset()
    asyncio.run(engine.dispose())


def test_phase7_complete_cookie_auth_workflow_and_security(phase7_env) -> None:
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        origin_headers = {"Origin": "http://localhost:5173"}

        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as dev_client, httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as other_client, httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as public_client:
            # 1. Register & sign in via HttpOnly cookies (no Bearer token header used)
            r_reg = await dev_client.post(
                "/api/v1/auth/register",
                headers=origin_headers,
                json={
                    "name": "Phase7 Dev",
                    "email": "phase7dev@brieflytics.io",
                    "password": "StrongPassword123!",
                },
            )
            assert r_reg.status_code == 201, r_reg.text
            assert "briefready_access_token" in dev_client.cookies

            r_me = await dev_client.get("/api/v1/auth/me")
            assert r_me.status_code == 200, r_me.text
            assert r_me.json()["email"] == "phase7dev@brieflytics.io"

            # Register a second user for ownership isolation checks
            r_other = await other_client.post(
                "/api/v1/auth/register",
                headers=origin_headers,
                json={
                    "name": "Other User",
                    "email": "other7@brieflytics.io",
                    "password": "StrongPassword123!",
                },
            )
            assert r_other.status_code == 201

            # 2. Create project, submit request, run analysis, generate brief (real services)
            r_proj = await dev_client.post(
                "/api/v1/projects/",
                headers=origin_headers,
                json={"project_name": "Phase 7 Studio", "description": "E2E"},
            )
            assert r_proj.status_code == 201
            project_id = r_proj.json()["id"]

            # CSRF check: cookie-authenticated POST without Origin/Referer must be blocked (403)
            r_csrf = await dev_client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                json={"title": "Should Fail CSRF"},
            )
            assert r_csrf.status_code == 403

            r_sub = await dev_client.post(
                "/api/v1/submissions/",
                headers=origin_headers,
                json={"project_id": project_id, "original_request": SAMPLE_REQUEST},
            )
            assert r_sub.status_code == 201
            submission_id = r_sub.json()["id"]

            r_analyze = await dev_client.post(
                f"/api/v1/submissions/{submission_id}/analyze",
                headers=origin_headers,
            )
            assert r_analyze.status_code == 200
            r_analysis_get = await dev_client.get(
                f"/api/v1/submissions/{submission_id}/analysis"
            )
            assert r_analysis_get.status_code == 200
            analysis_id = r_analysis_get.json()["id"]

            r_gen_brief = await dev_client.post(
                f"/api/v1/analysis/{analysis_id}/generate-brief",
                headers=origin_headers,
            )
            assert r_gen_brief.status_code == 201

            # Verify unauthenticated requests to developer endpoints return 401
            assert (
                await public_client.get(
                    f"/api/v1/projects/{project_id}/clarification-forms"
                )
            ).status_code == 401
            assert (
                await public_client.get(
                    f"/api/v1/projects/{project_id}/approved-clarifications"
                )
            ).status_code == 401
            assert (
                await public_client.get(
                    f"/api/v1/projects/{project_id}/scope-versions"
                )
            ).status_code == 401
            assert (
                await public_client.get(
                    f"/api/v1/projects/{project_id}/clarification-traceability"
                )
            ).status_code == 401

            # 3-6. Create clarification form as DRAFT, then publish
            r_reqs = await dev_client.get(
                f"/api/v1/analysis/{analysis_id}/requirements"
            )
            req_timeline = next(
                r
                for r in r_reqs.json()["items"]
                if r["title"] == "Target completion date"
            )
            r_qs = await dev_client.get(f"/api/v1/analysis/{analysis_id}/questions")
            q_first = r_qs.json()["items"][0]

            r_draft = await dev_client.post(
                f"/api/v1/projects/{project_id}/clarification-forms",
                headers=origin_headers,
                json={
                    "title": "Client Clarification Form",
                    "publish_immediately": False,
                    "custom_items": [
                        {
                            "question_id": q_first["id"],
                            "requirement_id": req_timeline["id"],
                            "prompt_text": "Target completion date",
                            "field_type": "DATE",
                            "is_required": True,
                            "display_order": 0,
                        },
                        {
                            "prompt_text": "Preferred tone of voice",
                            "field_type": "SHORT_TEXT",
                            "is_required": True,
                            "display_order": 1,
                        },
                        {
                            "prompt_text": "Unapproved extra feature",
                            "field_type": "SHORT_TEXT",
                            "is_required": True,
                            "display_order": 2,
                        },
                    ],
                },
            )
            assert r_draft.status_code == 201, r_draft.text
            share_token = r_draft.json()["share_token"]
            form_id = r_draft.json()["form"]["id"]
            assert r_draft.json()["form"]["status"] == "DRAFT"

            # Draft form cannot be opened publicly
            assert (
                await public_client.get(f"/api/v1/clarify/{share_token}")
            ).status_code == 403

            r_pub = await dev_client.post(
                f"/api/v1/clarification-forms/{form_id}/publish",
                headers=origin_headers,
            )
            assert r_pub.status_code == 200
            assert r_pub.json()["status"] == "PUBLISHED"

            # 7-8. Public client opens /clarify/{token} without cookies and submits answers
            r_pub_get = await public_client.get(f"/api/v1/clarify/{share_token}")
            assert r_pub_get.status_code == 200
            pub_json = r_pub_get.json()
            assert "owner_id" not in pub_json
            assert "share_token_hash" not in str(pub_json)
            pub_items = pub_json["items"]

            r_pub_submit = await public_client.post(
                f"/api/v1/clarify/{share_token}/submit",
                json={
                    "respondent_name": "Studio Owner",
                    "respondent_email": "studio@example.com",
                    "answers": [
                        {"form_item_id": pub_items[0]["id"], "response_text": "2027-09-01"},
                        {"form_item_id": pub_items[1]["id"], "response_text": "Energetic and welcoming"},
                        {"form_item_id": pub_items[2]["id"], "response_text": "Build native smartwatch app"},
                    ],
                },
            )
            assert r_pub_submit.status_code == 201, r_pub_submit.text

            # Public submission must NOT change brief timeline yet
            brief_before = (
                await dev_client.get(f"/api/v1/projects/{project_id}/brief")
            ).json()
            assert "2027-09-01" not in (brief_before.get("timeline") or "")

            # 9-11. Developer reviews responses: approves 2, rejects 1
            r_resps = await dev_client.get(
                f"/api/v1/projects/{project_id}/clarification-responses"
            )
            assert r_resps.status_code == 200
            resps = r_resps.json()[0]["responses"]
            by_item = {r["form_item_id"]: r["id"] for r in resps}
            resp_date = by_item[pub_items[0]["id"]]
            resp_supp = by_item[pub_items[1]["id"]]
            resp_rej = by_item[pub_items[2]["id"]]

            for rid in (resp_date, resp_supp):
                assert (
                    await dev_client.post(
                        f"/api/v1/clarification-responses/{rid}/review",
                        headers=origin_headers,
                        json={"action": "APPROVED", "notes": "Verified with client."},
                    )
                ).status_code == 200

            assert (
                await dev_client.post(
                    f"/api/v1/clarification-responses/{resp_rej}/review",
                    headers=origin_headers,
                    json={"action": "REJECTED", "notes": "Out of scope."},
                )
            ).status_code == 200

            # Non-owner gets 403
            assert (
                await other_client.get(
                    f"/api/v1/projects/{project_id}/approved-clarifications"
                )
            ).status_code == 403

            r_pending = await dev_client.get(
                f"/api/v1/projects/{project_id}/approved-clarifications?application_status=PENDING_APPLICATION"
            )
            assert r_pending.status_code == 200
            assert len(r_pending.json()) == 2

            # 12-15. Apply timeline clarification (v2) and supplementary clarification (v3)
            r_apply_1 = await dev_client.post(
                f"/api/v1/clarification-responses/{resp_date}/apply",
                headers=origin_headers,
                json={"notes": "Apply launch date"},
            )
            assert r_apply_1.status_code == 200
            assert r_apply_1.json()["scope_version"]["version_number"] == 2

            r_apply_2 = await dev_client.post(
                f"/api/v1/clarification-responses/{resp_supp}/apply",
                headers=origin_headers,
                json={"target_section": "supplementary_clarification"},
            )
            assert r_apply_2.status_code == 200
            assert r_apply_2.json()["updated_brief_section"] == "approved_clarifications_only"
            assert r_apply_2.json()["scope_version"]["version_number"] == 3

            # Brief reflects supported timeline update and NOT rejected answer
            brief_after = (
                await dev_client.get(f"/api/v1/projects/{project_id}/brief")
            ).json()
            assert "2027-09-01" in brief_after["timeline"]
            assert "smartwatch" not in str(brief_after).lower()

            # 16-17. Historical ScopeVersions intact & Traceability complete
            r_versions = await dev_client.get(
                f"/api/v1/projects/{project_id}/scope-versions"
            )
            assert r_versions.status_code == 200
            versions = r_versions.json()
            assert [v["version_number"] for v in versions] == [3, 2, 1]
            v1 = next(v for v in versions if v["version_number"] == 1)
            assert v1["version_snapshot"]["source"] == "brief_generation"

            r_trace = await dev_client.get(
                f"/api/v1/projects/{project_id}/clarification-traceability"
            )
            assert r_trace.status_code == 200
            assert len(r_trace.json()) == 2
            assert any(
                t["original_source_excerpt"] == "as quickly as possible"
                and t["scope_version_number"] == 2
                for t in r_trace.json()
            )

    asyncio.run(_run())
