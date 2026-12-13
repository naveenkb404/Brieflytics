import asyncio

import httpx
import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.core.config import settings
from app.core.security import hash_password, validate_production_security
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.user import User


@pytest.fixture()
def csrf_env(tmp_path):
    db_path = tmp_path / "csrf_test.db"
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


def test_secret_key_validation_in_production(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")

    # Missing secret
    monkeypatch.setattr(settings, "SECRET_KEY", "")
    with pytest.raises(RuntimeError, match="at least 32 characters"):
        validate_production_security()

    # Weak secret (< 32 chars) — error must not echo the secret value
    weak = "too-short-secret"
    monkeypatch.setattr(settings, "SECRET_KEY", weak)
    with pytest.raises(RuntimeError) as exc_info:
        validate_production_security()
    assert weak not in str(exc_info.value)

    # Known placeholder secret
    monkeypatch.setattr(settings, "SECRET_KEY", "change-this-to-a-long-random-secret-key")
    with pytest.raises(RuntimeError):
        validate_production_security()

    # Valid >= 32-char production secret
    monkeypatch.setattr(
        settings, "SECRET_KEY", "a-valid-cryptographically-strong-secret-key-32plus"
    )
    validate_production_security()


def test_csrf_origin_referer_and_cookie_vs_bearer_policy(csrf_env, monkeypatch) -> None:
    session_factory = csrf_env
    demo_email = "csrf-demo@brieflytics.io"
    demo_pass = "CsrfDemoPass!2026"
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", demo_email)
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", demo_pass)

    async def _seed():
        async with session_factory() as s:
            s.add(
                User(
                    name="CSRF User",
                    email=demo_email,
                    hashed_password=hash_password(demo_pass),
                    is_active=True,
                )
            )
            await s.commit()

    asyncio.run(_seed())

    async def _run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Malicious Origin on login/demo-login -> 403
            evil_login = await client.post(
                "/api/v1/auth/demo-login",
                headers={"Origin": "https://evil-attacker.example"},
            )
            assert evil_login.status_code == 403
            assert evil_login.json()["error"]["type"] == "csrf_error"

            # 2. Allowed canonical Origin (https://www.brieflytics.xyz) on demo-login -> 200 & sets HttpOnly cookies
            good_login = await client.post(
                "/api/v1/auth/demo-login",
                headers={"Origin": "https://www.brieflytics.xyz"},
            )
            assert good_login.status_code == 200
            access_token = good_login.json()["access_token"]

            # 3. Cookie-authenticated POST with missing Origin and Referer -> 403
            no_origin = await client.post(
                "/api/v1/projects/",
                json={"project_name": "Blocked CSRF"},
            )
            assert no_origin.status_code == 403

            # 4. Cookie-authenticated POST with untrusted Referer -> 403
            bad_ref = await client.post(
                "/api/v1/projects/",
                headers={"Referer": "https://evil-attacker.example/phish"},
                json={"project_name": "Blocked Referer"},
            )
            assert bad_ref.status_code == 403

            # 5. Cookie-authenticated POST with valid Referer fallback -> 201
            good_ref = await client.post(
                "/api/v1/projects/",
                headers={"Referer": "https://brieflytics-gamma.vercel.app/workspace"},
                json={"project_name": "Valid Referer Project"},
            )
            assert good_ref.status_code == 201
            proj_id = good_ref.json()["id"]

            # 6. Cookie-authenticated PATCH & DELETE with allowed Origin -> 200 & 204
            patch_res = await client.patch(
                f"/api/v1/projects/{proj_id}",
                headers={"Origin": "https://brieflytics-gamma.vercel.app"},
                json={"status": "active"},
            )
            assert patch_res.status_code == 200

            del_res = await client.delete(
                f"/api/v1/projects/{proj_id}",
                headers={"Origin": "https://brieflytics-gamma.vercel.app"},
            )
            assert del_res.status_code == 204

            # 7. Non-browser API client using Bearer token (no Origin/Referer) -> allowed
            bearer_res = await client.post(
                "/api/v1/projects/",
                headers={"Authorization": f"Bearer {access_token}"},
                json={"project_name": "CLI Bearer Project"},
            )
            assert bearer_res.status_code == 201

    asyncio.run(_run())
