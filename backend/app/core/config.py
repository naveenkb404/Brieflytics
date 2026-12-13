from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    APP_NAME: str = "BriefReady API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/briefready"

    # Security / JWT & Cookies
    SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    COOKIE_SECURE: bool | None = None

    # Judge Demo Account (configured via backend environment variables only)
    DEMO_USER_EMAIL: str = ""
    DEMO_USER_PASSWORD: str = ""

    # Google OAuth 2.0 / OpenID Connect (configured via backend environment variables only)
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = ""

    # AI Provider
    AI_API_KEY: str = ""
    AI_MODEL: str = "gemini-2.5-flash"
    AI_API_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    AI_TIMEOUT_SECONDS: float = 30.0
    AI_MAX_RETRIES: int = 2
    AI_RATE_LIMIT_REQUESTS: int = 10
    AI_RATE_LIMIT_WINDOW_SECONDS: int = 60

    # CORS & Request Limits
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = ""
    MAX_REQUEST_BODY_BYTES: int = 1_048_576  # 1 MB

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()


settings = get_settings()
