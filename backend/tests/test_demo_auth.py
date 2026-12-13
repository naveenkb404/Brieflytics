import asyncio
import uuid

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.core.config import settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ChecklistItem, ProjectBrief
from app.models.project import Project
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission
from app.models.user import User


@pytest.fixture()
def demo_auth_env(tmp_path):
    db_path = tmp_path / "demo_auth.db"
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
    yield session_factory
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def test_demo_login_unconfigured_and_missing_user(demo_auth_env, monkeypatch) -> None:
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", "")
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", "")

    async def _run():
        transport = httpx.ASGITransport(app=app)
        browser_headers = {"Origin": "http://localhost:5173"}
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver", headers=browser_headers
        ) as client:
            unconfigured = await client.post("/api/v1/auth/demo-login")
            assert unconfigured.status_code == 503

            monkeypatch.setattr(settings, "DEMO_USER_EMAIL", "missing-demo@brieflytics.io")
            monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", "DemoPass123!")
            missing_user = await client.post("/api/v1/auth/demo-login")
            assert missing_user.status_code == 401

    asyncio.run(_run())


def test_demo_login_cookie_session_data_reuse_isolation_and_logout(
    demo_auth_env, monkeypatch
) -> None:
    session_factory = demo_auth_env
    demo_email = "judge-demo@brieflytics.io"
    demo_password = "ProvisionedDemoPassword!99"

    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", demo_email)
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", demo_password)

    # Seed existing provisioned judge demo user + sample data
    async def _seed_demo() -> str:
        async with session_factory() as s:
            demo_user = User(
                name="Judge Demo",
                email=demo_email,
                hashed_password=hash_password(demo_password),
                is_active=True,
            )
            s.add(demo_user)
            await s.flush()

            project = Project(
                owner_id=demo_user.id,
                project_name="Fitness Studio Website (Demo)",
                description="Preconfigured sample project for hackathon judges.",
                status="active",
            )
            s.add(project)
            await s.flush()

            req_text = (
                "Build a modern website for our fitness studio. We need a homepage, "
                "membership plans, trainer profiles and a contact page."
            )
            submission = ContentSubmission(
                project_id=project.id,
                original_request=req_text,
                character_count=len(req_text),
                analysis_status="COMPLETED",
            )
            s.add(submission)
            await s.flush()

            analysis = AnalysisResult(
                submission_id=submission.id,
                total_requirements=3,
                confirmed_count=1,
                unclear_count=1,
                missing_count=1,
                analysis_summary="Fitness studio website sample analysis.",
            )
            s.add(analysis)
            await s.flush()

            r1 = Requirement(
                analysis_id=analysis.id,
                title="Homepage",
                category="Deliverables",
                classification=RequirementClassification.CONFIRMED,
                source_excerpt="We need a homepage,",
                explanation="Explicitly stated.",
                priority="high",
            )
            r2 = Requirement(
                analysis_id=analysis.id,
                title="Modern website",
                category="Design",
                classification=RequirementClassification.UNCLEAR,
                source_excerpt="Build a modern website for our fitness studio.",
                explanation="Needs visual references.",
                priority="low",
            )
            r3 = Requirement(
                analysis_id=analysis.id,
                title="Exact deadline",
                category="Timeline",
                classification=RequirementClassification.MISSING,
                source_excerpt=None,
                explanation="To be confirmed.",
                priority="high",
            )
            s.add_all([r1, r2, r3])
            await s.flush()

            brief = ProjectBrief(
                project_id=project.id,
                analysis_id=analysis.id,
                project_overview="Fitness studio website brief.",
                unresolved_decisions="Exact deadline: To be confirmed",
            )
            s.add(brief)
            await s.flush()

            s.add(
                ChecklistItem(
                    brief_id=brief.id,
                    title="Homepage",
                    is_completed=False,
                    is_confirmed=True,
                )
            )
            s.add(
                ClientQuestion(
                    analysis_id=analysis.id,
                    question="What is the expected project completion date?",
                    reason="No deadline provided.",
                    priority="HIGH",
                    related_requirement_id=r3.id,
                )
            )
            await s.commit()
            return str(project.id)

    seeded_project_id = asyncio.run(_seed_demo())

    async def _run_flow() -> None:
        transport = httpx.ASGITransport(app=app)
        browser_headers = {"Origin": "http://localhost:5173"}
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver", headers=browser_headers
        ) as client:
            # 1. Judge Demo login sets HttpOnly cookies
            res1 = await client.post("/api/v1/auth/demo-login")
            assert res1.status_code == 200
            assert res1.json()["user"]["email"] == demo_email
            set_cookie_headers = res1.headers.get_list("set-cookie")
            assert any("briefready_access_token=" in h and "HttpOnly" in h for h in set_cookie_headers)

            # 2. Protected /me works via HttpOnly cookie alone (session persistence across refresh)
            me = await client.get("/api/v1/auth/me")
            assert me.status_code == 200
            assert me.json()["email"] == demo_email

            # 3. Demo user sees existing seeded project & data
            projs = await client.get("/api/v1/projects/?skip=0&limit=20")
            assert projs.status_code == 200
            assert projs.json()["total"] == 1
            assert projs.json()["items"][0]["id"] == seeded_project_id

            # 4. Refresh works via HttpOnly cookie
            ref = await client.post("/api/v1/auth/refresh", json={})
            assert ref.status_code == 200

            # 5. Logout clears session cookies
            out = await client.post("/api/v1/auth/logout")
            assert out.status_code == 200
            me_after = await client.get("/api/v1/auth/me")
            assert me_after.status_code == 401

            # 6. Second demo login reuses existing project without creating duplicates
            res2 = await client.post("/api/v1/auth/demo-login")
            assert res2.status_code == 200
            projs2 = await client.get("/api/v1/projects/?skip=0&limit=20")
            assert projs2.json()["total"] == 1

            # 7. Normal user login remains isolated from demo user projects
            await client.post("/api/v1/auth/logout")
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "name": "Normal User",
                    "email": f"normal-{uuid.uuid4().hex[:6]}@example.com",
                    "password": "NormalPassword123!",
                },
            )
            assert reg.status_code == 201
            normal_projs = await client.get("/api/v1/projects/?skip=0&limit=20")
            assert normal_projs.status_code == 200
            assert normal_projs.json()["total"] == 0

            # 8. Cross-origin CORS check for Vercel frontend with credentials
            cors = await client.get(
                "/health",
                headers={"Origin": "https://brieflytics-gamma.vercel.app"},
            )
            assert cors.status_code == 200
            assert cors.headers.get("access-control-allow-origin") == "https://brieflytics-gamma.vercel.app"
            assert cors.headers.get("access-control-allow-credentials") == "true"

    asyncio.run(_run_flow())


def test_demo_login_production_cookie_attributes_and_https_me(
    demo_auth_env, monkeypatch
) -> None:
    """Verify Secure + HttpOnly + SameSite=lax cookies (no Domain) in production and cookie-only /auth/me + refresh."""
    session_factory = demo_auth_env
    demo_email = "prod-demo@brieflytics.io"
    demo_password = "ProdDemoPassword!99"

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "SECRET_KEY", "test-production-secret-key-at-least-32-chars-long")
    monkeypatch.setattr(settings, "COOKIE_SECURE", None)
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", demo_email)
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", demo_password)

    async def _seed():
        async with session_factory() as s:
            s.add(
                User(
                    name="Judge Demo",
                    email=demo_email,
                    hashed_password=hash_password(demo_password),
                    is_active=True,
                )
            )
            await s.commit()

    asyncio.run(_seed())

    async def _run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
            res = await client.post(
                "/api/v1/auth/demo-login",
                headers={"Origin": "https://www.brieflytics.xyz"},
            )
            assert res.status_code == 200
            assert res.headers.get("access-control-allow-origin") == "https://www.brieflytics.xyz"
            assert res.headers.get("access-control-allow-credentials") == "true"

            cookies = res.headers.get_list("set-cookie")
            access_cookie = next(c for c in cookies if c.startswith("briefready_access_token="))
            refresh_cookie = next(c for c in cookies if c.startswith("briefready_refresh_token="))

            assert "HttpOnly" in access_cookie
            assert "Secure" in access_cookie
            assert "SameSite=lax" in access_cookie
            assert "Domain=" not in access_cookie
            assert "Path=/" in access_cookie

            assert "HttpOnly" in refresh_cookie
            assert "Secure" in refresh_cookie
            assert "SameSite=lax" in refresh_cookie
            assert "Domain=" not in refresh_cookie
            assert "Path=/api/v1/auth" in refresh_cookie

            # Cookie-only /auth/me without Authorization header
            me = await client.get("/api/v1/auth/me")
            assert me.status_code == 200
            assert me.json()["email"] == demo_email

            # Refresh-token rotation works via HttpOnly refresh cookie
            ref = await client.post(
                "/api/v1/auth/refresh",
                headers={"Origin": "https://www.brieflytics.xyz"},
            )
            assert ref.status_code == 200
            ref_cookies = ref.headers.get_list("set-cookie")
            assert any(c.startswith("briefready_access_token=") and "SameSite=lax" in c for c in ref_cookies)
            assert any(c.startswith("briefready_refresh_token=") and "Path=/api/v1/auth" in c for c in ref_cookies)

            # Logout clears both cookies with matching Secure, SameSite=lax, Path, and no Domain
            out = await client.post(
                "/api/v1/auth/logout",
                headers={"Origin": "https://www.brieflytics.xyz"},
            )
            assert out.status_code == 200
            out_cookies = out.headers.get_list("set-cookie")
            del_access = next(c for c in out_cookies if c.startswith("briefready_access_token="))
            del_refresh = next(c for c in out_cookies if c.startswith("briefready_refresh_token="))
            assert "Max-Age=0" in del_access and "Secure" in del_access and "SameSite=lax" in del_access and "Path=/" in del_access and "Domain=" not in del_access
            assert "Max-Age=0" in del_refresh and "Secure" in del_refresh and "SameSite=lax" in del_refresh and "Path=/api/v1/auth" in del_refresh and "Domain=" not in del_refresh

            # Subsequent /auth/me is unauthorized
            me_after = await client.get("/api/v1/auth/me")
            assert me_after.status_code == 401

    asyncio.run(_run())
