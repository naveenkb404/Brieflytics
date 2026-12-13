import asyncio
import base64
import hashlib
import io
import json
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

import httpx
import jwt
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401
from app.api.v1.endpoints import auth as auth_endpoints
from app.core.config import settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.user import User
from app.services import google_oauth_service
from app.services.auth_service import AuthService


def _generate_rsa_jwk_and_private_key(kid: str = "google-test-key-1"):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(
        jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key())
    )
    public_jwk["kid"] = kid
    public_jwk["use"] = "sig"
    public_jwk["alg"] = "RS256"
    return private_key, {"keys": [public_jwk]}


@pytest.fixture()
def google_oauth_env(tmp_path, monkeypatch):
    db_path = tmp_path / "google_oauth.db"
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

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(
        settings,
        "SECRET_KEY",
        "test-production-secret-key-at-least-32-characters-long",
    )
    monkeypatch.setattr(settings, "COOKIE_SECURE", None)
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-google-client-id.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_SECRET", "test-google-client-secret")
    monkeypatch.setattr(
        settings,
        "GOOGLE_REDIRECT_URI",
        "https://www.brieflytics.xyz/api/v1/auth/google/callback",
    )

    yield session_factory

    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def _mint_id_token(
    private_key,
    *,
    sub: str = "google-sub-12345",
    email: str = "oauth.user@example.com",
    email_verified: bool = True,
    name: str = "OAuth User",
    nonce: str,
    aud: str = "test-google-client-id.apps.googleusercontent.com",
    iss: str = "https://accounts.google.com",
    exp_offset_minutes: int = 10,
    kid: str = "google-test-key-1",
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "email": email,
        "email_verified": email_verified,
        "name": name,
        "nonce": nonce,
        "aud": aud,
        "iss": iss,
        "iat": now,
        "exp": now + timedelta(minutes=exp_offset_minutes),
    }
    return jwt.encode(payload, private_key, algorithm="RS256", headers={"kid": kid})


def test_google_oauth_new_user_existing_user_and_password_login_rejection(
    google_oauth_env, monkeypatch
) -> None:
    private_key, jwks = _generate_rsa_jwk_and_private_key()

    async def _mock_jwks():
        return jwks

    monkeypatch.setattr(google_oauth_service, "fetch_google_jwks", _mock_jwks)

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="https://www.brieflytics.xyz",
            follow_redirects=False,
        ) as client:
            # 1. Start login with open-redirect attempt in ?next= -> sanitized to /workspace
            r_start = await client.get("/api/v1/auth/google/login?next=//evil.example")
            assert r_start.status_code == 302
            loc = urlparse(r_start.headers["location"])
            assert loc.netloc == "accounts.google.com"
            qs = parse_qs(loc.query)
            assert qs["code_challenge_method"] == ["S256"]
            assert qs["redirect_uri"] == [
                "https://www.brieflytics.xyz/api/v1/auth/google/callback"
            ]
            state = qs["state"][0]
            nonce = qs["nonce"][0]

            # State cookie is HttpOnly, Secure, SameSite=lax
            state_cookie = next(
                c
                for c in r_start.headers.get_list("set-cookie")
                if c.startswith("briefready_google_oauth_state=")
            )
            assert "HttpOnly" in state_cookie
            assert "Secure" in state_cookie
            assert "SameSite=lax" in state_cookie

            id_token = _mint_id_token(private_key, nonce=nonce)

            async def _mock_exchange(code: str, code_verifier: str):
                assert code == "auth-code-1"
                assert len(code_verifier) >= 40
                expected_challenge = (
                    base64.urlsafe_b64encode(
                        hashlib.sha256(code_verifier.encode("ascii")).digest()
                    )
                    .rstrip(b"=")
                    .decode("ascii")
                )
                assert expected_challenge == qs["code_challenge"][0]
                return {"id_token": id_token}

            monkeypatch.setattr(
                auth_endpoints, "exchange_code_for_tokens", _mock_exchange
            )

            # 2. Callback creates new Google user, clears state cookie, sets HttpOnly session cookies
            r_cb = await client.get(
                f"/api/v1/auth/google/callback?code=auth-code-1&state={state}"
            )
            assert r_cb.status_code == 302
            assert r_cb.headers["location"] == "/workspace"

            cb_cookies = r_cb.headers.get_list("set-cookie")
            access_cookie = next(
                c for c in cb_cookies if c.startswith("briefready_access_token=")
            )
            refresh_cookie = next(
                c for c in cb_cookies if c.startswith("briefready_refresh_token=")
            )
            cleared_state = next(
                c for c in cb_cookies if c.startswith("briefready_google_oauth_state=")
            )
            assert "HttpOnly" in access_cookie and "Secure" in access_cookie and "SameSite=lax" in access_cookie
            assert "HttpOnly" in refresh_cookie and "Path=/api/v1/auth" in refresh_cookie
            assert "Max-Age=0" in cleared_state

            # 3. Cookie-authenticated /auth/me works
            r_me = await client.get("/api/v1/auth/me")
            assert r_me.status_code == 200
            assert r_me.json()["email"] == "oauth.user@example.com"

            # 4. State replay is rejected because state cookie was cleared
            r_replay = await client.get(
                f"/api/v1/auth/google/callback?code=auth-code-1&state={state}"
            )
            assert r_replay.status_code == 302
            assert r_replay.headers["location"] == "/signin?error=google_auth_failed"

            # 5. Google-only user cannot authenticate with password login
            r_pw = await client.post(
                "/api/v1/auth/login",
                headers={"Origin": "https://www.brieflytics.xyz"},
                json={"email": "oauth.user@example.com", "password": "anypassword"},
            )
            assert r_pw.status_code == 401
            assert "Google Sign-In" in r_pw.json()["error"]["detail"]

            # 6. Existing Google user signs back in without creating a duplicate row
            r_start2 = await client.get("/api/v1/auth/google/login?next=/brief")
            qs2 = parse_qs(urlparse(r_start2.headers["location"]).query)
            id_token2 = _mint_id_token(private_key, nonce=qs2["nonce"][0])

            async def _mock_exchange2(code: str, code_verifier: str):
                return {"id_token": id_token2}

            monkeypatch.setattr(
                auth_endpoints, "exchange_code_for_tokens", _mock_exchange2
            )
            r_cb2 = await client.get(
                f"/api/v1/auth/google/callback?code=auth-code-2&state={qs2['state'][0]}"
            )
            assert r_cb2.status_code == 302
            assert r_cb2.headers["location"] == "/brief"

            async with google_oauth_env() as db:
                users = (
                    (await db.execute(select(User).where(User.email == "oauth.user@example.com")))
                    .scalars()
                    .all()
                )
                assert len(users) == 1
                assert users[0].hashed_password is None
                assert users[0].auth_provider == "google"
                assert users[0].google_sub == "google-sub-12345"

    asyncio.run(_run())


def test_google_oauth_security_failures_and_local_account_conflict(
    google_oauth_env, monkeypatch
) -> None:
    private_key, jwks = _generate_rsa_jwk_and_private_key()
    wrong_key, _ = _generate_rsa_jwk_and_private_key(kid="google-test-key-1")

    async def _mock_jwks():
        return jwks

    monkeypatch.setattr(google_oauth_service, "fetch_google_jwks", _mock_jwks)

    async def _seed_local_user():
        async with google_oauth_env() as db:
            db.add(
                User(
                    name="Local Password User",
                    email="local@example.com",
                    hashed_password=hash_password("LocalPassword123!"),
                    auth_provider="local",
                    google_sub=None,
                    is_active=True,
                )
            )
            await db.commit()

    asyncio.run(_seed_local_user())

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="https://www.brieflytics.xyz",
            follow_redirects=False,
        ) as client:
            # 1. State mismatch
            r_start = await client.get("/api/v1/auth/google/login")
            qs = parse_qs(urlparse(r_start.headers["location"]).query)
            r_bad_state = await client.get(
                "/api/v1/auth/google/callback?code=c1&state=wrong-state"
            )
            assert r_bad_state.status_code == 302
            assert r_bad_state.headers["location"] == "/signin?error=google_auth_failed"

            # 2. Expired OAuth state cookie
            expired_cookie = jwt.encode(
                {
                    "type": "google_oauth_state",
                    "state": "s-exp",
                    "nonce": "n-exp",
                    "code_verifier": "v-exp",
                    "next": "/workspace",
                    "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
                },
                settings.SECRET_KEY,
                algorithm=settings.JWT_ALGORITHM,
            )
            r_exp = await client.get(
                "/api/v1/auth/google/callback?code=c1&state=s-exp",
                cookies={"briefready_google_oauth_state": expired_cookie},
            )
            assert r_exp.status_code == 302
            assert r_exp.headers["location"] == "/signin?error=oauth_state_expired"

            # 3. Invalid ID token signature
            r_s3 = await client.get("/api/v1/auth/google/login")
            qs3 = parse_qs(urlparse(r_s3.headers["location"]).query)
            bad_token = _mint_id_token(wrong_key, nonce=qs3["nonce"][0])

            async def _mock_ex_bad(code: str, code_verifier: str):
                return {"id_token": bad_token}

            monkeypatch.setattr(
                auth_endpoints, "exchange_code_for_tokens", _mock_ex_bad
            )
            r_bad_tok = await client.get(
                f"/api/v1/auth/google/callback?code=c1&state={qs3['state'][0]}"
            )
            assert r_bad_tok.status_code == 302
            assert r_bad_tok.headers["location"] == "/signin?error=google_auth_failed"

            # 4. Unverified Google email
            r_s4 = await client.get("/api/v1/auth/google/login")
            qs4 = parse_qs(urlparse(r_s4.headers["location"]).query)
            unverified_tok = _mint_id_token(
                private_key,
                sub="sub-unverified",
                email="unverified@example.com",
                email_verified=False,
                nonce=qs4["nonce"][0],
            )

            async def _mock_ex_unver(code: str, code_verifier: str):
                return {"id_token": unverified_tok}

            monkeypatch.setattr(
                auth_endpoints, "exchange_code_for_tokens", _mock_ex_unver
            )
            r_unver = await client.get(
                f"/api/v1/auth/google/callback?code=c1&state={qs4['state'][0]}"
            )
            assert r_unver.status_code == 302
            assert r_unver.headers["location"] == "/signin?error=google_email_unverified"

            # 5. Existing local account conflict (never auto-links!)
            r_s5 = await client.get("/api/v1/auth/google/login")
            qs5 = parse_qs(urlparse(r_s5.headers["location"]).query)
            conflict_tok = _mint_id_token(
                private_key,
                sub="sub-for-local-email",
                email="local@example.com",
                email_verified=True,
                nonce=qs5["nonce"][0],
            )

            async def _mock_ex_conf(code: str, code_verifier: str):
                return {"id_token": conflict_tok}

            monkeypatch.setattr(
                auth_endpoints, "exchange_code_for_tokens", _mock_ex_conf
            )
            r_conf = await client.get(
                f"/api/v1/auth/google/callback?code=c1&state={qs5['state'][0]}"
            )
            assert r_conf.status_code == 302
            assert (
                r_conf.headers["location"]
                == "/signin?error=account_exists_use_password"
            )

            # Verify local user was NOT linked or altered
            async with google_oauth_env() as db:
                local_u = (
                    await db.execute(select(User).where(User.email == "local@example.com"))
                ).scalar_one()
                assert local_u.auth_provider == "local"
                assert local_u.google_sub is None
                assert local_u.hashed_password is not None

    asyncio.run(_run())


def test_alembic_0004_postgresql_sql_upgrade_and_downgrade() -> None:
    alembic_cfg = Config("backend/alembic.ini")
    alembic_cfg.set_main_option("script_location", "backend/alembic")
    alembic_cfg.set_main_option(
        "sqlalchemy.url", "postgresql+asyncpg://user:pass@localhost:5432/briefready"
    )

    up_buf = io.StringIO()
    with redirect_stdout(up_buf):
        command.upgrade(alembic_cfg, "0004_google_oauth_users", sql=True)
    up_sql = up_buf.getvalue()
    assert "ALTER TABLE users ALTER COLUMN hashed_password DROP NOT NULL" in up_sql
    assert "ADD COLUMN auth_provider" in up_sql
    assert "ADD COLUMN google_sub" in up_sql
    assert "ix_users_google_sub" in up_sql

    down_buf = io.StringIO()
    with redirect_stdout(down_buf):
        command.downgrade(
            alembic_cfg,
            "0004_google_oauth_users:0003_approved_clarifications",
            sql=True,
        )
    down_sql = down_buf.getvalue()
    assert "DROP INDEX ix_users_google_sub" in down_sql
    assert "DROP COLUMN google_sub" in down_sql
    assert "DROP COLUMN auth_provider" in down_sql


def test_google_oauth_claims_jwks_malformed_http_and_consent_errors(
    google_oauth_env, monkeypatch
) -> None:
    private_key, jwks = _generate_rsa_jwk_and_private_key()

    async def _mock_jwks():
        return jwks

    monkeypatch.setattr(google_oauth_service, "fetch_google_jwks", _mock_jwks)

    async def _run() -> None:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="https://www.brieflytics.xyz",
            follow_redirects=False,
        ) as client:
            async def _run_callback_with_token(tok: str) -> httpx.Response:
                r_s = await client.get("/api/v1/auth/google/login")
                qs = parse_qs(urlparse(r_s.headers["location"]).query)

                async def _ex(code: str, code_verifier: str):
                    return {"id_token": tok}

                monkeypatch.setattr(auth_endpoints, "exchange_code_for_tokens", _ex)
                return await client.get(
                    f"/api/v1/auth/google/callback?code=c1&state={qs['state'][0]}"
                )

            # 1. Google consent denial (?error=access_denied)
            r_denied = await client.get("/api/v1/auth/google/callback?error=access_denied")
            assert r_denied.status_code == 302
            assert r_denied.headers["location"] == "/signin?error=google_access_denied"

            # 2. Wrong issuer
            r_s_iss = await client.get("/api/v1/auth/google/login")
            qs_iss = parse_qs(urlparse(r_s_iss.headers["location"]).query)
            wrong_iss_tok = _mint_id_token(
                private_key, nonce=qs_iss["nonce"][0], iss="https://evil.example.com"
            )
            monkeypatch.setattr(
                auth_endpoints,
                "exchange_code_for_tokens",
                lambda code, code_verifier: asyncio.sleep(0, result={"id_token": wrong_iss_tok}),
            )
            r_iss = await client.get(
                f"/api/v1/auth/google/callback?code=c1&state={qs_iss['state'][0]}"
            )
            assert r_iss.status_code == 302
            assert r_iss.headers["location"] == "/signin?error=google_auth_failed"

            # 3. Wrong audience
            r_s_aud = await client.get("/api/v1/auth/google/login")
            qs_aud = parse_qs(urlparse(r_s_aud.headers["location"]).query)
            wrong_aud_tok = _mint_id_token(
                private_key, nonce=qs_aud["nonce"][0], aud="other-client-id"
            )
            monkeypatch.setattr(
                auth_endpoints,
                "exchange_code_for_tokens",
                lambda code, code_verifier: asyncio.sleep(0, result={"id_token": wrong_aud_tok}),
            )
            r_aud = await client.get(
                f"/api/v1/auth/google/callback?code=c1&state={qs_aud['state'][0]}"
            )
            assert r_aud.status_code == 302
            assert r_aud.headers["location"] == "/signin?error=google_auth_failed"

            # 4. Expired ID token -> google_auth_failed (distinct from oauth_state_expired)
            r_s_exp = await client.get("/api/v1/auth/google/login")
            qs_exp = parse_qs(urlparse(r_s_exp.headers["location"]).query)
            exp_tok = _mint_id_token(
                private_key, nonce=qs_exp["nonce"][0], exp_offset_minutes=-5
            )
            monkeypatch.setattr(
                auth_endpoints,
                "exchange_code_for_tokens",
                lambda code, code_verifier: asyncio.sleep(0, result={"id_token": exp_tok}),
            )
            r_exp_tok = await client.get(
                f"/api/v1/auth/google/callback?code=c1&state={qs_exp['state'][0]}"
            )
            assert r_exp_tok.status_code == 302
            assert r_exp_tok.headers["location"] == "/signin?error=google_auth_failed"

            # 5. Nonce mismatch
            nonce_tok = _mint_id_token(private_key, nonce="wrong-nonce")
            r_nonce = await _run_callback_with_token(nonce_tok)
            assert r_nonce.status_code == 302
            assert r_nonce.headers["location"] == "/signin?error=google_auth_failed"

            # 6. Missing kid in token header
            no_kid_tok = jwt.encode(
                {
                    "sub": "s1",
                    "email": "nokid@example.com",
                    "email_verified": True,
                    "nonce": "n1",
                    "aud": "test-google-client-id.apps.googleusercontent.com",
                    "iss": "https://accounts.google.com",
                    "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
                },
                private_key,
                algorithm="RS256",
            )
            r_nokid = await _run_callback_with_token(no_kid_tok)
            assert r_nokid.status_code == 302
            assert r_nokid.headers["location"] == "/signin?error=google_auth_failed"

            # 7. Non-RSA / wrong-use JWK rejected
            bad_jwks = {
                "keys": [
                    {
                        **jwks["keys"][0],
                        "kty": "EC",
                    }
                ]
            }
            monkeypatch.setattr(
                google_oauth_service,
                "fetch_google_jwks",
                lambda: asyncio.sleep(0, result=bad_jwks),
            )
            r_s_jwk = await client.get("/api/v1/auth/google/login")
            qs_jwk = parse_qs(urlparse(r_s_jwk.headers["location"]).query)
            valid_tok = _mint_id_token(private_key, nonce=qs_jwk["nonce"][0])
            monkeypatch.setattr(
                auth_endpoints,
                "exchange_code_for_tokens",
                lambda code, code_verifier: asyncio.sleep(0, result={"id_token": valid_tok}),
            )
            r_bad_jwk = await client.get(
                f"/api/v1/auth/google/callback?code=c1&state={qs_jwk['state'][0]}"
            )
            assert r_bad_jwk.status_code == 302
            assert r_bad_jwk.headers["location"] == "/signin?error=google_auth_failed"

            # 8. Unconfigured OAuth redirects safely instead of raw JSON 503
            monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
            r_unconf = await client.get("/api/v1/auth/google/login")
            assert r_unconf.status_code == 302
            assert r_unconf.headers["location"] == "/signin?error=google_auth_failed"

    asyncio.run(_run())


def test_google_http_malformed_json_and_concurrent_user_creation(
    google_oauth_env, monkeypatch
) -> None:
    async def _run() -> None:
        # 1. Malformed token JSON -> controlled 502
        class _FakeBadJsonClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, *args, **kwargs):
                return httpx.Response(
                    200,
                    content=b"<html>not-json</html>",
                    request=httpx.Request("POST", google_oauth_service.GOOGLE_TOKEN_URL),
                )

            async def get(self, *args, **kwargs):
                return httpx.Response(
                    200,
                    content=b"not-jwks-json",
                    request=httpx.Request("GET", google_oauth_service.GOOGLE_JWKS_URL),
                )

        monkeypatch.setattr(google_oauth_service.httpx, "AsyncClient", _FakeBadJsonClient)

        with pytest.raises(Exception) as exc_tok:
            await google_oauth_service.exchange_code_for_tokens("code", "verifier")
        assert getattr(exc_tok.value, "status_code", None) == 502

        with pytest.raises(Exception) as exc_jwks:
            await google_oauth_service.fetch_google_jwks()
        assert getattr(exc_jwks.value, "status_code", None) == 502

        # 2. Concurrent duplicate Google account creation -> rollback & authenticate existing user
        async with google_oauth_env() as db1, google_oauth_env() as db2:
            svc1 = AuthService(db1)
            svc2 = AuthService(db2)

            # Seed via svc1 after svc2 passes initial SELECT checks by simulating IntegrityError on svc2.repo.create
            created = await svc1.authenticate_google_user(
                sub="concurrent-sub-1",
                email="concurrent@example.com",
                email_verified=True,
                name="Concurrent User",
            )

            orig_get_sub = svc2.repo.get_by_google_sub
            calls = {"count": 0}

            async def _race_get_sub(sub: str):
                calls["count"] += 1
                if calls["count"] == 1:
                    return None
                return await orig_get_sub(sub)

            async def _race_get_email(email: str):
                return None

            monkeypatch.setattr(svc2.repo, "get_by_google_sub", _race_get_sub)
            monkeypatch.setattr(svc2.repo, "get_by_email", _race_get_email)

            raced = await svc2.authenticate_google_user(
                sub="concurrent-sub-1",
                email="concurrent@example.com",
                email_verified=True,
                name="Concurrent User",
            )
            assert raced.user.id == created.user.id
            assert raced.user.email == "concurrent@example.com"

    asyncio.run(_run())
