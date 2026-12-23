"""
app/core/storage/local.py
-------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Local filesystem implementation of FileStorage with strict traversal protection.
"""

from __future__ import annotations

import hashlib
import hmac
import mimetypes
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Iterator, Optional
from urllib.parse import quote

from app.core.config import settings
from app.core.security import derive_signing_key
from app.core.storage.base import FileStorage, StorageObjectMetadata
from app.core.storage.keys import is_safe_storage_key


class LocalFileStorage(FileStorage):
    """
    Local filesystem storage provider.

    Rooted at settings.UPLOAD_DIR with strict path traversal guards.
    Retains full compatibility with offline, development, and single-instance deployments.
    """

    def __init__(self, root_dir: Optional[str | Path] = None) -> None:
        self.root_path = Path(root_dir or settings.UPLOAD_DIR).resolve()
        self.root_path.mkdir(parents=True, exist_ok=True)

    @property
    def backend_name(self) -> str:
        return "local"

    def _resolve_safe_path(self, key: str) -> Path:
        """
        Resolve storage key to absolute filesystem path and guarantee
        that the target path remains strictly within self.root_path.
        """
        if not key or not is_safe_storage_key(key):
            raise ValueError(f"Insecure or invalid storage key: '{key}'")

        target_path = (self.root_path / key).resolve()

        # Strict root containment verification
        try:
            target_path.relative_to(self.root_path)
        except ValueError:
            raise ValueError(f"Path traversal detected: '{key}' escapes root storage directory.")

        return target_path

    def put(
        self,
        key: str,
        data: bytes | BinaryIO,
        content_type: Optional[str] = None,
        checksum_sha256: Optional[str] = None,
    ) -> StorageObjectMetadata:
        target_path = self._resolve_safe_path(key)
        target_path.parent.mkdir(parents=True, exist_ok=True)

        hasher = hashlib.sha256()
        total_bytes = 0

        # Temporary file for atomic write
        temp_path = target_path.with_suffix(f"{target_path.suffix}.tmp_{os.getpid()}_{int(time.time()*1000)}")

        try:
            with open(temp_path, "wb") as f:
                if isinstance(data, (bytes, bytearray)):
                    f.write(data)
                    hasher.update(data)
                    total_bytes = len(data)
                else:
                    chunk_size = 64 * 1024
                    while True:
                        chunk = data.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        hasher.update(chunk)
                        total_bytes += len(chunk)

            # Atomic replace
            os.replace(temp_path, target_path)
        finally:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass

        computed_checksum = hasher.hexdigest()
        if checksum_sha256 and checksum_sha256 != computed_checksum:
            target_path.unlink(missing_ok=True)
            raise ValueError(
                f"Checksum mismatch for '{key}': expected {checksum_sha256}, got {computed_checksum}"
            )

        resolved_mime = content_type or mimetypes.guess_type(target_path.name)[0] or "application/octet-stream"

        return StorageObjectMetadata(
            key=key,
            size_bytes=total_bytes,
            content_type=resolved_mime,
            checksum_sha256=computed_checksum,
            last_modified=datetime.now(timezone.utc),
            storage_backend=self.backend_name,
        )

    def get(self, key: str) -> bytes:
        target_path = self._resolve_safe_path(key)
        if not target_path.is_file():
            raise FileNotFoundError(f"Storage object not found: '{key}'")
        return target_path.read_bytes()

    def open_stream(self, key: str) -> BinaryIO:
        target_path = self._resolve_safe_path(key)
        if not target_path.is_file():
            raise FileNotFoundError(f"Storage object not found: '{key}'")
        return open(target_path, "rb")

    def exists(self, key: str) -> bool:
        try:
            target_path = self._resolve_safe_path(key)
            return target_path.is_file()
        except ValueError:
            return False

    def delete(self, key: str) -> bool:
        try:
            target_path = self._resolve_safe_path(key)
            if target_path.is_file():
                target_path.unlink()
                return True
            return False
        except ValueError:
            return False

    def delete_prefix(self, prefix: str) -> int:
        clean_prefix = prefix.lstrip("/\\ ").strip()
        if not clean_prefix or not is_safe_storage_key(clean_prefix.rstrip("/")):
            return 0

        target_dir = (self.root_path / clean_prefix).resolve()
        try:
            target_dir.relative_to(self.root_path)
        except ValueError:
            return 0

        deleted_count = 0
        if target_dir.is_dir():
            for root, _, files in os.walk(target_dir, topdown=False):
                for f in files:
                    try:
                        os.unlink(os.path.join(root, f))
                        deleted_count += 1
                    except OSError:
                        pass
                try:
                    os.rmdir(root)
                except OSError:
                    pass
        elif target_dir.is_file():
            target_dir.unlink()
            deleted_count = 1

        return deleted_count

    def get_metadata(self, key: str) -> Optional[StorageObjectMetadata]:
        try:
            target_path = self._resolve_safe_path(key)
            if not target_path.is_file():
                return None
            stat = target_path.stat()
            mime = mimetypes.guess_type(target_path.name)[0] or "application/octet-stream"
            return StorageObjectMetadata(
                key=key,
                size_bytes=stat.st_size,
                content_type=mime,
                checksum_sha256=None,
                last_modified=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
                storage_backend=self.backend_name,
            )
        except ValueError:
            return None

    def generate_signed_url(
        self,
        key: str,
        expires_in_seconds: int = 3600,
    ) -> str:
        """
        Generate short-lived HMAC signed URL backed by GET /api/v1/documents/content.
        Uses a domain-separated key derived from SECRET_KEY (not raw JWT secret).
        """
        clean_key = key.lstrip("/\\ ").strip()
        if not is_safe_storage_key(clean_key):
            raise ValueError(f"Insecure or invalid storage key: '{key}'")
        expires_at = int(time.time()) + max(1, int(expires_in_seconds))
        signing_key = derive_signing_key(settings.SECRET_KEY, "signed-url")
        payload = f"{clean_key}:{expires_at}".encode("utf-8")
        sig = hmac.new(signing_key, payload, hashlib.sha256).hexdigest()
        return (
            f"{settings.API_V1_PREFIX}/documents/content"
            f"?key={quote(clean_key, safe='/')}&expires={expires_at}&sig={sig}"
        )

    @staticmethod
    def verify_signed_url(key: str, expires: int, sig: str) -> bool:
        """Constant-time verification of a local signed URL signature and expiration."""
        if not key or not sig or not is_safe_storage_key(key):
            return False
        if int(time.time()) > int(expires):
            return False
        signing_key = derive_signing_key(settings.SECRET_KEY, "signed-url")
        payload = f"{key}:{int(expires)}".encode("utf-8")
        expected = hmac.new(signing_key, payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, sig.strip())

    def copy(self, source_key: str, destination_key: str) -> StorageObjectMetadata:
        src = self._resolve_safe_path(source_key)
        if not src.is_file():
            raise FileNotFoundError(f"Source object not found: '{source_key}'")
        dest = self._resolve_safe_path(destination_key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        return self.get_metadata(destination_key)  # type: ignore

    def get_local_path(self, key: str) -> Optional[Path]:
        """Return absolute Path for safe local key."""
        try:
            return self._resolve_safe_path(key)
        except ValueError:
            return None
