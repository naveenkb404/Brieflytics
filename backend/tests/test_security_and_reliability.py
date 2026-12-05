import asyncio

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints.analysis import get_ai_service
from app.core.rate_limit import ai_rate_limiter
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.analysis import RequirementClassification
from app.schemas.analysis import (
    ExtractedRequirementSchema,
    StructuredAnalysisPayload,
)
from app.services.ai_service import AIService
from app.utils.evidence import verify_and_sanitize_analysis

SAMPLE_REQ = (
    "Build a modern website for our fitness studio with homepage, membership plans, "
    "trainer profiles and contact page."
)


@pytest.fixture()
def sec_env(tmp_path):
    ai_rate_limiter.reset()
    db_path = tmp_path / "sec_test.db"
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

    class _FastAI(AIService):
        async def extract_requirements(self, original_request: str) -> StructuredAnalysisPayload:
            payload = StructuredAnalysisPayload(
                project_summary="Studio site.",
                requirements=[
                    ExtractedRequirementSchema(
                        title="Homepage",
                        category="Deliverables",
                        classification=RequirementClassification.CONFIRMED,
                        source_excerpt="homepage,",
                        explanation="Confirmed.",
                        priority="HIGH",
                    )
                ],
            )
            return verify_and_sanitize_analysis(original_request, payload)

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_ai_service] = lambda: _FastAI()
    yield
    ai_rate_limiter.reset()
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


async def _http(
    method: str,
    path: str,
    token: str | None = None,
    json: dict | None = None,
    headers: dict | None = None,
):
    req_headers = dict(headers or {})
    if token:
        req_headers["Authorization"] = f"Bearer {token}"
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, headers=req_headers, json=json)


def test_duplicate_submission_protection_and_rate_limiting(sec_env, monkeypatch) -> None:
    reg = asyncio.run(
        _http(
            "POST",
            "/api/v1/auth/register",
            json={"name": "Sec", "email": "sec@brieflytics.io", "password": "Password123!"},
        )
    ).json()
    token = reg["access_token"]

    proj = asyncio.run(
        _http("POST", "/api/v1/projects/", token=token, json={"project_name": "Sec Project"})
    ).json()

    # First submission succeeds
    sub1 = asyncio.run(
        _http(
            "POST",
            "/api/v1/submissions/",
            token=token,
            json={"project_id": proj["id"], "original_request": SAMPLE_REQ},
        )
    )
    assert sub1.status_code == 201
    sub_id = sub1.json()["id"]

    # Duplicate identical submission to same project -> 409 Conflict
    sub_dup = asyncio.run(
        _http(
            "POST",
            "/api/v1/submissions/",
            token=token,
            json={"project_id": proj["id"], "original_request": SAMPLE_REQ},
        )
    )
    assert sub_dup.status_code == 409

    # Rate limit check on AI analyze endpoint
    monkeypatch.setattr(ai_rate_limiter, "max_requests", 2)
    assert (
        asyncio.run(_http("POST", f"/api/v1/submissions/{sub_id}/analyze", token=token)).status_code
        == 200
    )
    assert (
        asyncio.run(_http("POST", f"/api/v1/submissions/{sub_id}/analyze", token=token)).status_code
        == 200
    )
    limited = asyncio.run(_http("POST", f"/api/v1/submissions/{sub_id}/analyze", token=token))
    assert limited.status_code == 429
    assert "retry-after" in limited.headers


def test_request_size_limit_and_cors_headers(sec_env) -> None:
    # Oversized Content-Length -> 413 Payload Too Large
    oversized = asyncio.run(
        _http(
            "POST",
            "/api/v1/auth/login",
            headers={"Content-Length": str(2_000_000)},
            json={"email": "a@b.com", "password": "x"},
        )
    )
    assert oversized.status_code == 413
    assert oversized.json()["error"]["type"] == "payload_too_large"

    # CORS origin check for React frontend
    cors = asyncio.run(
        _http("GET", "/health", headers={"Origin": "http://localhost:5173"})
    )
    assert cors.status_code == 200
    assert cors.headers.get("access-control-allow-origin") == "http://localhost:5173"
