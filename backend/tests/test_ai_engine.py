import asyncio
import json

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints.analysis import get_ai_service
from app.core.config import settings
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.analysis import RequirementClassification
from app.schemas.analysis import (
    ExtractedRequirementSchema,
    StructuredAnalysisPayload,
)
from app.services.ai_service import AIService, AIServiceError
from app.utils.evidence import (
    detect_vague_expressions,
    verify_and_sanitize_analysis,
    verify_source_excerpt,
)

FITNESS_TEXT = (
    "Build a modern website for our fitness studio. We need a homepage, membership plans, "
    "trainer profiles and a contact page. The website should be mobile-friendly. "
    "We will provide the logo, but we need help with the website content. "
    "We want it completed as quickly as possible."
)


def test_evidence_matching_and_fabricated_quote_rejection() -> None:
    match = verify_source_excerpt(FITNESS_TEXT, "We need a homepage, membership plans")
    assert match.matched is True
    assert match.verbatim_excerpt == "We need a homepage, membership plans"
    assert match.start_offset is not None and match.end_offset is not None

    fabricated = verify_source_excerpt(FITNESS_TEXT, "Budget is $15,000 fixed price")
    assert fabricated.matched is False
    assert fabricated.verbatim_excerpt is None


def test_ambiguity_detection_rules() -> None:
    sample = (
        "We need a modern, simple, user-friendly, professional, high quality portal "
        "delivered quickly or ASAP."
    )
    ambiguities = detect_vague_expressions(sample)
    phrases = {a.phrase.lower() for a in ambiguities}
    assert {"modern", "simple", "user-friendly", "professional", "high quality", "quickly", "asap"}.issubset(
        phrases
    )


def test_structured_output_sanitization_enforces_responsible_ai() -> None:
    raw_payload = StructuredAnalysisPayload(
        project_summary="Fitness studio website.",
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
                title="Fabricated Guarantee",
                category="Features",
                classification=RequirementClassification.CONFIRMED,
                source_excerpt="Client promised 99.99% SLA",
                explanation="Unsupported claim.",
                priority="MEDIUM",
            ),
            ExtractedRequirementSchema(
                title="Budget",
                category="Budget",
                classification=RequirementClassification.MISSING,
                source_excerpt="Should be stripped even if provided",
                explanation="No budget mentioned.",
                priority="HIGH",
            ),
        ],
    )

    sanitized = verify_and_sanitize_analysis(FITNESS_TEXT, raw_payload)
    assert sanitized.requirements[0].classification == RequirementClassification.CONFIRMED
    assert sanitized.requirements[0].source_excerpt == "We need a homepage,"

    # Fabricated quote must be rejected and downgraded to UNCLEAR
    assert sanitized.requirements[1].classification == RequirementClassification.UNCLEAR
    assert sanitized.requirements[1].source_excerpt is None

    # MISSING item must have source_excerpt = None
    assert sanitized.requirements[2].classification == RequirementClassification.MISSING
    assert sanitized.requirements[2].source_excerpt is None

    assert sanitized.summary_counts.confirmed == 1
    assert sanitized.summary_counts.unclear == 1
    assert sanitized.summary_counts.missing == 1


def test_ai_service_retries_transient_error_and_validates_output(monkeypatch) -> None:
    monkeypatch.setattr(settings, "AI_API_KEY", "test-key-not-logged")
    monkeypatch.setattr(settings, "AI_MAX_RETRIES", 1)

    attempts = 0
    valid_json = json.dumps(
        {
            "project_summary": "Fitness studio website request.",
            "requirements": [
                {
                    "title": "Homepage",
                    "description": "Studio homepage",
                    "category": "Deliverables",
                    "classification": "CONFIRMED",
                    "source_excerpt": "We need a homepage,",
                    "explanation": "Explicitly requested.",
                    "priority": "HIGH",
                },
                {
                    "title": "Exact deadline",
                    "description": "No launch date provided",
                    "category": "Timeline",
                    "classification": "MISSING",
                    "source_excerpt": None,
                    "explanation": "Absent from request.",
                    "priority": "HIGH",
                },
            ],
            "missing_information": ["Exact deadline"],
            "ambiguities": [],
            "summary_counts": {"confirmed": 1, "unclear": 0, "missing": 1},
        }
    )

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(503, json={"error": "Service unavailable"})
        return httpx.Response(
            200, json={"choices": [{"message": {"content": valid_json}}]}
        )

    async def _run() -> StructuredAnalysisPayload:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            service = AIService(http_client=client)
            return await service.extract_requirements(FITNESS_TEXT)

    result = asyncio.run(_run())
    assert attempts == 2
    assert result.summary_counts.confirmed == 1
    assert result.summary_counts.missing == 1


def test_ai_service_rejects_invalid_json_output(monkeypatch) -> None:
    monkeypatch.setattr(settings, "AI_API_KEY", "test-key")
    monkeypatch.setattr(settings, "AI_MAX_RETRIES", 0)

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "not valid json {"}}]}
        )

    async def _run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            service = AIService(http_client=client)
            await service.extract_requirements(FITNESS_TEXT)

    with pytest.raises(AIServiceError):
        asyncio.run(_run())


@pytest.fixture()
def analyze_api_env(tmp_path):
    db_path = tmp_path / "analyze_api.db"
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
    yield
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


async def _http(method: str, path: str, token: str | None = None, json: dict | None = None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, headers=headers, json=json)


def test_analyze_submission_endpoint_success_edit_and_failure(analyze_api_env) -> None:
    u1 = asyncio.run(
        _http(
            "POST",
            "/api/v1/auth/register",
            json={"name": "Owner", "email": "aiowner@example.com", "password": "Password123!"},
        )
    ).json()
    u2 = asyncio.run(
        _http(
            "POST",
            "/api/v1/auth/register",
            json={"name": "Other", "email": "aiother@example.com", "password": "Password123!"},
        )
    ).json()
    t1, t2 = u1["access_token"], u2["access_token"]

    proj = asyncio.run(
        _http("POST", "/api/v1/projects/", token=t1, json={"project_name": "Fitness Studio"})
    ).json()
    sub = asyncio.run(
        _http(
            "POST",
            "/api/v1/submissions/",
            token=t1,
            json={"project_id": proj["id"], "original_request": FITNESS_TEXT},
        )
    ).json()
    sub_id = sub["id"]

    # Ownership violation -> 403
    assert (
        asyncio.run(_http("POST", f"/api/v1/submissions/{sub_id}/analyze", token=t2)).status_code
        == 403
    )

    # Mock successful AI service
    class _SuccessAI(AIService):
        async def extract_requirements(self, original_request: str) -> StructuredAnalysisPayload:
            payload = StructuredAnalysisPayload(
                project_summary="Fitness studio responsive website.",
                requirements=[
                    ExtractedRequirementSchema(
                        title="Homepage",
                        category="Deliverables",
                        classification=RequirementClassification.CONFIRMED,
                        source_excerpt="We need a homepage,",
                        explanation="Explicitly stated.",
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

    app.dependency_overrides[get_ai_service] = lambda: _SuccessAI()

    res = asyncio.run(_http("POST", f"/api/v1/submissions/{sub_id}/analyze", token=t1))
    assert res.status_code == 200
    body = res.json()
    assert body["analysis"]["confirmed_count"] == 1
    assert body["analysis"]["missing_count"] == 1
    assert len(body["requirements"]) == 2

    # Submission status should now be COMPLETED
    sub_after = asyncio.run(_http("GET", f"/api/v1/submissions/{sub_id}", token=t1)).json()
    assert sub_after["analysis_status"] == "COMPLETED"

    # User can review & edit extracted requirement
    req_id = body["requirements"][0]["id"]
    edited = asyncio.run(
        _http(
            "PATCH",
            f"/api/v1/requirements/{req_id}",
            token=t1,
            json={"title": "Studio Homepage", "is_resolved": True},
        )
    )
    assert edited.status_code == 200
    assert edited.json()["title"] == "Studio Homepage"
    assert edited.json()["is_resolved"] is True

    # Mock AI failure -> status becomes FAILED & returns 502
    class _FailingAI(AIService):
        async def extract_requirements(self, original_request: str) -> StructuredAnalysisPayload:
            raise AIServiceError("Upstream timeout", status_code=502)

    app.dependency_overrides[get_ai_service] = lambda: _FailingAI()
    fail_res = asyncio.run(_http("POST", f"/api/v1/submissions/{sub_id}/analyze", token=t1))
    assert fail_res.status_code == 502

    sub_failed = asyncio.run(_http("GET", f"/api/v1/submissions/{sub_id}", token=t1)).json()
    assert sub_failed["analysis_status"] == "FAILED"
