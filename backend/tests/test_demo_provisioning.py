import asyncio

import httpx
import pytest
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.analysis import AnalysisResult, Requirement, RequirementClassification
from app.models.brief import ChecklistItem, ProjectBrief
from app.models.project import Project
from app.models.question import ClientQuestion
from app.models.submission import ContentSubmission
from app.models.user import User
from app.utils.seed_demo import DEMO_PROJECT_NAME, provision_judge_demo


@pytest.fixture()
def prov_env(tmp_path):
    db_path = tmp_path / "prov_test.db"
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


def test_provisioning_requires_env_vars(prov_env, monkeypatch) -> None:
    session_factory = prov_env
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", "")
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", "")

    async def _run() -> None:
        async with session_factory() as db:
            with pytest.raises(RuntimeError):
                await provision_judge_demo(db)

    asyncio.run(_run())


def test_provisioning_idempotency_demo_login_and_isolation(
    prov_env, monkeypatch
) -> None:
    session_factory = prov_env
    demo_email = "judge-prov@brieflytics.io"
    demo_pass = "SecureProvisionPass!2026"
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", demo_email)
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", demo_pass)

    async def _run_prov() -> None:
        async with session_factory() as db:
            # Seed an existing unrelated user to verify it is never touched
            other = User(
                name="Existing User",
                email="existing@example.com",
                hashed_password=hash_password("OtherPass123!"),
                is_active=True,
            )
            db.add(other)
            await db.commit()

            # First run: creates demo user + sample project
            res1 = await provision_judge_demo(db)
            assert res1["user_created"] is True
            assert res1["project_created"] is True

            # Second run: idempotent, creates zero duplicates
            res2 = await provision_judge_demo(db)
            assert res2["user_created"] is False
            assert res2["project_created"] is False
            assert res2["user_id"] == res1["user_id"]
            assert res2["project_id"] == res1["project_id"]

            # Verify password is hashed and all sample records exist
            demo_user = (
                await db.execute(select(User).where(User.email == demo_email))
            ).scalar_one()
            assert demo_user.hashed_password != demo_pass
            assert verify_password(demo_pass, demo_user.hashed_password)

            proj_count = (await db.execute(select(func.count()).select_from(Project))).scalar_one()
            sub_count = (await db.execute(select(func.count()).select_from(ContentSubmission))).scalar_one()
            analysis_count = (await db.execute(select(func.count()).select_from(AnalysisResult))).scalar_one()
            req_count = (await db.execute(select(func.count()).select_from(Requirement))).scalar_one()
            brief_count = (await db.execute(select(func.count()).select_from(ProjectBrief))).scalar_one()
            check_count = (await db.execute(select(func.count()).select_from(ChecklistItem))).scalar_one()
            q_count = (await db.execute(select(func.count()).select_from(ClientQuestion))).scalar_one()

            assert proj_count == 1
            assert sub_count == 1
            assert analysis_count == 1
            assert req_count == 15
            assert brief_count == 1
            assert check_count == 9
            assert q_count == 8

            # Verify MISSING items have source_excerpt = None
            missing_reqs = (
                await db.execute(
                    select(Requirement).where(
                        Requirement.classification == RequirementClassification.MISSING
                    )
                )
            ).scalars().all()
            assert len(missing_reqs) == 5
            assert all(r.source_excerpt is None for r in missing_reqs)

    asyncio.run(_run_prov())

    # Verify demo-login and ownership isolation via FastAPI endpoints
    async def _run_http() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as demo_client, \
                   httpx.AsyncClient(transport=transport, base_url="http://testserver") as other_client:

            dl = await demo_client.post("/api/v1/auth/demo-login")
            assert dl.status_code == 200
            assert dl.json()["user"]["email"] == demo_email

            projs = await demo_client.get("/api/v1/projects/?skip=0&limit=20")
            assert projs.status_code == 200
            assert projs.json()["total"] == 1
            demo_proj_id = projs.json()["items"][0]["id"]
            assert projs.json()["items"][0]["project_name"] == DEMO_PROJECT_NAME

            brief = await demo_client.get(f"/api/v1/projects/{demo_proj_id}/brief")
            assert brief.status_code == 200
            assert "To be confirmed" in brief.json()["timeline"]

            # Unrelated user logs in and cannot see or access demo project
            ol = await other_client.post(
                "/api/v1/auth/login",
                json={"email": "existing@example.com", "password": "OtherPass123!"},
            )
            assert ol.status_code == 200
            other_projs = await other_client.get("/api/v1/projects/?skip=0&limit=20")
            assert other_projs.json()["total"] == 0
            assert (await other_client.get(f"/api/v1/projects/{demo_proj_id}")).status_code == 403

    asyncio.run(_run_http())


def test_provisioning_rolls_back_atomically_on_failure(prov_env, monkeypatch) -> None:
    """Verify mid-provisioning failure rolls back cleanly without leaving partial records."""
    session_factory = prov_env
    monkeypatch.setattr(settings, "DEMO_USER_EMAIL", "rollback-demo@brieflytics.io")
    monkeypatch.setattr(settings, "DEMO_USER_PASSWORD", "SecurePass123!")

    async def _run() -> None:
        async with session_factory() as db:
            orig_flush = db.flush
            flush_calls = 0

            async def _failing_flush(*args, **kwargs):
                nonlocal flush_calls
                flush_calls += 1
                if flush_calls == 2:
                    raise RuntimeError("Simulated DB failure mid-provisioning")
                return await orig_flush(*args, **kwargs)

            monkeypatch.setattr(db, "flush", _failing_flush)
            with pytest.raises(RuntimeError, match="Simulated DB failure"):
                await provision_judge_demo(db)

            user_count = (await db.execute(select(func.count()).select_from(User))).scalar_one()
            proj_count = (await db.execute(select(func.count()).select_from(Project))).scalar_one()
            assert user_count == 0
            assert proj_count == 0

    asyncio.run(_run())
