import asyncio
import hashlib
import uuid

import httpx
import pytest
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints.analysis import get_ai_service
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.alignment import ClientAlignment
from app.models.analysis import RequirementClassification
from app.schemas.analysis import (
    ExtractedRequirementSchema,
    StructuredAnalysisPayload,
)
from app.services.ai_service import AIService
from app.utils.evidence import verify_and_sanitize_analysis

FITNESS_TEXT = (
    "Build a modern website for our fitness studio. We need a homepage, membership plans, "
    "trainer profiles and a contact page. The website should be mobile-friendly. "
    "We will provide the logo, but we need help with the website content. "
    "We want it completed as quickly as possible."
)


@pytest.fixture()
def full_env(tmp_path):
    db_path = tmp_path / "full_outputs.db"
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

    class _MockAI(AIService):
        async def extract_requirements(self, original_request: str) -> StructuredAnalysisPayload:
            payload = StructuredAnalysisPayload(
                project_summary="Fitness studio responsive website.",
                requirements=[
                    ExtractedRequirementSchema(
                        title="Homepage",
                        category="Deliverables",
                        classification=RequirementClassification.CONFIRMED,
                        source_excerpt="We need a homepage,",
                        explanation="Explicitly requested.",
                        priority="HIGH",
                    ),
                    ExtractedRequirementSchema(
                        title="Membership plans",
                        category="Deliverables",
                        classification=RequirementClassification.CONFIRMED,
                        source_excerpt="membership plans,",
                        explanation="Explicitly requested.",
                        priority="HIGH",
                    ),
                    ExtractedRequirementSchema(
                        title="Modern website",
                        category="Design",
                        classification=RequirementClassification.UNCLEAR,
                        source_excerpt="Build a modern website for our fitness studio.",
                        explanation="Subjective aesthetic wording.",
                        priority="LOW",
                    ),
                    ExtractedRequirementSchema(
                        title="Exact deadline",
                        category="Timeline",
                        classification=RequirementClassification.MISSING,
                        source_excerpt=None,
                        explanation="No deadline provided.",
                        priority="HIGH",
                    ),
                    ExtractedRequirementSchema(
                        title="Budget",
                        category="Budget",
                        classification=RequirementClassification.MISSING,
                        source_excerpt=None,
                        explanation="No budget provided.",
                        priority="HIGH",
                    ),
                ],
            )
            return verify_and_sanitize_analysis(original_request, payload)

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_ai_service] = lambda: _MockAI()
    yield session_factory
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


async def _http(method: str, path: str, token: str | None = None, json: dict | None = None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, headers=headers, json=json)


def test_generate_brief_alignment_intelligence_scope_change_and_sow(full_env) -> None:
    session_factory = full_env

    # Register owner and second user
    u1 = asyncio.run(
        _http(
            "POST",
            "/api/v1/auth/register",
            json={"name": "Owner", "email": "owner@studio.io", "password": "Password123!"},
        )
    ).json()
    u2 = asyncio.run(
        _http(
            "POST",
            "/api/v1/auth/register",
            json={"name": "Other", "email": "other@studio.io", "password": "Password123!"},
        )
    ).json()
    t1, t2 = u1["access_token"], u2["access_token"]

    # Create project, submission, and run analysis
    proj = asyncio.run(
        _http("POST", "/api/v1/projects/", token=t1, json={"project_name": "Fitness Studio"})
    ).json()
    project_id = proj["id"]

    sub = asyncio.run(
        _http(
            "POST",
            "/api/v1/submissions/",
            token=t1,
            json={"project_id": project_id, "original_request": FITNESS_TEXT},
        )
    ).json()

    analysis_run = asyncio.run(
        _http("POST", f"/api/v1/submissions/{sub['id']}/analyze", token=t1)
    ).json()
    analysis_id = analysis_run["analysis"]["id"]

    # PART 1, 2, 3: Generate Brief, Checklist, and Prioritized Questions
    gen_res = asyncio.run(
        _http("POST", f"/api/v1/analysis/{analysis_id}/generate-brief", token=t1)
    )
    assert gen_res.status_code == 201
    gen = gen_res.json()
    assert "To be confirmed" in gen["brief"]["timeline"]
    assert "To be confirmed" in gen["brief"]["unresolved_decisions"]
    assert gen["checklist_progress"]["total_items"] == 2
    assert gen["checklist_progress"]["confirmed_items"] == 2
    assert gen["checklist_progress"]["completion_percentage"] == 0.0
    assert len(gen["client_questions"]) == 3
    assert any(q["priority"] == "HIGH" for q in gen["client_questions"])

    # PART 4: Client Alignment Portal
    align_create = asyncio.run(
        _http(
            "POST",
            f"/api/v1/projects/{project_id}/alignment",
            token=t1,
            json={"expires_in_days": 7, "revoke_existing": True},
        )
    )
    assert align_create.status_code == 201
    raw_token = align_create.json()["share_token"]
    align_id = align_create.json()["alignment"]["id"]

    # Verify plaintext token is NOT stored in DB; only SHA-256 hash
    async def _check_hash() -> None:
        async with session_factory() as s:
            row = (
                await s.execute(
                    select(ClientAlignment).where(ClientAlignment.id == uuid.UUID(align_id))
                )
            ).scalar_one()
            assert row.share_token_hash == hashlib.sha256(raw_token.encode()).hexdigest()
            assert row.share_token_hash != raw_token

    asyncio.run(_check_hash())

    # Public client view via token (no auth header)
    pub_view = asyncio.run(_http("GET", f"/api/v1/alignment/{raw_token}"))
    assert pub_view.status_code == 200
    pub_data = pub_view.json()
    assert pub_data["project_name"] == "Fitness Studio"
    assert "not constitute a legally binding agreement" in pub_data["non_binding_notice"]
    assert len(pub_data["confirmed_requirements"]) == 2
    assert len(pub_data["questions"]) == 3

    # Invalid token -> 404
    assert asyncio.run(_http("GET", "/api/v1/alignment/nonexistent-token")).status_code == 404

    # Submit client responses & review
    q_id = pub_data["questions"][0]["id"]
    resp_post = asyncio.run(
        _http(
            "POST",
            f"/api/v1/alignment/{raw_token}/responses",
            json={"responses": [{"question_id": q_id, "response_text": "June 30 target"}]},
        )
    )
    assert resp_post.status_code == 201
    assert len(resp_post.json()) == 1

    submit_res = asyncio.run(
        _http(
            "POST",
            f"/api/v1/alignment/{raw_token}/submit",
            json={"status": "ready_for_review", "notes": "Answered timeline."},
        )
    )
    assert submit_res.status_code == 200
    assert submit_res.json()["status"] == "ready_for_review"
    assert submit_res.json()["version_number"] == 2

    # Owner lists alignments & version history; non-owner gets 403
    assert (
        asyncio.run(_http("GET", f"/api/v1/projects/{project_id}/alignment", token=t2)).status_code
        == 403
    )
    align_list = asyncio.run(_http("GET", f"/api/v1/projects/{project_id}/alignment", token=t1))
    assert align_list.status_code == 200
    assert len(align_list.json()["versions"]) == 2

    # Revoking previous token when creating a new one blocks old token
    align_create_2 = asyncio.run(
        _http(
            "POST",
            f"/api/v1/projects/{project_id}/alignment",
            token=t1,
            json={"expires_in_days": 7, "revoke_existing": True},
        )
    )
    assert align_create_2.status_code == 201
    assert asyncio.run(_http("GET", f"/api/v1/alignment/{raw_token}")).status_code == 403

    # PART 5: Scope Intelligence & Requirement Resolution Sync
    intel = asyncio.run(
        _http("GET", f"/api/v1/projects/{project_id}/scope-intelligence", token=t1)
    )
    assert intel.status_code == 200
    intel_data = intel.json()
    assert intel_data["is_estimate"] is True
    assert "Not a validated statistical prediction" in intel_data["disclaimer"]
    assert intel_data["overall_risk_score"] > 0
    assert len(intel_data["risk_categories"]) >= 4
    assert len(intel_data["recommended_actions"]) >= 1
    assert all(issue.get("requirement_id") is not None for issue in intel_data["identified_issues"])

    # Resolving an UNCLEAR requirement reduces risk score and removes it from identified_issues;
    # reclassifying it to CONFIRMED also updates AnalysisResult counts.
    reqs = asyncio.run(
        _http("GET", f"/api/v1/analysis/{analysis_id}/requirements", token=t1)
    ).json()["items"]
    unclear_req = next(r for r in reqs if r["classification"] == "UNCLEAR")
    patch_res = asyncio.run(
        _http(
            "PATCH",
            f"/api/v1/requirements/{unclear_req['id']}",
            token=t1,
            json={"is_resolved": True},
        )
    )
    assert patch_res.status_code == 200
    intel_after_resolve = asyncio.run(
        _http("GET", f"/api/v1/projects/{project_id}/scope-intelligence", token=t1)
    ).json()
    assert intel_after_resolve["overall_risk_score"] < intel_data["overall_risk_score"]
    assert all(
        issue["requirement_id"] != unclear_req["id"]
        for issue in intel_after_resolve["identified_issues"]
    )

    reclassify_res = asyncio.run(
        _http(
            "PATCH",
            f"/api/v1/requirements/{unclear_req['id']}",
            token=t1,
            json={"classification": "CONFIRMED"},
        )
    )
    assert reclassify_res.status_code == 200
    updated_analysis = asyncio.run(
        _http("GET", f"/api/v1/analysis/{analysis_id}", token=t1)
    ).json()
    assert updated_analysis["unclear_count"] == 0
    assert updated_analysis["confirmed_count"] == 3

    # PART 6: Scope Creep Guardian
    sc_res = asyncio.run(
        _http(
            "POST",
            f"/api/v1/projects/{project_id}/scope-changes/analyze",
            token=t1,
            json={
                "new_request": (
                    "We still need the homepage. Also update the membership plans with an annual toggle. "
                    "Please add Stripe payment checkout and a studio blog."
                )
            },
        )
    )
    assert sc_res.status_code == 200
    sc_data = sc_res.json()
    assert len(sc_data["covered_requirements"]) >= 1
    assert len(sc_data["modified_requirements"]) >= 1
    assert len(sc_data["potentially_out_of_scope"]) >= 1
    assert "does not automatically reject" in sc_data["contractual_notice"]

    # PART 7: Statement of Work Generator
    sow_res = asyncio.run(
        _http("POST", f"/api/v1/projects/{project_id}/sow/generate", token=t1)
    )
    assert sow_res.status_code == 200
    sow_data = sow_res.json()
    assert sow_data["requires_human_review"] is True
    assert "not legal advice" in sow_data["legal_notice"]
    assert "To be confirmed" in sow_data["timeline"]
    assert "To be confirmed" in sow_data["pending_decisions"]
