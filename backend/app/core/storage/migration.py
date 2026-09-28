"""
app/core/storage/migration.py
------------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Idempotent, resumable, and safe file migration service.
Migrates existing local filesystem documents and figures to target FileStorage (e.g. S3).
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.storage.base import FileStorage
from app.core.storage.keys import (
    build_document_storage_key,
    build_figure_storage_key,
)
from app.database.models.document import Document

logger = logging.getLogger(__name__)


class FileMigrationService:
    """
    Manages safe, idempotent migration from legacy local filesystem storage
    to production object storage.
    """

    def __init__(self, target_storage: FileStorage) -> None:
        self.target_storage = target_storage

    def calculate_checksum(self, file_path: Path) -> str:
        """Compute SHA-256 checksum for a file on disk."""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(64 * 1024):
                hasher.update(chunk)
        return hasher.hexdigest()

    def migrate_document(
        self,
        db: Session,
        document: Document,
        dry_run: bool = False,
        keep_local: bool = True,
    ) -> dict[str, Any]:
        """
        Migrate a single document to target storage.

        - Verifies local file existence
        - Computes and verifies SHA-256 checksum
        - Transmits to target storage
        - Verifies target presence and integrity
        - Updates PostgreSQL metadata
        - Migrates associated textbook diagrams/figures
        """
        # Determine source local path
        source_path: Optional[Path] = None
        if document.file_path:
            p = Path(document.file_path)
            if p.is_file():
                source_path = p

        if not source_path and document.storage_key:
            from app.core.storage.local import LocalFileStorage
            local_store = LocalFileStorage()
            p = local_store.get_local_path(document.storage_key)
            if p and p.is_file():
                source_path = p

        if not source_path or not source_path.is_file():
            # If already migrated and target exists, report already migrated
            if (
                document.storage_key
                and self.target_storage.exists(document.storage_key)
                and document.storage_status == "MIGRATED"
            ):
                return {
                    "document_id": str(document.id),
                    "status": "ALREADY_MIGRATED",
                    "storage_key": document.storage_key,
                }
            return {
                "document_id": str(document.id),
                "status": "FAILED",
                "error": f"Source local file not found for document {document.id}",
            }

        # Calculate checksum
        sha256_checksum = self.calculate_checksum(source_path)

        # Build target key
        target_key = document.storage_key or build_document_storage_key(
            college_id=document.college_id,
            document_id=document.id,
            filename="original.pdf",
        )

        if dry_run:
            return {
                "document_id": str(document.id),
                "status": "DRY_RUN",
                "source_path": str(source_path),
                "target_key": target_key,
                "file_size": source_path.stat().st_size,
                "checksum": sha256_checksum,
            }

        # Check if already present with matching checksum in target
        if self.target_storage.exists(target_key):
            meta = self.target_storage.get_metadata(target_key)
            if meta and meta.checksum_sha256 == sha256_checksum:
                # Already present and verified
                document.storage_backend = self.target_storage.backend_name
                document.storage_key = target_key
                document.checksum = sha256_checksum
                document.storage_status = "MIGRATED"
                db.commit()
                return {
                    "document_id": str(document.id),
                    "status": "ALREADY_MIGRATED",
                    "storage_key": target_key,
                    "checksum": sha256_checksum,
                }

        # Upload to target storage
        with open(source_path, "rb") as f:
            metadata = self.target_storage.put(
                key=target_key,
                data=f,
                content_type=document.mime_type or "application/pdf",
                checksum_sha256=sha256_checksum,
            )

        # Verify upload
        if not self.target_storage.exists(target_key):
            return {
                "document_id": str(document.id),
                "status": "FAILED",
                "error": f"Failed verification after uploading {target_key}",
            }

        # Update document in PostgreSQL
        document.storage_backend = self.target_storage.backend_name
        document.storage_key = target_key
        document.checksum = sha256_checksum
        document.storage_status = "MIGRATED"
        db.commit()

        # Migrate figures if present
        figures_migrated = self._migrate_figures(document)

        return {
            "document_id": str(document.id),
            "status": "MIGRATED",
            "storage_key": target_key,
            "checksum": sha256_checksum,
            "figures_migrated": figures_migrated,
        }

    def _migrate_figures(self, document: Document) -> int:
        """Migrate extracted diagrams from uploads/diagrams/<doc_id> to target storage."""
        diagram_dir = Path("uploads/diagrams") / str(document.id)
        if not diagram_dir.is_dir():
            return 0

        count = 0
        for fig_path in diagram_dir.glob("*"):
            if fig_path.is_file():
                fig_key = build_figure_storage_key(
                    college_id=document.college_id,
                    document_id=document.id,
                    figure_name=fig_path.name,
                )
                try:
                    with open(fig_path, "rb") as f:
                        self.target_storage.put(
                            key=fig_key,
                            data=f,
                            content_type="image/png",
                        )
                    count += 1
                except Exception as exc:
                    logger.warning("Failed migrating figure '%s': %s", fig_path.name, exc)

        return count

    def migrate_all(
        self,
        db: Session,
        dry_run: bool = False,
        college_id: Optional[UUID] = None,
        limit: Optional[int] = None,
    ) -> dict[str, Any]:
        """
        Batch migrate documents to target storage with summary metrics.
        """
        stmt = select(Document)
        if college_id:
            stmt = stmt.where(Document.college_id == college_id)
        if limit:
            stmt = stmt.limit(limit)

        documents = db.execute(stmt).scalars().all()

        total = len(documents)
        migrated = 0
        already_migrated = 0
        failed = 0
        details = []

        for doc in documents:
            try:
                res = self.migrate_document(db, doc, dry_run=dry_run)
                details.append(res)
                if res["status"] == "MIGRATED":
                    migrated += 1
                elif res["status"] in ("ALREADY_MIGRATED", "DRY_RUN"):
                    already_migrated += 1
                else:
                    failed += 1
            except Exception as exc:
                logger.error("Exception during migration of document %s: %s", doc.id, exc)
                failed += 1
                details.append({
                    "document_id": str(doc.id),
                    "status": "ERROR",
                    "error": str(exc),
                })

        return {
            "total": total,
            "migrated": migrated,
            "already_migrated": already_migrated,
            "failed": failed,
            "dry_run": dry_run,
            "details": details,
        }
