"""
app/core/storage/__init__.py
----------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Package entrypoint and factory for FileStorage providers.
"""

from __future__ import annotations

from typing import Optional

from app.core.config import settings
from app.core.storage.base import FileStorage, StorageObjectMetadata
from app.core.storage.keys import (
    build_artifact_storage_key,
    build_document_storage_key,
    build_figure_storage_key,
    is_safe_storage_key,
    sanitize_key_segment,
)
from app.core.storage.local import LocalFileStorage
from app.core.storage.s3 import S3FileStorage

__all__ = [
    "FileStorage",
    "StorageObjectMetadata",
    "LocalFileStorage",
    "S3FileStorage",
    "get_file_storage",
    "reset_file_storage",
    "build_document_storage_key",
    "build_figure_storage_key",
    "build_artifact_storage_key",
    "is_safe_storage_key",
    "sanitize_key_segment",
]

_STORAGE_INSTANCE: Optional[FileStorage] = None


def get_file_storage() -> FileStorage:
    """
    Return the singleton FileStorage instance configured via application settings.
    """
    global _STORAGE_INSTANCE
    if _STORAGE_INSTANCE is None:
        backend = (settings.STORAGE_BACKEND or "local").lower().strip()
        if backend == "s3":
            _STORAGE_INSTANCE = S3FileStorage()
        else:
            _STORAGE_INSTANCE = LocalFileStorage()
    return _STORAGE_INSTANCE


def reset_file_storage(storage: Optional[FileStorage] = None) -> None:
    """
    Reset or override the active storage provider singleton (used in test fixtures).
    """
    global _STORAGE_INSTANCE
    _STORAGE_INSTANCE = storage
