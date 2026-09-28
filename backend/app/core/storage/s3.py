"""
app/core/storage/s3.py
----------------------

Phase 52 — Production File & Vector Storage Infrastructure.
S3-compatible object storage provider (AWS S3, MinIO, Wasabi, DigitalOcean Spaces).
"""

from __future__ import annotations

import hashlib
import io
import mimetypes
from datetime import datetime, timezone
from typing import Any, BinaryIO, Iterator, Optional

from botocore.config import Config
from botocore.exceptions import ClientError

from app.core.config import settings
from app.core.storage.base import FileStorage, StorageObjectMetadata
from app.core.storage.keys import is_safe_storage_key


class S3FileStorage(FileStorage):
    """
    S3-compatible cloud object storage implementation.

    Integrates with AWS S3, MinIO, and other S3-compliant object stores.
    Supports pre-signed URL generation and streamed payload handling.
    """

    def __init__(
        self,
        bucket_name: Optional[str] = None,
        region_name: Optional[str] = None,
        endpoint_url: Optional[str] = None,
        access_key_id: Optional[str] = None,
        secret_access_key: Optional[str] = None,
        signature_version: str = "s3v4",
        client: Optional[Any] = None,
    ) -> None:
        self.bucket_name = bucket_name or settings.S3_BUCKET_NAME or "eduvision-uploads"
        self.region_name = region_name or settings.S3_REGION_NAME or "us-east-1"
        self.endpoint_url = endpoint_url or settings.S3_ENDPOINT_URL
        self.access_key_id = access_key_id or settings.S3_ACCESS_KEY_ID
        self.secret_access_key = secret_access_key or settings.S3_SECRET_ACCESS_KEY
        self.signature_version = signature_version or settings.S3_SIGNATURE_VERSION

        if client is not None:
            self._client = client
        else:
            self._client = self._init_client()

    def _init_client(self) -> Any:
        import boto3
        boto_config = Config(
            signature_version=self.signature_version,
            s3={"addressing_style": "auto"},
        )
        return boto3.client(
            "s3",
            region_name=self.region_name,
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.access_key_id,
            aws_secret_access_key=self.secret_access_key,
            config=boto_config,
        )

    @property
    def client(self) -> Any:
        return self._client

    @property
    def backend_name(self) -> str:
        return "s3"

    def put(
        self,
        key: str,
        data: bytes | BinaryIO,
        content_type: Optional[str] = None,
        checksum_sha256: Optional[str] = None,
    ) -> StorageObjectMetadata:
        clean_key = key.lstrip("/\\ ").strip()
        if not is_safe_storage_key(clean_key):
            raise ValueError(f"Insecure or invalid storage key: '{key}'")

        hasher = hashlib.sha256()

        if isinstance(data, (bytes, bytearray)):
            payload_bytes = bytes(data)
            hasher.update(payload_bytes)
            total_bytes = len(payload_bytes)
            body: BinaryIO | bytes = payload_bytes
        else:
            # Stream/read from file-like object
            content = data.read()
            hasher.update(content)
            total_bytes = len(content)
            body = content

        computed_checksum = hasher.hexdigest()
        if checksum_sha256 and checksum_sha256 != computed_checksum:
            raise ValueError(
                f"Checksum mismatch for '{key}': expected {checksum_sha256}, got {computed_checksum}"
            )

        resolved_mime = content_type or mimetypes.guess_type(clean_key)[0] or "application/octet-stream"

        metadata = {
            "checksum-sha256": computed_checksum,
        }

        self.client.put_object(
            Bucket=self.bucket_name,
            Key=clean_key,
            Body=body,
            ContentType=resolved_mime,
            Metadata=metadata,
        )

        return StorageObjectMetadata(
            key=clean_key,
            size_bytes=total_bytes,
            content_type=resolved_mime,
            checksum_sha256=computed_checksum,
            last_modified=datetime.now(timezone.utc),
            storage_backend=self.backend_name,
        )

    def get(self, key: str) -> bytes:
        clean_key = key.lstrip("/\\ ").strip()
        try:
            resp = self.client.get_object(Bucket=self.bucket_name, Key=clean_key)
            return resp["Body"].read()
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in ("404", "NoSuchKey"):
                raise FileNotFoundError(f"Storage object not found: '{clean_key}'")
            raise

    def open_stream(self, key: str) -> BinaryIO:
        clean_key = key.lstrip("/\\ ").strip()
        try:
            resp = self.client.get_object(Bucket=self.bucket_name, Key=clean_key)
            return resp["Body"]
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in ("404", "NoSuchKey"):
                raise FileNotFoundError(f"Storage object not found: '{clean_key}'")
            raise

    def exists(self, key: str) -> bool:
        clean_key = key.lstrip("/\\ ").strip()
        try:
            self.client.head_object(Bucket=self.bucket_name, Key=clean_key)
            return True
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in ("404", "NoSuchKey"):
                return False
            raise

    def delete(self, key: str) -> bool:
        clean_key = key.lstrip("/\\ ").strip()
        try:
            self.client.delete_object(Bucket=self.bucket_name, Key=clean_key)
            return True
        except ClientError:
            return False

    def delete_prefix(self, prefix: str) -> int:
        clean_prefix = prefix.lstrip("/\\ ").strip()
        if not clean_prefix:
            return 0

        paginator = self.client.get_paginator("list_objects_v2")
        deleted_count = 0

        try:
            for page in paginator.paginate(Bucket=self.bucket_name, Prefix=clean_prefix):
                items = page.get("Contents", [])
                if not items:
                    continue
                delete_keys = [{"Key": obj["Key"]} for obj in items]
                self.client.delete_objects(
                    Bucket=self.bucket_name,
                    Delete={"Objects": delete_keys},
                )
                deleted_count += len(delete_keys)
        except ClientError:
            pass

        return deleted_count

    def get_metadata(self, key: str) -> Optional[StorageObjectMetadata]:
        clean_key = key.lstrip("/\\ ").strip()
        try:
            resp = self.client.head_object(Bucket=self.bucket_name, Key=clean_key)
            checksum = resp.get("Metadata", {}).get("checksum-sha256")
            return StorageObjectMetadata(
                key=clean_key,
                size_bytes=resp.get("ContentLength", 0),
                content_type=resp.get("ContentType", "application/octet-stream"),
                checksum_sha256=checksum,
                last_modified=resp.get("LastModified"),
                storage_backend=self.backend_name,
            )
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in ("404", "NoSuchKey"):
                return None
            raise

    def generate_signed_url(
        self,
        key: str,
        expires_in_seconds: int = 3600,
    ) -> str:
        clean_key = key.lstrip("/\\ ").strip()
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket_name, "Key": clean_key},
            ExpiresIn=expires_in_seconds,
        )

    def copy(self, source_key: str, destination_key: str) -> StorageObjectMetadata:
        src = source_key.lstrip("/\\ ").strip()
        dest = destination_key.lstrip("/\\ ").strip()
        self.client.copy_object(
            Bucket=self.bucket_name,
            CopySource={"Bucket": self.bucket_name, "Key": src},
            Key=dest,
        )
        return self.get_metadata(dest)  # type: ignore
