import asyncio
import uuid

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ProjectBrief
from app.models.question import ClientQuestion


@pytest.fixture()
def api_env(tmp_path):
    """Set up an isolated async SQLite DB and override get_db for FastAPI API tests."""
    db_path = tmp_path / "api_test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_fks(dbapi_conn, _conn_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    session_factory = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False
    )

    async def _init_db() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init_db())

    async def _override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    yield session_factory
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


async def _req(method: str, path: str, token: str | None = None, json: dict | None = None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, headers=headers, json=json)


def _register_user(email: str, name: str = "Test User", password: str = "StrongPass123!") -> dict:
    resp = asyncio.run(
        _req("POST", "/api/v1/auth/register", json={"name": name, "email": email, "password": password})
    )
    assert resp.status_code == 201
    return resp.json()


def test_auth_flow_and_unauthorized(api_env) -> None:
    # Unauthorized /me
    unauth = asyncio.run(_req("GET", "/api/v1/auth/me"))
    assert unauth.status_code == 401

    # Register
    reg = _register_user("owner@brieflytics.io", name="Owner")
    access = reg["access_token"]
    refresh = reg["refresh_token"]

    # Duplicate register
    dup = asyncio.run(
        _req("POST", "/api/v1/auth/register", json={"name": "Owner", "email": "owner@brieflytics.io", "password": "StrongPass123!"})
    )
    assert dup.status_code == 409

    # Login & invalid login
    bad_login = asyncio.run(
        _req("POST", "/api/v1/auth/login", json={"email": "owner@brieflytics.io", "password": "wrong"})
    )
    assert bad_login.status_code == 401

    good_login = asyncio.run(
        _req("POST", "/api/v1/auth/login", json={"email": "owner@brieflytics.io", "password": "StrongPass123!"})
    )
    assert good_login.status_code == 200

    # /me
    me = asyncio.run(_req("GET", "/api/v1/auth/me", token=access))
    assert me.status_code == 200
    assert me.json()["email"] == "owner@brieflytics.io"

    # Refresh
    refreshed = asyncio.run(
        _req("POST", "/api/v1/auth/refresh", json={"refresh_token": refresh})
    )
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()


def test_projects_and_submissions_with_ownership(api_env) -> None:
    u1 = _register_user("u1@example.com")
    u2 = _register_user("u2@example.com")
    t1, t2 = u1["access_token"], u2["access_token"]

    # Create project
    p_resp = asyncio.run(
        _req("POST", "/api/v1/projects/", token=t1, json={"project_name": "Fitness Studio", "description": "Web"})
    )
    assert p_resp.status_code == 201
    project_id = p_resp.json()["id"]

    # List projects (paginated)
    list_resp = asyncio.run(_req("GET", "/api/v1/projects/?skip=0&limit=10", token=t1))
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Ownership violation by u2
    forbidden = asyncio.run(_req("GET", f"/api/v1/projects/{project_id}", token=t2))
    assert forbidden.status_code == 403

    # Missing project
    missing = asyncio.run(_req("GET", f"/api/v1/projects/{uuid.uuid4()}", token=t1))
    assert missing.status_code == 404

    # Update project
    patch_resp = asyncio.run(
        _req("PATCH", f"/api/v1/projects/{project_id}", token=t1, json={"status": "active"})
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "active"

    # Invalid short submission -> 422
    bad_sub = asyncio.run(
        _req("POST", "/api/v1/submissions/", token=t1, json={"project_id": project_id, "original_request": "Too short"})
    )
    assert bad_sub.status_code == 422

    # Valid submission -> PENDING & verbatim request
    raw_text = "Build a modern website for our fitness studio with homepage and plans."
    sub_resp = asyncio.run(
        _req("POST", "/api/v1/submissions/", token=t1, json={"project_id": project_id, "original_request": raw_text})
    )
    assert sub_resp.status_code == 201
    sub_data = sub_resp.json()
    assert sub_data["analysis_status"] == "PENDING"
    assert sub_data["original_request"] == raw_text
    assert sub_data["character_count"] == len(raw_text)

    # Ownership violation on submission
    sub_forbidden = asyncio.run(
        _req("GET", f"/api/v1/submissions/{sub_data['id']}", token=t2)
    )
    assert sub_forbidden.status_code == 403

    # Delete submission & project
    del_sub = asyncio.run(_req("DELETE", f"/api/v1/submissions/{sub_data['id']}", token=t1))
    assert del_sub.status_code == 204
    del_proj = asyncio.run(_req("DELETE", f"/api/v1/projects/{project_id}", token=t1))
    assert del_proj.status_code == 204


def test_analysis_brief_checklist_and_questions_apis(api_env) -> None:
    session_factory = api_env
    u1 = _register_user("lead@example.com")
    u2 = _register_user("other@example.com")
    t1, t2 = u1["access_token"], u2["access_token"]

    proj = asyncio.run(
        _req("POST", "/api/v1/projects/", token=t1, json={"project_name": "Studio"})
    ).json()
    sub = asyncio.run(
        _req(
            "POST",
            "/api/v1/submissions/",
            token=t1,
            json={
                "project_id": proj["id"],
                "original_request": "Build a modern website for our fitness studio with a homepage.",
            },
        )
    ).json()

    # Seed analysis, requirement, brief, and question fixtures in DB
    async def _seed():
        async with session_factory() as s:
            analysis = AnalysisResult(
                submission_id=uuid.UUID(sub["id"]),
                total_requirements=1,
                confirmed_count=1,
                unclear_count=0,
                missing_count=0,
                analysis_summary="1 confirmed.",
            )
            s.add(analysis)
            await s.flush()

            req = Requirement(
                analysis_id=analysis.id,
                title="Homepage",
                category="Pages",
                classification=RequirementClassification.CONFIRMED,
                source_excerpt="with a homepage.",
            )
            brief = ProjectBrief(
                project_id=uuid.UUID(proj["id"]),
                analysis_id=analysis.id,
                project_overview="Studio website",
            )
            s.add_all([req, brief])
            await s.flush()

            q = ClientQuestion(
                analysis_id=analysis.id,
                question="What is the expected launch date?",
                reason="No deadline provided.",
                priority="high",
                related_requirement_id=req.id,
            )
            s.add(q)
            await s.commit()
            return str(analysis.id), str(brief.id), str(q.id)

    analysis_id, brief_id, question_id = asyncio.run(_seed())

    # Analysis endpoints
    a1 = asyncio.run(_req("GET", f"/api/v1/analysis/{analysis_id}", token=t1))
    assert a1.status_code == 200
    a2 = asyncio.run(_req("GET", f"/api/v1/submissions/{sub['id']}/analysis", token=t1))
    assert a2.status_code == 200
    reqs = asyncio.run(_req("GET", f"/api/v1/analysis/{analysis_id}/requirements", token=t1))
    assert reqs.status_code == 200
    assert reqs.json()["total"] == 1
    assert asyncio.run(_req("GET", f"/api/v1/analysis/{analysis_id}", token=t2)).status_code == 403

    # Brief endpoints
    b_get = asyncio.run(_req("GET", f"/api/v1/briefs/{brief_id}", token=t1))
    assert b_get.status_code == 200
    b_patch = asyncio.run(
        _req("PATCH", f"/api/v1/briefs/{brief_id}", token=t1, json={"timeline": "To be confirmed"})
    )
    assert b_patch.status_code == 200
    assert b_patch.json()["timeline"] == "To be confirmed"
    p_brief = asyncio.run(_req("GET", f"/api/v1/projects/{proj['id']}/brief", token=t1))
    assert p_brief.status_code == 200
    assert asyncio.run(_req("GET", f"/api/v1/briefs/{brief_id}", token=t2)).status_code == 403

    # Checklist endpoints
    c_post = asyncio.run(
        _req("POST", f"/api/v1/briefs/{brief_id}/checklist", token=t1, json={"title": "Homepage", "is_confirmed": True})
    )
    assert c_post.status_code == 201
    item_id = c_post.json()["id"]
    c_list = asyncio.run(_req("GET", f"/api/v1/briefs/{brief_id}/checklist", token=t1))
    assert c_list.json()["total"] == 1
    c_patch = asyncio.run(
        _req("PATCH", f"/api/v1/checklist/{item_id}", token=t1, json={"is_completed": True})
    )
    assert c_patch.status_code == 200
    assert c_patch.json()["is_completed"] is True
    assert asyncio.run(_req("DELETE", f"/api/v1/checklist/{item_id}", token=t2)).status_code == 403
    assert asyncio.run(_req("DELETE", f"/api/v1/checklist/{item_id}", token=t1)).status_code == 204

    # Client Questions endpoints
    q_list = asyncio.run(_req("GET", f"/api/v1/analysis/{analysis_id}/questions", token=t1))
    assert q_list.status_code == 200
    assert q_list.json()["total"] == 1
    q_patch = asyncio.run(
        _req("PATCH", f"/api/v1/questions/{question_id}", token=t1, json={"priority": "medium"})
    )
    assert q_patch.status_code == 200
    assert q_patch.json()["priority"] == "medium"
    q_resolve = asyncio.run(
        _req("POST", f"/api/v1/questions/{question_id}/resolve", token=t1)
    )
    assert q_resolve.status_code == 200
    assert q_resolve.json()["is_resolved"] is True
    assert asyncio.run(_req("POST", f"/api/v1/questions/{question_id}/resolve", token=t2)).status_code == 403


def test_projects_and_submissions_no_307_redirect(api_env) -> None:
    """Verify canonical non-trailing-slash collection routes do not emit 307 redirects."""
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
            follow_redirects=False,
        ) as client:
            # 1. Unauthenticated GET /api/v1/projects returns 401 directly (not 307)
            unauth = await client.get("/api/v1/projects?skip=0&limit=50")
            assert unauth.status_code == 401

            # 2. Register & authenticate via HttpOnly cookie
            reg = await client.post(
                "/api/v1/auth/register",
                headers={"Origin": "https://www.brieflytics.xyz"},
                json={
                    "name": "Redirect Tester",
                    "email": "noredirect@brieflytics.io",
                    "password": "StrongPassword123!",
                },
            )
            assert reg.status_code == 201
            assert "briefready_access_token" in client.cookies

            # 3. POST /api/v1/projects -> 201 directly (no 307 redirect)
            created = await client.post(
                "/api/v1/projects",
                headers={"Origin": "https://www.brieflytics.xyz"},
                json={"project_name": "Direct Route Project", "description": "No 307"},
            )
            assert created.status_code == 201
            project_id = created.json()["id"]

            # 4. GET /api/v1/projects?skip=0&limit=50 -> 200 directly (no 307 redirect)
            listed = await client.get("/api/v1/projects?skip=0&limit=50")
            assert listed.status_code == 200
            assert listed.json()["total"] == 1
            assert listed.json()["items"][0]["id"] == project_id

            # 5. Submissions collection also works without 307 redirect
            sub_created = await client.post(
                "/api/v1/submissions",
                headers={"Origin": "https://www.brieflytics.xyz"},
                json={
                    "project_id": project_id,
                    "original_request": "Build a direct-route test project without redirects.",
                },
            )
            assert sub_created.status_code == 201

            sub_listed = await client.get(
                f"/api/v1/submissions?project_id={project_id}&skip=0&limit=1"
            )
            assert sub_listed.status_code == 200
            assert sub_listed.json()["total"] == 1

    asyncio.run(_run())


def test_brief_patch_with_cookie_auth_refresh_and_isolation(api_env) -> None:
    """Verify Project Brief -> Save Changes works with HttpOnly cookies, refresh rotation, and ownership checks."""
    async def _seed_brief(owner_id: uuid.UUID) -> uuid.UUID:
        async with api_env() as db:
            from app.models.project import Project
            proj = Project(owner_id=owner_id, project_name="Brief Patch Project")
            db.add(proj)
            await db.flush()
            brief = ProjectBrief(
                project_id=proj.id,
                project_overview="Initial overview",
                timeline="To be confirmed",
            )
            db.add(brief)
            await db.commit()
            return brief.id

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        origin = {"Origin": "https://www.brieflytics.xyz"}
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c1, httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as c2, httpx.AsyncClient(transport=transport, base_url="http://test") as anon:
            r1 = await c1.post(
                "/api/v1/auth/register",
                headers=origin,
                json={"name": "Owner", "email": "briefowner@brieflytics.io", "password": "StrongPassword123!"},
            )
            assert r1.status_code == 201
            owner_id = uuid.UUID(r1.json()["user"]["id"])

            r2 = await c2.post(
                "/api/v1/auth/register",
                headers=origin,
                json={"name": "Other", "email": "briefother@brieflytics.io", "password": "StrongPassword123!"},
            )
            assert r2.status_code == 201

            brief_id = await _seed_brief(owner_id)

            # Unauthenticated PATCH -> 401
            assert (
                await anon.patch(
                    f"/api/v1/briefs/{brief_id}",
                    headers=origin,
                    json={"project_overview": "Anon edit"},
                )
            ).status_code == 401

            # Non-owner PATCH -> 403
            assert (
                await c2.patch(
                    f"/api/v1/briefs/{brief_id}",
                    headers=origin,
                    json={"project_overview": "Intruder edit"},
                )
            ).status_code == 403

            # Refresh cookies and PATCH /api/v1/briefs/{brief_id} -> 200 persisted
            ref = await c1.post("/api/v1/auth/refresh", headers=origin)
            assert ref.status_code == 200

            saved = await c1.patch(
                f"/api/v1/briefs/{brief_id}",
                headers=origin,
                json={"project_overview": "Saved via cookie auth", "timeline": "2027-05-01"},
            )
            assert saved.status_code == 200, saved.text
            assert saved.json()["project_overview"] == "Saved via cookie auth"
            assert saved.json()["timeline"] == "2027-05-01"

    asyncio.run(_run())


def test_profile_update_email_verification_and_avatar_upload(api_env) -> None:
    """Verify PATCH /auth/me, email password verification & uniqueness, and secure avatar upload."""
    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        origin = {"Origin": "https://www.brieflytics.xyz"}
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c1, httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as c2:
            r1 = await c1.post(
                "/api/v1/auth/register",
                headers=origin,
                json={"name": "Alice Dev", "email": "alice.profile@brieflytics.io", "password": "StrongPassword123!"},
            )
            assert r1.status_code == 201

            r2 = await c2.post(
                "/api/v1/auth/register",
                headers=origin,
                json={"name": "Bob Dev", "email": "bob.profile@brieflytics.io", "password": "StrongPassword123!"},
            )
            assert r2.status_code == 201

            # 1. Update display name
            up_name = await c1.patch(
                "/api/v1/auth/me",
                headers=origin,
                json={"name": "Alice Updated"},
            )
            assert up_name.status_code == 200
            assert up_name.json()["name"] == "Alice Updated"
            assert "hashed_password" not in up_name.json()

            # 2. Email change without inbox verification -> 501 (never activates unverified email)
            unverified_email = await c1.patch(
                "/api/v1/auth/me",
                headers=origin,
                json={"email": "alice.new@brieflytics.io", "current_password": "StrongPassword123!"},
            )
            assert unverified_email.status_code == 501
            assert (await c1.get("/api/v1/auth/me")).json()["email"] == "alice.profile@brieflytics.io"

            # 3. Judge Demo account cannot modify profile name or avatar -> 403
            from app.core.config import settings
            orig_demo_email = settings.DEMO_USER_EMAIL
            settings.DEMO_USER_EMAIL = "bob.profile@brieflytics.io"
            try:
                demo_patch = await c2.patch(
                    "/api/v1/auth/me",
                    headers=origin,
                    json={"name": "Tampered Demo"},
                )
                assert demo_patch.status_code == 403
                demo_avatar = await c2.post(
                    "/api/v1/auth/me/avatar",
                    headers=origin,
                    files={"file": ("avatar.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", "image/png")},
                )
                assert demo_avatar.status_code == 403
            finally:
                settings.DEMO_USER_EMAIL = orig_demo_email

            # 5. Reject SVG / spoofed image upload
            bad_avatar = await c1.post(
                "/api/v1/auth/me/avatar",
                headers=origin,
                files={"file": ("evil.svg", b"<svg onload=alert(1)></svg>", "image/svg+xml")},
            )
            assert bad_avatar.status_code == 400

            # 6. Reject oversized PNG (> 512 KB)
            big_png = b"\x89PNG\r\n\x1a\n" + (b"0" * (512 * 1024 + 10))
            big_res = await c1.post(
                "/api/v1/auth/me/avatar",
                headers=origin,
                files={"file": ("big.png", big_png, "image/png")},
            )
            assert big_res.status_code == 413

            # 7. Accept valid PNG magic bytes and persist across GET /auth/me
            valid_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
            ok_avatar = await c1.post(
                "/api/v1/auth/me/avatar",
                headers=origin,
                files={"file": ("avatar.png", valid_png, "image/png")},
            )
            assert ok_avatar.status_code == 200
            assert ok_avatar.json()["avatar_url"].startswith("data:image/png;base64,")

            me_res = await c1.get("/api/v1/auth/me")
            assert me_res.status_code == 200
            assert me_res.json()["avatar_url"].startswith("data:image/png;base64,")

            # 8. Delete avatar
            del_res = await c1.delete("/api/v1/auth/me/avatar", headers=origin)
            assert del_res.status_code == 200
            assert del_res.json()["avatar_url"] is None

    asyncio.run(_run())
