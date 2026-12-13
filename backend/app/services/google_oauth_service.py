from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode, urlparse

import httpx
import jwt
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.security import _get_secret_key, decode_token

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")
OAUTH_STATE_COOKIE_NAME = "briefready_google_oauth_state"
OAUTH_STATE_TTL_MINUTES = 5


def sanitize_next_path(next_path: str | None) -> str:
    """Allow only safe relative in-app redirect paths; prevent open redirects."""
    if not next_path or not isinstance(next_path, str):
        return "/workspace"
    candidate = next_path.strip()
    if not candidate.startswith("/") or candidate.startswith("//") or "\\" in candidate:
        return "/workspace"
    parsed = urlparse(candidate)
    if parsed.scheme or parsed.netloc:
        return "/workspace"
    return candidate


def get_google_redirect_uri() -> str:
    configured = (settings.GOOGLE_REDIRECT_URI or "").strip()
    if configured:
        return configured
    frontend_base = (settings.FRONTEND_URL or "http://localhost:5173").rstrip("/")
    return f"{frontend_base}/api/v1/auth/google/callback"


def ensure_google_oauth_configured() -> tuple[str, str]:
    client_id = (settings.GOOGLE_CLIENT_ID or "").strip()
    client_secret = (settings.GOOGLE_CLIENT_SECRET or "").strip()
    if not client_id or not client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured on the server.",
        )
    return client_id, client_secret


def build_google_authorization_request(
    next_path: str | None = None,
) -> tuple[str, str]:
    """Generate Google OAuth PKCE authorization URL and signed state cookie token."""
    client_id, _ = ensure_google_oauth_configured()
    redirect_uri = get_google_redirect_uri()
    safe_next = sanitize_next_path(next_path)

    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

    now = datetime.now(timezone.utc)
    cookie_payload: dict[str, Any] = {
        "type": "google_oauth_state",
        "state": state,
        "nonce": nonce,
        "code_verifier": code_verifier,
        "next": safe_next,
        "iat": now,
        "exp": now + timedelta(minutes=OAUTH_STATE_TTL_MINUTES),
    }
    signed_cookie = jwt.encode(
        cookie_payload,
        _get_secret_key(),
        algorithm=settings.JWT_ALGORITHM,
    )

    params = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "prompt": "select_account",
        }
    )
    return f"{GOOGLE_AUTH_URL}?{params}", signed_cookie


def validate_google_oauth_state(
    signed_cookie: str | None, query_state: str | None
) -> dict[str, str]:
    """Verify signed HttpOnly OAuth state cookie and constant-time state match."""
    if not signed_cookie or not query_state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Google OAuth state.",
        )

    try:
        payload = decode_token(signed_cookie)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google OAuth state session expired. Please try again.",
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Google OAuth state.",
        ) from exc

    if payload.get("type") != "google_oauth_state":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Google OAuth state.",
        )

    expected_state = str(payload.get("state") or "")
    if not expected_state or not hmac.compare_digest(expected_state, str(query_state)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google OAuth state mismatch.",
        )

    return {
        "nonce": str(payload.get("nonce") or ""),
        "code_verifier": str(payload.get("code_verifier") or ""),
        "next": sanitize_next_path(payload.get("next")),
    }


async def exchange_code_for_tokens(code: str, code_verifier: str) -> dict[str, Any]:
    """Exchange authorization code and PKCE verifier at Google's token endpoint."""
    client_id, client_secret = ensure_google_oauth_configured()
    redirect_uri = get_google_redirect_uri()

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "code": code,
                    "code_verifier": code_verifier,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri,
                },
                headers={"Accept": "application/json"},
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to communicate with Google authentication service.",
        ) from exc

    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google authorization code exchange failed.",
        )

    try:
        token_payload = resp.json()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Malformed response from Google authentication service.",
        ) from exc

    if (
        not isinstance(token_payload, dict)
        or not isinstance(token_payload.get("id_token"), str)
        or not token_payload.get("id_token", "").strip()
    ):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google response did not include a valid ID token.",
        )
    return token_payload


async def fetch_google_jwks() -> dict[str, Any]:
    """Fetch Google's public JWKS keys."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(GOOGLE_JWKS_URL)
            resp.raise_for_status()
            jwks = resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to fetch Google signing keys.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Malformed response from Google signing keys endpoint.",
        ) from exc

    if not isinstance(jwks, dict) or not isinstance(jwks.get("keys"), list):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unexpected Google signing keys structure.",
        )
    return jwks


async def verify_google_id_token(
    id_token: str, expected_nonce: str
) -> dict[str, Any]:
    """Verify Google ID token signature (RS256 via JWKS), iss, aud, exp, nonce, and email_verified."""
    client_id, _ = ensure_google_oauth_configured()
    try:
        header = jwt.get_unverified_header(id_token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google ID token header.",
        ) from exc

    kid = header.get("kid")
    if not isinstance(kid, str) or not kid.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google ID token header is missing key ID.",
        )

    jwks = await fetch_google_jwks()
    keys = jwks.get("keys") if isinstance(jwks, dict) else None
    matching_jwk = next(
        (
            k
            for k in (keys or [])
            if isinstance(k, dict)
            and k.get("kid") == kid
            and k.get("kty") == "RSA"
            and k.get("use") in (None, "sig")
        ),
        None,
    )
    if matching_jwk is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unable to match Google ID token signing key.",
        )

    try:
        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(matching_jwk))
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google signing key.",
        ) from exc

    try:
        claims = jwt.decode(
            id_token,
            key=public_key,
            algorithms=["RS256"],
            audience=client_id,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google ID token has expired.",
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google ID token.",
        ) from exc

    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google ID token issuer.",
        )

    token_nonce = str(claims.get("nonce") or "")
    if not expected_nonce or not hmac.compare_digest(token_nonce, expected_nonce):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google ID token nonce mismatch.",
        )

    if claims.get("email_verified") is not True:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Google account email address is not verified.",
        )

    return claims
