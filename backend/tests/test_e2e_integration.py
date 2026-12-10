import asyncio

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints.analysis import get_ai_service
from app.core.config import settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.analysis import RequirementClassification
from app.models.user import User
from app.schemas.analysis import (
    ExtractedRequirementSchema,
    StructuredAnalysisPayload,
)
from app.services.ai_service import AIService
from app.utils.evidence import verify_and_sanitize_analysis

SAMPLE_TEXT = (
    "Build a modern website for our fitness studio. We need a homepage, membership plans, "
    "trainer profiles and a contact page. The website should be mobile-friendly. "
    "We will provide the logo, but we need help with the website content. "
    "We want it completed as quickly as possible."
)


@pytest.fixture()
def e2e_env(tmp_path):
    db_path = tmp_path / "e2e_integration.db"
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
                project_summary="Fitness studio website brief.",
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
                ],
            )
            return verify_and_sanitize_analysis(original_request, payload)

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_ai_service] = lambda: _MockAI()
    yield session_factory
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def test_full_end_to_end_workflow_and_user_isolation(e2e_env, monkeypatch) -> None:
    session_factory = e2e_env
    demo_email = "judge-e2e@brieflytics.io"
    demo_pass = "JudgePass123!"
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", demo_email)
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", demo_pass)

    async def _seed_demo():
        async with session_factory() as s:
            s.add(
                User(
                    name="Judge Demo",
                    email=demo_email,
                    hashed_password=hash_password(demo_pass),
                    is_active=True,
                )
            )
            await s.commit()

    asyncio.run(_seed_demo())

    async def _run():
        transport = httpx.ASGITransport(app=app)
        browser_headers = {"Origin": "http://localhost:5173"}
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver", headers=browser_headers) as client_a, \
                   httpx.AsyncClient(transport=transport, base_url="http://testserver", headers=browser_headers) as client_b:

            # 1. User A registers
            reg_a = await client_a.post(
                "/api/v1/auth/register",
                json={"name": "User A", "email": "usera@example.com", "password": "Password123!"},
            )
            assert reg_a.status_code == 201

            # 2. User A creates project
            proj = (
                await client_a.post(
                    "/api/v1/projects/",
                    json={"project_name": "User A Studio", "description": "Test", "status": "active"},
                )
            ).json()
            project_id = proj["id"]

            # 3. User A submits client request
            sub = (
                await client_a.post(
                    "/api/v1/submissions/",
                    json={"project_id": project_id, "original_request": SAMPLE_TEXT},
                )
            ).json()
            sub_id = sub["id"]

            # 4. User A runs AI analysis
            analyze = (await client_a.post(f"/api/v1/submissions/{sub_id}/analyze")).json()
            analysis_id = analyze["analysis"]["id"]

            # 5. Generate & persist brief, checklist, and client questions
            gen = (await client_a.post(f"/api/v1/analysis/{analysis_id}/generate-brief")).json()
            brief_id = gen["brief"]["id"]
            assert len(gen["checklist_items"]) == 1
            assert len(gen["client_questions"]) == 2

            # 6. Verify page-refresh retrieval via HttpOnly cookies
            assert (await client_a.get("/api/v1/auth/me")).status_code == 200
            assert (await client_a.get(f"/api/v1/projects/{project_id}/brief")).status_code == 200
            assert (await client_a.get(f"/api/v1/briefs/{brief_id}/checklist")).json()["total"] == 1
            assert (await client_a.get(f"/api/v1/analysis/{analysis_id}/questions")).json()["total"] == 2

            # 7. Logout & login again
            assert (await client_a.post("/api/v1/auth/logout")).status_code == 200
            assert (await client_a.get("/api/v1/auth/me")).status_code == 401
            assert (
                await client_a.post(
                    "/api/v1/auth/login",
                    json={"email": "usera@example.com", "password": "Password123!"},
                )
            ).status_code == 200
            assert (await client_a.get(f"/api/v1/projects/{project_id}")).status_code == 200

            # 8. User B registers and attempts to access User A's project/brief/analysis -> 403
            await client_b.post(
                "/api/v1/auth/register",
                json={"name": "User B", "email": "userb@example.com", "password": "Password123!"},
            )
            assert (await client_b.get(f"/api/v1/projects/{project_id}")).status_code == 403
            assert (await client_b.get(f"/api/v1/projects/{project_id}/brief")).status_code == 403
            assert (await client_b.get(f"/api/v1/analysis/{analysis_id}")).status_code == 403
            assert (await client_b.get(f"/api/v1/briefs/{brief_id}/checklist")).status_code == 403

            # 9. Demo login
            demo_res = await client_b.post("/api/v1/auth/demo-login")
            assert demo_res.status_code == 200
            assert demo_res.json()["user"]["email"] == demo_email

    asyncio.run(_run())
