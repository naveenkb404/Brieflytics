from fastapi import APIRouter, Body, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    ACCESS_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    get_current_user,
)
from app.core.config import settings
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    RefreshTokenRequest,
    TokenResponse,
    UserLogin,
    UserRead,
    UserRegister,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _cookie_security_flags() -> tuple[bool, str]:
    is_secure = (
        settings.COOKIE_SECURE
        if settings.COOKIE_SECURE is not None
        else settings.ENVIRONMENT.lower() == "production"
    )
    samesite = "none" if is_secure else "lax"
    return is_secure, samesite


def _set_auth_cookies(response: Response, token_data: TokenResponse) -> None:
    is_secure, samesite = _cookie_security_flags()
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=token_data.access_token,
        httponly=True,
        secure=is_secure,
        samesite=samesite,
        path="/",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token_data.refresh_token,
        httponly=True,
        secure=is_secure,
        samesite=samesite,
        path="/api/v1/auth",
        max_age=7 * 24 * 60 * 60,
    )


def _clear_auth_cookies(response: Response) -> None:
    is_secure, samesite = _cookie_security_flags()
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        path="/",
        secure=is_secure,
        samesite=samesite,
    )
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/api/v1/auth",
        secure=is_secure,
        samesite=samesite,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegister,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Register a new user account, set HttpOnly session cookies, and return tokens."""
    token_data = await AuthService(db).register(payload)
    _set_auth_cookies(response, token_data)
    return token_data


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate an existing user, set HttpOnly session cookies, and return tokens."""
    token_data = await AuthService(db).login(payload)
    _set_auth_cookies(response, token_data)
    return token_data


@router.post("/demo-login", response_model=TokenResponse)
async def demo_login(
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate the preconfigured judge demo account and set HttpOnly session cookies."""
    token_data = await AuthService(db).demo_login()
    _set_auth_cookies(response, token_data)
    return token_data


@router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)) -> UserRead:
    """Return the authenticated user's profile."""
    return UserRead.model_validate(current_user)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = Body(default=None),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Issue a new access/refresh token pair from a refresh token body or HttpOnly cookie."""
    token = (
        payload.refresh_token
        if payload is not None and payload.refresh_token
        else request.cookies.get(REFRESH_COOKIE_NAME)
    )
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token was not provided.",
        )
    token_data = await AuthService(db).refresh(token)
    _set_auth_cookies(response, token_data)
    return token_data


@router.post("/logout")
async def logout(response: Response) -> dict[str, str]:
    """Clear HttpOnly authentication cookies."""
    _clear_auth_cookies(response)
    return {"message": "Logged out successfully."}
