"""
app/core/config.py
------------------
Centralised application settings for EDU VISION backend.

Settings are loaded from environment variables / .env file via
pydantic-settings (v2).  A single `settings` singleton is exported
so that every module imports from one place.

Usage:
    from app.core.config import settings

    db_url = settings.DATABASE_URL
"""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application-wide settings resolved from environment variables.

    All fields can be overridden via a `.env` file located at the
    backend project root (configured via `model_config` below).
    """

    # ------------------------------------------------------------------ #
    #  Project metadata                                                    #
    # ------------------------------------------------------------------ #
    PROJECT_NAME: str = Field(default="EDU VISION", description="Human-readable application name.")
    PROJECT_DESCRIPTION: str = Field(
        default="AI-powered educational platform backend.",
        description="OpenAPI description shown in /docs.",
    )
    API_VERSION: str = Field(default="v1", description="Current API version prefix (e.g. 'v1').")
    API_V1_PREFIX: str = Field(default="/api/v1", description="Full versioned URL prefix for all routes.")

    # ------------------------------------------------------------------ #
    #  Runtime / server                                                    #
    # ------------------------------------------------------------------ #
    ENVIRONMENT: str = Field(
        default="development",
        description="Application environment: development, testing, staging, production.",
    )
    TESTING: bool = Field(
        default=False,
        description="Set to True during automated test runs to disable rate limits and background tasks.",
    )
    RATE_LIMIT_ENABLED: bool = Field(
        default=True,
        description="Enable rate limiting across sensitive endpoints.",
    )
    RATE_LIMIT_STORAGE: str = Field(
        default="redis",
        description="Rate limiter storage backend: 'redis' or 'memory'. Falls back to memory if redis unavailable.",
    )
    DEBUG: bool = Field(default=False, description="Enable debug mode (verbose errors, auto-reload).")
    HOST: str = Field(default="127.0.0.1", description="Uvicorn bind host.")
    PORT: int = Field(default=8000, description="Uvicorn bind port.")
    UPLOAD_DIR: str = Field(
        default="uploads",
        description="Root directory for uploaded files (PDFs, extracted diagrams).",
    )
    MAX_UPLOAD_SIZE_BYTES: int = Field(
        default=52428800,  # 50 MB
        description="Maximum allowed file upload size in bytes.",
    )

    # ------------------------------------------------------------------ #
    #  Phase 52: File & Vector Storage Infrastructure                     #
    # ------------------------------------------------------------------ #
    STORAGE_BACKEND: str = Field(
        default="local",
        description="Storage backend for documents and artifacts: 'local' or 's3'.",
    )
    S3_BUCKET_NAME: Optional[str] = Field(
        default=None,
        description="S3 bucket name for object storage.",
    )
    S3_REGION_NAME: str = Field(
        default="us-east-1",
        description="S3 region name.",
    )
    S3_ENDPOINT_URL: Optional[str] = Field(
        default=None,
        description="Optional endpoint URL for MinIO, LocalStack, or custom S3-compatible providers.",
    )
    S3_ACCESS_KEY_ID: Optional[str] = Field(
        default=None,
        description="S3 access key ID.",
    )
    S3_SECRET_ACCESS_KEY: Optional[str] = Field(
        default=None,
        description="S3 secret access key.",
    )
    S3_SIGNATURE_VERSION: str = Field(
        default="s3v4",
        description="S3 signature version.",
    )
    S3_PRESIGNED_EXPIRY_SECONDS: int = Field(
        default=3600,
        description="Expiration time in seconds for generated signed object URLs.",
    )

    VECTOR_STORE_BACKEND: str = Field(
        default="chroma",
        description="Vector storage backend: 'chroma' (default/local) or 'pgvector' (production).",
    )
    CHROMA_PERSIST_DIRECTORY: str = Field(
        default="data/chroma",
        description="Directory for local ChromaDB vector persistence.",
    )
    CHROMA_COLLECTION_NAME: str = Field(
        default="edu_vision",
        description="Default Chroma collection name.",
    )
    PGVECTOR_COLLECTION_TABLE: str = Field(
        default="document_chunks",
        description="PostgreSQL table name for pgvector storage.",
    )
    EMBEDDING_DIMENSION: int = Field(
        default=384,
        description="Dimensionality of embeddings (384 for BAAI/bge-small-en-v1.5).",
    )

    # ------------------------------------------------------------------ #
    #  Redis / Distributed Cache                                           #
    # ------------------------------------------------------------------ #
    REDIS_URL: Optional[str] = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL for distributed rate limiting and pub/sub.",
    )
    REDIS_HOST: str = Field(default="localhost", description="Redis server hostname.")
    REDIS_PORT: int = Field(default=6379, description="Redis server port.")
    REDIS_DB: int = Field(default=0, description="Redis database index.")
    REDIS_PASSWORD: Optional[str] = Field(default=None, description="Redis authentication password if required.")
    REDIS_SOCKET_TIMEOUT: float = Field(default=1.0, description="Redis socket read/write timeout in seconds.")
    REDIS_SOCKET_CONNECT_TIMEOUT: float = Field(default=1.0, description="Redis socket connection timeout in seconds.")

    # ------------------------------------------------------------------ #
    #  Security                                                            #
    # ------------------------------------------------------------------ #
    SECRET_KEY: str = Field(
        ...,
        description=(
            "HMAC signing secret – MUST be changed in production. "
            "Generate with: python -c \"import secrets; print(secrets.token_hex(32))\""
        ),
    )
    ALGORITHM: str = Field(default="HS256", description="JWT signing algorithm.")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30, description="JWT access token lifetime in minutes."
    )

    # ------------------------------------------------------------------ #
    #  Enterprise Authentication & SSO (Phase 51)                         #
    # ------------------------------------------------------------------ #
    SSO_ENABLED: bool = Field(
        default=False,
        description="Enable Enterprise Single Sign-On (OIDC / OAuth 2.0).",
    )
    SSO_DEFAULT_PROVIDER: str = Field(
        default="oidc",
        description="Default SSO identity provider identifier (e.g., google, microsoft, oidc).",
    )
    OIDC_ISSUER_URL: Optional[str] = Field(
        default=None,
        description="OIDC discovery / issuer URL (e.g., https://accounts.google.com).",
    )
    OIDC_CLIENT_ID: Optional[str] = Field(
        default=None,
        description="OIDC client ID registered with the enterprise identity provider.",
    )
    OIDC_CLIENT_SECRET: Optional[str] = Field(
        default=None,
        description="OIDC client secret for back-channel authorization code exchange.",
    )
    OIDC_REDIRECT_URI: Optional[str] = Field(
        default=None,
        description="Registered OIDC redirect URI for callback processing.",
    )
    OIDC_SCOPES: str = Field(
        default="openid email profile",
        description="OIDC authorization scopes requested during login.",
    )
    SSO_ALLOW_AUTO_PROVISION: bool = Field(
        default=False,
        description="Allow auto-provisioning of unlinked users matching approved institution domains as STUDENT role.",
    )
    SSO_AUTO_LINK_EXISTING_USERS: bool = Field(
        default=True,
        description="Automatically link external identities to existing local accounts if email is verified and approved.",
    )

    # ------------------------------------------------------------------ #
    #  Database                                                            #
    # ------------------------------------------------------------------ #
    DATABASE_URL: str = Field(
        ...,
        description=(
            "PostgreSQL connection string. "
            "Format: postgresql+psycopg2://user:password@host:port/dbname"
        ),
    )

    # ------------------------------------------------------------------ #
    #  CORS                                                                #
    # ------------------------------------------------------------------ #
    CORS_ORIGINS: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://localhost:5173",
            "http://localhost:8443",
            "http://127.0.0.1:8443",
        ],
        description=(
            "List of allowed CORS origins. "
            "Set to [\"*\"] only in development – never in production."
        ),
    )
    CORS_ALLOW_CREDENTIALS: bool = Field(default=True)
    CORS_ALLOW_METHODS: List[str] = Field(default=["*"])
    CORS_ALLOW_HEADERS: List[str] = Field(default=["*"])

    # ------------------------------------------------------------------ #
    #  Email / SMTP Configuration                                         #
    # ------------------------------------------------------------------ #
    SMTP_HOST: str = Field(default="smtp.gmail.com", description="SMTP server hostname.")
    SMTP_PORT: int = Field(default=587, description="SMTP server port (e.g. 587 for TLS, 465 for SSL).")
    SMTP_USERNAME: Optional[str] = Field(
        default="eduvision2027@gmail.com",
        description="Primary SMTP authentication username/email.",
    )
    SMTP_PASSWORD: Optional[str] = Field(
        default=None,
        description="Primary SMTP authentication password / Google App Password.",
    )
    SMTP_FROM_EMAIL: str = Field(
        default="eduvision2027@gmail.com",
        description="Official sender email address displayed in From header.",
    )
    SMTP_FROM_NAME: str = Field(
        default="EDU VISION",
        description="Official sender display name in From header.",
    )
    SMTP_TLS: bool = Field(default=True, description="Enable STARTTLS encryption.")
    SMTP_FALLBACK_USERNAME: Optional[str] = Field(
        default=None,
        description="Secondary/relay SMTP username for fallback authentication.",
    )
    SMTP_FALLBACK_PASSWORD: Optional[str] = Field(
        default=None,
        description="Secondary/relay SMTP password for fallback authentication.",
    )

    # ------------------------------------------------------------------ #
    #  AI & LLM Provider Configuration (Phase 53: Gemini Integration)    #
    # ------------------------------------------------------------------ #
    GEMINI_API_KEY: Optional[str] = Field(
        default=None,
        description="Google Gemini API key for fast, high-quality cloud LLM generation.",
    )
    GEMINI_MODEL: str = Field(
        default="gemini-3.5-flash-lite",
        description="Gemini model name (e.g., gemini-3.5-flash-lite, gemini-2.5-flash, gemini-2.5-pro).",
    )
    LLM_PROVIDER: str = Field(
        default="auto",
        description="LLM provider: 'auto', 'gemini', or 'ollama'. 'auto' selects gemini if GEMINI_API_KEY is configured, else ollama.",
    )

    # ------------------------------------------------------------------ #
    #  Pydantic-settings v2 configuration                                  #
    # ------------------------------------------------------------------ #
    model_config = SettingsConfigDict(
        # Look for .env relative to the directory where Python is invoked.
        # In practice, uvicorn is started from `backend/`, so this resolves
        # to `backend/.env`.
        env_file=".env",
        env_file_encoding="utf-8",
        # Ignore extra keys in .env so future additions don't break the app.
        extra="ignore",
        # Make field names case-insensitive when reading from env vars.
        case_sensitive=False,
    )

    # ------------------------------------------------------------------ #
    #  Validators                                                          #
    # ------------------------------------------------------------------ #
    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalise_database_url(cls, v: str) -> str:
        """
        SQLAlchemy 2.x requires the ``postgresql+psycopg2://`` dialect prefix.
        Transparently upgrade bare ``postgresql://`` URLs so developers don't
        have to change their .env files.
        """
        if v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+psycopg2://", 1)
        return v

    @field_validator("SECRET_KEY", mode="before")
    @classmethod
    def _warn_weak_secret(cls, v: str) -> str:
        """Warn (but don't block) if the placeholder secret key is still in use."""
        if v in {"CHANGE_THIS_TO_A_RANDOM_SECRET_KEY", "changeme", "secret"}:
            import warnings
            warnings.warn(
                "SECRET_KEY is set to a known placeholder. "
                "Generate a strong secret before deploying to production.",
                stacklevel=2,
            )
        return v

    @model_validator(mode="after")
    def _validate_production_security(self) -> "Settings":
        """Strict production checks against insecure defaults."""
        if self.ENVIRONMENT.lower() == "production":
            weak_keys = {"CHANGE_THIS_TO_A_RANDOM_SECRET_KEY", "changeme", "secret", "password"}
            if self.SECRET_KEY in weak_keys or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "In production mode, SECRET_KEY must be a cryptographically secure string of at least 32 characters."
                )
            if "*" in self.CORS_ORIGINS and self.CORS_ALLOW_CREDENTIALS:
                raise ValueError(
                    "In production mode, CORS_ORIGINS cannot contain wildcard '*' when CORS_ALLOW_CREDENTIALS is enabled."
                )
            if self.SSO_ENABLED:
                if not self.OIDC_ISSUER_URL or not self.OIDC_CLIENT_ID or not self.OIDC_CLIENT_SECRET:
                    raise ValueError(
                        "When SSO_ENABLED is True in production, OIDC_ISSUER_URL, OIDC_CLIENT_ID, and OIDC_CLIENT_SECRET must be configured."
                    )
                if self.OIDC_REDIRECT_URI and not self.OIDC_REDIRECT_URI.startswith("https://"):
                    raise ValueError(
                        "In production mode, OIDC_REDIRECT_URI must use HTTPS."
                    )
            if self.STORAGE_BACKEND.lower() == "s3":
                if not self.S3_BUCKET_NAME or not self.S3_ACCESS_KEY_ID or not self.S3_SECRET_ACCESS_KEY:
                    raise ValueError(
                        "When STORAGE_BACKEND is 's3' in production, S3_BUCKET_NAME, S3_ACCESS_KEY_ID, and S3_SECRET_ACCESS_KEY must be configured."
                    )
        return self

    # ------------------------------------------------------------------ #
    #  Derived helpers                                                     #
    # ------------------------------------------------------------------ #
    @property
    def is_production(self) -> bool:
        """Return True when the app is running in production mode."""
        return self.ENVIRONMENT.lower() == "production" or not self.DEBUG

    @property
    def openapi_url(self) -> str | None:
        """
        Disable OpenAPI schema endpoint in production to reduce attack surface.
        Set DEBUG=True (or override directly) to re-enable it.
        """
        return "/openapi.json" if self.DEBUG else None


# --------------------------------------------------------------------------- #
#  Singleton                                                                   #
# --------------------------------------------------------------------------- #

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached Settings instance.

    Using ``lru_cache`` ensures the .env file is parsed only once per process,
    which is important for performance in async applications.

    For unit tests, call ``get_settings.cache_clear()`` before each test that
    needs a fresh environment.
    """
    return Settings()


# Module-level singleton – import this everywhere.
settings: Settings = get_settings()