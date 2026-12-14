import base64
import re
import uuid

import jwt
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    TokenResponse,
    UserLogin,
    UserProfileUpdate,
    UserRead,
    UserRegister,
)


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = UserRepository(db)

    async def register(self, payload: UserRegister) -> TokenResponse:
        existing = await self.repo.get_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user = await self.repo.create(
            name=payload.name.strip(),
            email=payload.email.strip().lower(),
            hashed_password=hash_password(payload.password),
        )
        return self._build_token_response(user)

    async def login(self, payload: UserLogin) -> TokenResponse:
        user = await self.repo.get_by_email(payload.email.strip().lower())
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        if user.hashed_password is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="This account uses Google Sign-In. Please continue with Google.",
            )
        if not verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive.",
            )
        return self._build_token_response(user)

    async def authenticate_google_user(
        self,
        *,
        sub: str,
        email: str,
        email_verified: bool,
        name: str | None = None,
    ) -> TokenResponse:
        """Authenticate or create a Google OIDC user without unsafe auto-linking."""
        if not email_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Google account email address must be verified.",
            )
        clean_sub = (sub or "").strip()
        clean_email = (email or "").strip().lower()
        if not clean_sub or not clean_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Google account profile is missing required identifiers.",
            )

        existing_google = await self.repo.get_by_google_sub(clean_sub)
        if existing_google is not None:
            if not existing_google.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User account is inactive.",
                )
            return self._build_token_response(existing_google)

        existing_by_email = await self.repo.get_by_email(clean_email)
        if existing_by_email is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Please sign in with your existing password.",
            )

        display_name = (name or clean_email.split("@")[0]).strip()[:120] or "BriefReady User"
        try:
            user = await self.repo.create(
                name=display_name,
                email=clean_email,
                hashed_password=None,
                auth_provider="google",
                google_sub=clean_sub,
            )
        except IntegrityError:
            await self.repo.db.rollback()
            concurrent_google = await self.repo.get_by_google_sub(clean_sub)
            if concurrent_google is not None:
                if not concurrent_google.is_active:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="User account is inactive.",
                    )
                return self._build_token_response(concurrent_google)

            concurrent_email = await self.repo.get_by_email(clean_email)
            if concurrent_email is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email already exists. Please sign in with your existing password.",
                )

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Unable to complete Google sign-in due to an account conflict.",
            )
        return self._build_token_response(user)

    async def demo_login(self) -> TokenResponse:
        """Authenticate the preconfigured judge demo account without exposing credentials."""
        demo_email = settings.DEMO_USER_EMAIL.strip().lower()
        demo_password = settings.DEMO_USER_PASSWORD
        if not demo_email or not demo_password:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Judge demo account is not configured on the server.",
            )

        user = await self.repo.get_by_email(demo_email)
        if (
            user is None
            or user.hashed_password is None
            or not verify_password(demo_password, user.hashed_password)
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Configured judge demo account was not found or credentials are invalid.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Judge demo account is inactive.",
            )
        return self._build_token_response(user)

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            decoded = decode_token(refresh_token)
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has expired.",
            )
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token.",
            )

        if decoded.get("type") != "refresh" or not decoded.get("sub"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token.",
            )

        try:
            user_id = uuid.UUID(str(decoded["sub"]))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token subject.",
            )

        user = await self.repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account not found or inactive.",
            )
        return self._build_token_response(user)

    @staticmethod
    def _ensure_not_demo_user(user: User) -> None:
        demo_email = (settings.DEMO_USER_EMAIL or "").strip().lower()
        if demo_email and user.email.strip().lower() == demo_email:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The Judge Demo profile cannot be modified.",
            )

    async def update_profile(
        self, user: User, payload: UserProfileUpdate
    ) -> UserRead:
        """Update authenticated user's display name (rejects unverified email changes and Judge Demo)."""
        self._ensure_not_demo_user(user)

        if payload.name is not None:
            clean_name = payload.name.strip()
            if len(clean_name) < 2:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Display name must be at least 2 characters.",
                )
            user.name = clean_name

        if payload.email is not None:
            clean_email = payload.email.strip().lower()
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean_email):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Please enter a valid email address.",
                )
            if clean_email != user.email:
                if user.auth_provider != "local" or user.hashed_password is None:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Email address is managed by Google Sign-In and cannot be changed here.",
                    )
                raise HTTPException(
                    status_code=status.HTTP_501_NOT_IMPLEMENTED,
                    detail="Email address changes require inbox verification, which is not yet configured on this server.",
                )

        try:
            await self.repo.db.commit()
        except IntegrityError as exc:
            await self.repo.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            ) from exc
        await self.repo.db.refresh(user)
        return UserRead.model_validate(user)

    async def update_avatar(
        self, user: User, raw_bytes: bytes, content_type: str | None
    ) -> UserRead:
        """Validate raster image magic bytes & size (<= 512 KB) and store avatar."""
        self._ensure_not_demo_user(user)
        max_bytes = 512 * 1024
        if not raw_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Profile photo file is empty.",
            )
        if len(raw_bytes) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Profile photo must be 512 KB or smaller.",
            )

        detected_mime: str | None = None
        if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            detected_mime = "image/png"
        elif raw_bytes.startswith(b"\xff\xd8\xff"):
            detected_mime = "image/jpeg"
        elif len(raw_bytes) >= 12 and raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
            detected_mime = "image/webp"

        normalized_ct = (content_type or "").split(";")[0].strip().lower()
        if normalized_ct == "image/jpg":
            normalized_ct = "image/jpeg"

        if detected_mime is None or (normalized_ct and normalized_ct != detected_mime):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PNG, JPEG, and WebP images are supported.",
            )

        encoded = base64.b64encode(raw_bytes).decode("ascii")
        user.avatar_url = f"data:{detected_mime};base64,{encoded}"
        await self.repo.db.commit()
        await self.repo.db.refresh(user)
        return UserRead.model_validate(user)

    async def remove_avatar(self, user: User) -> UserRead:
        """Clear the authenticated user's profile photo."""
        self._ensure_not_demo_user(user)
        user.avatar_url = None
        await self.repo.db.commit()
        await self.repo.db.refresh(user)
        return UserRead.model_validate(user)

    @staticmethod
    def _build_token_response(user: User) -> TokenResponse:
        return TokenResponse(
            access_token=create_access_token(str(user.id)),
            refresh_token=create_refresh_token(str(user.id)),
            user=UserRead.model_validate(user),
        )
