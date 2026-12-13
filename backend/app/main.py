import logging
from contextlib import asynccontextmanager
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.deps import ACCESS_COOKIE_NAME, REFRESH_COOKIE_NAME
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.security import validate_production_security
from app.database.session import close_db_connections

configure_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Manage application startup and graceful shutdown."""
    validate_production_security()
    logger.info("Starting %s (%s)", settings.APP_NAME, settings.ENVIRONMENT)
    yield
    await close_db_connections()
    logger.info("Shut down %s and closed database connections", settings.APP_NAME)


def _extract_origin(url_value: str) -> str | None:
    parsed = urlparse(url_value.strip())
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}".lower()
    return None


def get_allowed_origins() -> list[str]:
    extra_origins = [
        origin.strip()
        for origin in settings.CORS_ORIGINS.split(",")
        if origin.strip()
    ]
    raw = [
        settings.FRONTEND_URL,
        "https://www.brieflytics.xyz",
        "https://brieflytics.xyz",
        "https://brieflytics-gamma.vercel.app",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        *extra_origins,
    ]
    normalized: set[str] = set()
    for item in raw:
        origin = _extract_origin(item)
        if origin:
            normalized.add(origin)
    return sorted(normalized)


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Backend foundation for BriefReady — transforms unstructured client project "
            "requests into structured, evidence-backed project briefs."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    allowed_origins = get_allowed_origins()
    allowed_origin_set = set(allowed_origins)

    @app.middleware("http")
    async def csrf_origin_protection(request: Request, call_next):
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin_header = request.headers.get("origin")
            referer_header = request.headers.get("referer")

            if origin_header is not None:
                parsed_origin = _extract_origin(origin_header)
                if not parsed_origin or parsed_origin not in allowed_origin_set:
                    return JSONResponse(
                        status_code=403,
                        content={
                            "error": {
                                "type": "csrf_error",
                                "status_code": 403,
                                "detail": "CSRF validation failed: untrusted Origin.",
                            }
                        },
                    )
            elif referer_header is not None:
                parsed_referer = _extract_origin(referer_header)
                if not parsed_referer or parsed_referer not in allowed_origin_set:
                    return JSONResponse(
                        status_code=403,
                        content={
                            "error": {
                                "type": "csrf_error",
                                "status_code": 403,
                                "detail": "CSRF validation failed: untrusted Referer.",
                            }
                        },
                    )
            else:
                has_session_cookie = bool(
                    request.cookies.get(ACCESS_COOKIE_NAME)
                    or request.cookies.get(REFRESH_COOKIE_NAME)
                )
                has_bearer = (
                    request.headers.get("authorization", "")
                    .lower()
                    .startswith("bearer ")
                )
                sec_fetch_site = request.headers.get("sec-fetch-site", "").lower()

                if (has_session_cookie and not has_bearer) or (
                    sec_fetch_site and sec_fetch_site != "same-origin"
                ):
                    return JSONResponse(
                        status_code=403,
                        content={
                            "error": {
                                "type": "csrf_error",
                                "status_code": 403,
                                "detail": "CSRF validation failed: missing Origin or Referer.",
                            }
                        },
                    )

        return await call_next(request)

    @app.middleware("http")
    async def limit_request_size(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > settings.MAX_REQUEST_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "error": {
                                "type": "payload_too_large",
                                "status_code": 413,
                                "detail": "Request body exceeds maximum allowed size.",
                            }
                        },
                    )
            except ValueError:
                pass
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.get("/health", tags=["Health"], summary="Service health check")
    async def health_check() -> dict[str, str]:
        """Return service health and version metadata."""
        return {
            "status": "healthy",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
        }

    app.include_router(api_router, prefix="/api/v1", tags=["v1"])

    return app


app = create_application()
