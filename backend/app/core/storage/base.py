"""
app/core/storage/base.py
------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Abstract Base Class and Metadata schema for vendor-neutral FileStorage.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Iterator, Optional


@dataclass(frozen=True)
class StorageObjectMetadata:
    """Standardized metadata for a stored object."""
    key: str
    size_bytes: int
    content_type: str
    checksum_sha256: Optional[str] = None
    last_modified: Optional[datetime] = None
    storage_backend: str = "local"


class FileStorage(abc.ABC):
    """
    Abstract file and object storage provider interface.

    Supports local filesystem and S3-compatible cloud object storage
    without tight coupling to vendor-specific APIs.
    """

    @property
    @abc.abstractmethod
    def backend_name(self) -> str:
        """Name of the active storage backend ('local', 's3', etc.)."""
        ...

    @abc.abstractmethod
    def put(
        self,
        key: str,
        data: bytes | BinaryIO,
        content_type: Optional[str] = None,
        checksum_sha256: Optional[str] = None,
    ) -> StorageObjectMetadata:
        """
        Store an object at the given key.

        :param key: Safe, relative storage key.
        :param data: Byte sequence or open binary stream.
        :param content_type: Optional MIME type (e.g. 'application/pdf').
        :param checksum_sha256: Optional precomputed SHA-256 hex digest.
        :return: StorageObjectMetadata.
        """
        ...

    @abc.abstractmethod
    def get(self, key: str) -> bytes:
        """
        Retrieve complete object bytes for the given key.

        :raises FileNotFoundError: If the object does not exist.
        """
        ...

    @abc.abstractmethod
    def open_stream(self, key: str) -> BinaryIO | Iterator[bytes]:
        """
        Open a binary stream or chunk iterator for large file streaming.

        :raises FileNotFoundError: If the object does not exist.
        """
        ...

    @abc.abstractmethod
    def exists(self, key: str) -> bool:
        """Return True if an object exists at the given key."""
        ...

    @abc.abstractmethod
    def delete(self, key: str) -> bool:
        """
        Delete the object at the given key.
        Returns True if deleted, False if it did not exist.
        """
        ...

    @abc.abstractmethod
    def delete_prefix(self, prefix: str) -> int:
        """
        Delete all objects matching the given key prefix.
        Returns count of deleted objects.
        """
        ...

    @abc.abstractmethod
    def get_metadata(self, key: str) -> Optional[StorageObjectMetadata]:
        """Return object metadata if exists, otherwise None."""
        ...

    @abc.abstractmethod
    def generate_signed_url(
        self,
        key: str,
        expires_in_seconds: int = 3600,
    ) -> str:
        """
        Generate a short-lived, pre-signed URL to safely access the object.
        """
        ...

    @abc.abstractmethod
    def copy(self, source_key: str, destination_key: str) -> StorageObjectMetadata:
        """Copy an object from source_key to destination_key."""
        ...

    def get_local_path(self, key: str) -> Optional[Path]:
        """
        Return local filesystem Path if directly available on this backend,
        or None if running on remote object storage.
        """
        return None
