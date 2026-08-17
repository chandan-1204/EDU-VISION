"""
app/main.py
-----------

Main FastAPI application for EDU VISION.
"""

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import settings
from app.database.database import check_database_connection, engine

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
    else:
        logger.warning("Database connection failed.")

    yield

    logger.info("Shutting down application...")
    engine.dispose()
    logger.info("Shutdown complete.")


# ---------------------------------------------------------------------
# Application Factory
# ---------------------------------------------------------------------

def create_application() -> FastAPI:

    application = FastAPI(
        title=settings.PROJECT_NAME,
        description=settings.PROJECT_DESCRIPTION,
        version=settings.API_VERSION,
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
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
# Middleware
# ---------------------------------------------------------------------

@app.middleware("http")
async def add_process_time_header(
    request: Request,
    call_next,
):
    start = time.perf_counter()

    response = await call_next(request)

    elapsed = time.perf_counter() - start

    response.headers["X-Process-Time"] = f"{elapsed:.4f}s"

    return response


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
# Health
# ---------------------------------------------------------------------

@app.get("/health", tags=["Meta"])
async def health():

    db = check_database_connection()

    return JSONResponse(
        status_code=(
            status.HTTP_200_OK
            if db
            else status.HTTP_503_SERVICE_UNAVAILABLE
        ),
        content={
            "status": "healthy" if db else "unhealthy",
            "database": db,
        },
    )