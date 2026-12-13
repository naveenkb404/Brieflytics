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
from app.schemas.auth import TokenResponse, UserLogin, UserRead, UserRegister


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
    def _build_token_response(user: User) -> TokenResponse:
        return TokenResponse(
            access_token=create_access_token(str(user.id)),
            refresh_token=create_refresh_token(str(user.id)),
            user=UserRead.model_validate(user),
        )
