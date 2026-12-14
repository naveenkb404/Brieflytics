from urllib.parse import urlencode

from fastapi import APIRouter, Body, Depends, File, HTTPException, Query, Request, Response, UploadFile, status
from fastapi.responses import RedirectResponse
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
    UserProfileUpdate,
    UserRead,
    UserRegister,
)
from app.services.auth_service import AuthService
from app.services.google_oauth_service import (
    OAUTH_STATE_COOKIE_NAME,
    OAUTH_STATE_TTL_MINUTES,
    build_google_authorization_request,
    exchange_code_for_tokens,
    validate_google_oauth_state,
    verify_google_id_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _cookie_security_flags() -> tuple[bool, str]:
    is_secure = (
        settings.COOKIE_SECURE
        if settings.COOKIE_SECURE is not None
        else settings.ENVIRONMENT.lower() == "production"
    )
    return is_secure, "lax"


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


@router.patch("/me", response_model=UserRead)
async def update_me(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """Update the authenticated user's display name or verified email."""
    return await AuthService(db).update_profile(current_user, payload)


@router.post("/me/avatar", response_model=UserRead)
async def upload_my_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """Upload and validate a profile photo (PNG, JPEG, or WebP, max 512 KB)."""
    raw_bytes = await file.read(512 * 1024 + 1)
    return await AuthService(db).update_avatar(current_user, raw_bytes, file.content_type)


@router.delete("/me/avatar", response_model=UserRead)
async def delete_my_avatar(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """Remove the authenticated user's profile photo."""
    return await AuthService(db).remove_avatar(current_user)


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


def _clear_oauth_state_cookie(response: Response) -> None:
    is_secure, samesite = _cookie_security_flags()
    response.delete_cookie(
        key=OAUTH_STATE_COOKIE_NAME,
        path="/api/v1/auth/google",
        secure=is_secure,
        samesite=samesite,
    )


def _oauth_error_redirect(error_code: str) -> RedirectResponse:
    query = urlencode({"error": error_code})
    resp = RedirectResponse(
        url=f"/signin?{query}",
        status_code=status.HTTP_302_FOUND,
    )
    _clear_oauth_state_cookie(resp)
    return resp


@router.get("/google/login")
async def google_login(
    next: str | None = Query(default="/workspace"),
) -> RedirectResponse:
    """Start Google OAuth 2.0 Authorization Code + PKCE flow."""
    try:
        auth_url, signed_state_cookie = build_google_authorization_request(next)
    except HTTPException:
        return _oauth_error_redirect("google_auth_failed")
    is_secure, samesite = _cookie_security_flags()
    resp = RedirectResponse(url=auth_url, status_code=status.HTTP_302_FOUND)
    resp.set_cookie(
        key=OAUTH_STATE_COOKIE_NAME,
        value=signed_state_cookie,
        httponly=True,
        secure=is_secure,
        samesite=samesite,
        path="/api/v1/auth/google",
        max_age=OAUTH_STATE_TTL_MINUTES * 60,
    )
    return resp


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    """Handle Google OAuth callback, verify state + PKCE + ID token, and issue session cookies."""
    if error:
        if error == "access_denied":
            return _oauth_error_redirect("google_access_denied")
        return _oauth_error_redirect("google_auth_failed")

    if not code:
        return _oauth_error_redirect("google_auth_failed")

    raw_state_cookie = request.cookies.get(OAUTH_STATE_COOKIE_NAME)
    try:
        oauth_ctx = validate_google_oauth_state(raw_state_cookie, state)
        token_payload = await exchange_code_for_tokens(
            code=code, code_verifier=oauth_ctx["code_verifier"]
        )
        claims = await verify_google_id_token(
            id_token=token_payload["id_token"],
            expected_nonce=oauth_ctx["nonce"],
        )
        token_data = await AuthService(db).authenticate_google_user(
            sub=str(claims.get("sub") or ""),
            email=str(claims.get("email") or ""),
            email_verified=claims.get("email_verified") is True,
            name=claims.get("name"),
        )
    except HTTPException as exc:
        if exc.status_code == status.HTTP_409_CONFLICT:
            return _oauth_error_redirect("account_exists_use_password")
        if exc.status_code == status.HTTP_403_FORBIDDEN:
            return _oauth_error_redirect("google_email_unverified")
        if "oauth state session expired" in str(exc.detail).lower():
            return _oauth_error_redirect("oauth_state_expired")
        return _oauth_error_redirect("google_auth_failed")

    resp = RedirectResponse(
        url=oauth_ctx["next"],
        status_code=status.HTTP_302_FOUND,
    )
    _clear_oauth_state_cookie(resp)
    _set_auth_cookies(resp, token_data)
    return resp
