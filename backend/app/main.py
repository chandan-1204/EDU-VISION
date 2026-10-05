"""
app/main.py
-----------

Main FastAPI application for EDU VISION.
Phase 44: Hardened security headers, global 500 error masking,
environment-driven OpenAPI/docs toggling, and dedicated liveness/readiness probes.
Phase 52: VectorStore and FileStorage readiness checks.
"""

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
import uuid
from sqlalchemy import select

from app.api.router import api_router
from app.core.config import settings
from app.core.redis_client import close_redis_client
from app.database.database import check_database_connection, engine, SessionLocal
from app.database.models.institution import Institution

# ---------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s...", settings.PROJECT_NAME)

    if check_database_connection():
        logger.info("Database connected.")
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
                    logger.info("Auto-seeded default institution 'SZ' (Sampoorna Institute of Technology and Research).")
            # Auto-seed verified default administrators
            from app.database.seed_admins import seed_default_admins
            seed_default_admins()
            # Auto-seed default academic structure (departments, years, semesters, subjects)
            from app.database.seed_academic import seed_academic_structure
            seed_academic_structure()
        except Exception as e:
            logger.warning("Could not auto-seed default institutions, administrators, or academic structure: %s", e)
    else:
        logger.warning("Database connection failed.")

    yield

    logger.info("Shutting down application...")
    close_redis_client()
    engine.dispose()
    logger.info("Shutdown complete.")


# ---------------------------------------------------------------------
# Application Factory
# ---------------------------------------------------------------------

def create_application() -> FastAPI:
    # Disable docs and openapi in production unless explicitly enabled via DEBUG
    openapi_url = settings.openapi_url
    docs_url = "/docs" if (settings.DEBUG or not settings.is_production) else None
    redoc_url = "/redoc" if (settings.DEBUG or not settings.is_production) else None

    application = FastAPI(
        title=settings.PROJECT_NAME,
        description=settings.PROJECT_DESCRIPTION,
        version=settings.API_VERSION,
        openapi_url=openapi_url,
        docs_url=docs_url,
        redoc_url=redoc_url,
        lifespan=lifespan,
    )

    # -------------------------------------------------------------
    # CORS
    # -------------------------------------------------------------

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )

    # -------------------------------------------------------------
    # API Routers
    # -------------------------------------------------------------

    application.include_router(
        api_router,
        prefix=settings.API_V1_PREFIX,
    )

    # -------------------------------------------------------------
    # Static Files — serve uploads directory (diagrams, PDFs)
    # -------------------------------------------------------------
    uploads_path = Path(settings.UPLOAD_DIR)
    uploads_path.mkdir(parents=True, exist_ok=True)

    application.mount(
        "/uploads",
        StaticFiles(directory=str(uploads_path), check_dir=False),
        name="uploads",
    )

    return application


# ---------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------

app = create_application()


# ---------------------------------------------------------------------
# Middleware: Timing & Security Headers
# ---------------------------------------------------------------------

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
    response.headers["X-XSS-Protection"] = "1; mode=block"

    return response


# ---------------------------------------------------------------------
# Global Error Masking Handler
# ---------------------------------------------------------------------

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
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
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


# ---------------------------------------------------------------------
# Root
# ---------------------------------------------------------------------

@app.get("/", tags=["Meta"])
async def root():
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "application": settings.PROJECT_NAME,
            "version": settings.API_VERSION,
            "status": "running",
            "docs": "/docs",
        },
    )


# ---------------------------------------------------------------------
# Health & Readiness Probes
# ---------------------------------------------------------------------

@app.get("/health", tags=["Meta"], summary="Liveness probe")
async def health():
    """
    Liveness probe to confirm that the web application process is active.
    """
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
    Readiness probe to confirm downstream database, vector store, and storage readiness for traffic.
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

    # Check vector store health
    vector_healthy = True
    try:
        from app.ai.vector_store import get_vector_store
        vector_healthy = get_vector_store().health_check()
    except Exception as exc:
        logger.warning("Vector store readiness check failed: %s", exc)
        vector_healthy = False

    # Check file storage health
    storage_healthy = True
    try:
        from app.core.storage import get_file_storage
        storage = get_file_storage()
        if storage.backend_name == "local":
            storage_healthy = Path(settings.UPLOAD_DIR).exists()
        elif storage.backend_name == "s3":
            storage_healthy = True
    except Exception as exc:
        logger.warning("Storage readiness check failed: %s", exc)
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