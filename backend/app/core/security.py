from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against its stored bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


MIN_PRODUCTION_SECRET_LENGTH = 32
INSECURE_PLACEHOLDER_SECRETS = {
    "change-this-to-a-long-random-secret-key",
    "dev-insecure-fallback-key-change-in-prod",
}


def validate_production_security() -> None:
    """Fail fast at startup if production is missing a strong SECRET_KEY."""
    if settings.ENVIRONMENT.lower() == "production":
        secret = (settings.SECRET_KEY or "").strip()
        if (
            not secret
            or len(secret) < MIN_PRODUCTION_SECRET_LENGTH
            or secret in INSECURE_PLACEHOLDER_SECRETS
        ):
            raise RuntimeError(
                "Invalid security configuration: SECRET_KEY must be set to at least 32 characters when ENVIRONMENT=production."
            )


def _get_secret_key() -> str:
    if settings.ENVIRONMENT.lower() == "production":
        validate_production_security()
        return settings.SECRET_KEY.strip()
    return settings.SECRET_KEY or "dev-insecure-fallback-key-change-in-prod"


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token."""
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "type": "access",
        "exp": expire,
    }
    return jwt.encode(payload, _get_secret_key(), algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT refresh token."""
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(days=7))
    payload: dict[str, Any] = {
        "sub": subject,
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(payload, _get_secret_key(), algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT token."""
    return jwt.decode(
        token,
        _get_secret_key(),
        algorithms=[settings.JWT_ALGORITHM],
    )
