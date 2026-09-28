"""
app/database/database.py
------------------------
SQLAlchemy 2.0 database configuration for EDU VISION.
"""

import logging
from typing import Generator

from sqlalchemy import MetaData, create_engine, event, text
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# ---------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------
# Naming Convention for Alembic
# ---------------------------------------------------------------------

metadata = MetaData(
    naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }
)

# ---------------------------------------------------------------------
# SQLAlchemy Base
# ---------------------------------------------------------------------


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    metadata = metadata


# ---------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
    echo=settings.DEBUG,
)

# ---------------------------------------------------------------------
# Engine Events
# ---------------------------------------------------------------------


@event.listens_for(engine, "connect")
def _on_connect(dbapi_connection, connection_record):
    """
    Configure every new PostgreSQL connection.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("SET timezone = 'UTC'")
    cursor.close()

    logger.debug("Database connection established.")


# ---------------------------------------------------------------------
# Session Factory
# ---------------------------------------------------------------------

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)

# ---------------------------------------------------------------------
# Dependency
# ---------------------------------------------------------------------


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency for database sessions.
    """

    db = SessionLocal()

    try:
        yield db

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database transaction rolled back.")
        raise

    finally:
        db.close()


from contextlib import contextmanager


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """
    Context manager for database sessions in background jobs and CLI tasks.
    """
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database transaction rolled back.")
        raise
    finally:
        db.close()


# ---------------------------------------------------------------------
# Health Check
# ---------------------------------------------------------------------


def check_database_connection() -> bool:
    """
    Returns True if database is reachable.
    """

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        logger.info("Database connection successful.")
        return True

    except OperationalError:
        logger.exception("Database connection failed.")
        return False


# ---------------------------------------------------------------------
# Engine Helper
# ---------------------------------------------------------------------


def get_engine():
    """
    Returns the SQLAlchemy engine.
    """
    return engine