"""
app/main.py
-----------

Main FastAPI application for EDU VISION.
Hardened with:
  - Opt-in development-only seeding (no hardcoded admin password resets)
  - Strict production CORS & security headers (CSP, HSTS, Permissions-Policy)
  - Removed unauthenticated /uploads static mount
  - Redis Pub/Sub real-time WebSocket notification listener lifecycle
  - Global 500 error masking and liveness/readiness probes
"""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.notifications.ws_manager import notification_ws_manager
from app.api.router import api_router
from app.core.config import settings
from app.core.redis_client import close_redis_client
from app.database.database import SessionLocal, check_database_connection, engine
from app.database.models.institution import Institution

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s (env=%s)...", settings.PROJECT_NAME, settings.ENVIRONMENT)

    # Register main event loop & start Redis Pub/Sub subscriber for multi-instance WS notifications
    import asyncio
    notification_ws_manager.set_loop(asyncio.get_running_loop())
    notification_ws_manager.start_redis_listener()

    if check_database_connection():
        logger.info("Database connected.")
        # Auto-seeding is strictly opt-in for local development only
        if settings.is_development and settings.AUTO_SEED:
            try:
                with SessionLocal() as db:
                    existing_sz = db.execute(
                        select(Institution).where(Institution.code == "SZ")
                    ).scalar_one_or_none()
                    if not existing_sz:
                        sz_inst = Institution(
                            id=uuid.UUID("61ffdc5b-3ba8-4b42-9d9a-396c2b30c30d"),
                            code="SZ",
                            name="Sampoorna Institute of Technology and Research",
                            is_active=True,
                        )
                        db.add(sz_inst)
                        db.commit()
                        logger.info("Auto-seeded development institution 'SZ'.")
                from app.database.seed_admins import seed_default_admins
                seed_default_admins()
                from app.database.seed_academic import seed_academic_structure
                seed_academic_structure()
            except Exception as e:
                logger.warning("Development auto-seed skipped/failed: %s", type(e).__name__)
    else:
        logger.warning("Database connection failed.")

    yield

    logger.info("Shutting down application...")
    await notification_ws_manager.stop_redis_listener()
    close_redis_client()
    engine.dispose()
    logger.info("Shutdown complete.")


def create_application() -> FastAPI:
    docs_url = "/docs" if settings.docs_enabled else None
    redoc_url = "/redoc" if settings.docs_enabled else None

    application = FastAPI(
        title=settings.PROJECT_NAME,
        description=settings.PROJECT_DESCRIPTION,
        version=settings.API_VERSION,
        openapi_url=settings.openapi_url,
        docs_url=docs_url,
        redoc_url=redoc_url,
        lifespan=lifespan,
    )

    # -------------------------------------------------------------
    # CORS — strict allowlist in production; optional LAN regex only in dev
    # -------------------------------------------------------------
    cors_kwargs: dict = {
        "allow_origins": settings.CORS_ORIGINS,
        "allow_credentials": settings.CORS_ALLOW_CREDENTIALS,
        "allow_methods": settings.CORS_ALLOW_METHODS,
        "allow_headers": settings.CORS_ALLOW_HEADERS,
    }
    if settings.ALLOW_LAN_CORS_DEV and not settings.is_production:
        cors_kwargs["allow_origin_regex"] = (
            r"^https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|"
            r"192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?$"
            r"|^capacitor://localhost$"
        )

    application.add_middleware(CORSMiddleware, **cors_kwargs)

    # -------------------------------------------------------------
    # API Routers
    # NOTE: Public unauthenticated /uploads StaticFiles mount has been
    # removed to enforce document ACL, visibility, and tenant isolation.
    # All document & diagram downloads flow through authorized/signed routes.
    # -------------------------------------------------------------
    application.include_router(
        api_router,
        prefix=settings.API_V1_PREFIX,
    )

    # Ensure local upload directory exists without exposing it publicly
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)

    return application


app = create_application()


@app.middleware("http")
async def add_security_and_timing_headers(
    request: Request,
    call_next,
):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{elapsed:.4f}s"

    # Production security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"

    # Keep Swagger UI usable on /docs & /redoc when docs are enabled
    if request.url.path not in ("/docs", "/redoc", "/openapi.json"):
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"

    if settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catch-all unhandled exception handler that prevents stack traces, internal paths,
    or SQL errors from leaking to external clients in 500 responses.
    """
    if isinstance(exc, StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=getattr(exc, "headers", None),
        )

    if isinstance(exc, RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exc.errors()},
        )

    logger.exception(
        "Unhandled exception during %s %s: %s",
        request.method,
        request.url.path,
        exc,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error. Please try again later."},
    )


@app.get("/", tags=["Meta"])
async def root():
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "application": settings.PROJECT_NAME,
            "version": settings.API_VERSION,
            "status": "running",
            "docs": "/docs" if settings.docs_enabled else None,
        },
    )


@app.get("/health", tags=["Meta"], summary="Liveness probe")
async def health():
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "healthy",
            "version": settings.API_VERSION,
            "environment": settings.ENVIRONMENT,
        },
    )


@app.get("/ready", tags=["Meta"], summary="Readiness probe")
async def readiness(details: bool = False):
    """
    Readiness probe verifying database, vector store, and storage backend health.
    """
    db_connected = check_database_connection()
    if not db_connected:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "database": "unreachable",
            },
        )

    vector_healthy = True
    try:
        from app.ai.vector_store import get_vector_store
        vector_healthy = get_vector_store().health_check()
    except Exception as exc:
        logger.warning("Vector store readiness check failed: %s", type(exc).__name__)
        vector_healthy = False

    storage_healthy = True
    try:
        from app.core.storage import get_file_storage
        storage = get_file_storage()
        if storage.backend_name == "local":
            storage_healthy = Path(settings.UPLOAD_DIR).exists()
        elif storage.backend_name == "s3":
            if hasattr(storage, "client") and hasattr(storage.client, "head_bucket"):
                storage.client.head_bucket(Bucket=storage.bucket_name)
                storage_healthy = True
            else:
                storage_healthy = False
    except Exception as exc:
        logger.warning("Storage readiness check failed: %s", type(exc).__name__)
        storage_healthy = False

    is_ready = db_connected and vector_healthy and storage_healthy

    if details:
        content = {
            "status": "ready" if is_ready else "degraded",
            "database": "connected" if db_connected else "unreachable",
            "vector_store": {
                "backend": settings.VECTOR_STORE_BACKEND,
                "status": "ready" if vector_healthy else "degraded",
            },
            "storage": {
                "backend": settings.STORAGE_BACKEND,
                "status": "ready" if storage_healthy else "degraded",
            },
        }
    else:
        content = {
            "status": "ready" if is_ready else "degraded",
            "database": "connected" if db_connected else "unreachable",
        }

    if not is_ready and settings.is_production:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=content,
        )

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content=content,
    )
