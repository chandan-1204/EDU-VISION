"""
app/api/rag/upload_service.py
-----------------------------

PDF upload service for EDU VISION.
Hardened with:
  - Lazy AI/VectorStore initialization (no import-time model downloads)
  - Strict filename, extension suffix, path traversal, and %PDF- magic-byte validation
  - Role-enforced access_scope & visibility validation (students limited to PRIVATE)
  - Streamed temporary-file upload (prevents full 50 MB RAM buffering)
  - Clean DB rollback & storage cleanup on failures
"""

from __future__ import annotations

import hashlib
import logging
import re
import tempfile
import uuid
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.rag.upload_schema import UploadResponse
from app.core.config import settings
from app.core.roles import AccessScope, UserRole
from app.core.storage import (
    build_document_storage_key,
    get_file_storage,
)
from app.database.models.user import User
from app.database.repositories.document_repository import create_document

logger = logging.getLogger(__name__)

DANGEROUS_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".sh", ".py", ".js", ".php", ".jsp",
    ".dll", ".so", ".bin", ".vbs", ".ps1", ".jar", ".msi",
}
VALID_VISIBILITIES = {"private", "shared", "public"}
PDF_MAGIC_HEADER = b"%PDF-"


class UploadService:
    """
    Handles PDF upload, security validation, and AI indexing.
    """

    def __init__(self) -> None:
        self._splitter = None
        self._embedder = None
        self._vector_store = None

    @property
    def splitter(self):
        if self._splitter is None:
            from app.ai.splitter import DocumentSplitter
            self._splitter = DocumentSplitter()
        return self._splitter

    @property
    def embedder(self):
        if self._embedder is None:
            from app.ai.embedder import Embedder
            self._embedder = Embedder()
        return self._embedder

    @property
    def vector_store(self):
        if self._vector_store is None:
            from app.ai.vector_store import VectorStore
            self._vector_store = VectorStore()
        return self._vector_store

    def upload_pdf(
        self,
        db: Session,
        file: UploadFile,
        current_user: User,
        title: str | None = None,
        subject: str | None = None,
        semester: str | None = None,
        branch: str | None = None,
        module: int | None = None,
        academic_year: str | None = None,
        access_scope: str | None = None,
        visibility: str | None = None,
    ) -> UploadResponse:
        # 1. Filename & Path Traversal Guards
        if not file.filename or not file.filename.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename is required.",
            )

        raw_filename = file.filename.strip()

        if any(pt in raw_filename for pt in ("..", "/", "\\", "\0", "%00")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename: path traversal sequences are prohibited.",
            )

        if raw_filename.startswith("."):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename: hidden files are prohibited.",
            )

        lower_name = raw_filename.lower()
        suffixes = [s.lower() for s in Path(lower_name).suffixes]
        if not suffixes or suffixes[-1] != ".pdf":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are allowed.",
            )

        # Reject double-extension executables (e.g. invoice.exe.pdf) without false-positiving on .json
        if any(ext in DANGEROUS_EXTENSIONS for ext in suffixes[:-1]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Files with executable or script extensions are prohibited.",
            )

        clean_basename = re.sub(r"[^\w\s\.-]", "_", Path(raw_filename).name).strip()
        if not clean_basename or clean_basename.lower() == ".pdf":
            clean_basename = f"document_{uuid.uuid4().hex[:8]}.pdf"

        # 2. Ownership, Access Scope & Visibility Validation
        owner_id: UUID = current_user.id
        role_val = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role).lower()
        owner_type = role_val if role_val in {"student", "teacher", "admin", "super_admin"} else "student"
        college_id = getattr(current_user, "college_id", None)
        is_student = current_user.role == UserRole.STUDENT or role_val == "student"

        if visibility is None:
            resolved_visibility = "private" if is_student else "shared"
        else:
            resolved_visibility = visibility.strip().lower()
            if resolved_visibility not in VALID_VISIBILITIES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid visibility '{visibility}'. Valid: {sorted(VALID_VISIBILITIES)}",
                )
            if is_student and resolved_visibility != "private":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Students may only upload private documents.",
                )

        if access_scope is None:
            resolved_scope = AccessScope.PRIVATE.value if is_student else AccessScope.INSTITUTION.value
        else:
            resolved_scope = access_scope.strip().lower()
            valid_scopes = {s.value for s in AccessScope}
            if resolved_scope not in valid_scopes:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid access_scope '{access_scope}'. Valid: {sorted(valid_scopes)}",
                )
            if is_student and resolved_scope != AccessScope.PRIVATE.value:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Students may only upload documents with private scope.",
                )

        # 3. Stream Upload to Temp File with Size Ceiling, SHA-256 & %PDF- Magic Check
        total_bytes = 0
        max_bytes = settings.MAX_UPLOAD_SIZE_BYTES
        chunk_size = 1024 * 1024  # 1 MB
        hasher = hashlib.sha256()
        first_chunk_checked = False
        staged_temp_path: Path | None = None

        try:
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                staged_temp_path = Path(tmp.name)
                while True:
                    chunk = file.file.read(chunk_size)
                    if not chunk:
                        break
                    if not first_chunk_checked:
                        if not chunk.startswith(PDF_MAGIC_HEADER):
                            raise HTTPException(
                                status_code=status.HTTP_400_BAD_REQUEST,
                                detail="Invalid PDF file content: missing %PDF- header signature.",
                            )
                        first_chunk_checked = True
                    total_bytes += len(chunk)
                    if total_bytes > max_bytes:
                        raise HTTPException(
                            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                            detail=f"File exceeds maximum allowed upload size of {max_bytes // (1024 * 1024)}MB.",
                        )
                    hasher.update(chunk)
                    tmp.write(chunk)

            if total_bytes == 0 or not first_chunk_checked:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Uploaded file is empty or not a valid PDF.",
                )
        except HTTPException:
            if staged_temp_path and staged_temp_path.exists():
                staged_temp_path.unlink(missing_ok=True)
            raise
        except Exception as exc:
            if staged_temp_path and staged_temp_path.exists():
                staged_temp_path.unlink(missing_ok=True)
            logger.error("Failed reading upload file '%s': %s", raw_filename, type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to read uploaded file.",
            )

        sha256_checksum = hasher.hexdigest()

        # 4. Deterministic Object Key & Streamed Storage Put
        doc_id = uuid.uuid4()
        storage_key = build_document_storage_key(
            college_id=college_id,
            document_id=doc_id,
            filename="original.pdf",
        )
        storage = get_file_storage()
        with open(staged_temp_path, "rb") as stream_handle:
            storage.put(
                key=storage_key,
                data=stream_handle,
                content_type="application/pdf",
                checksum_sha256=sha256_checksum,
            )

        # Prefer local storage path when available; otherwise use staged temp file
        local_path = storage.get_local_path(storage_key)
        pdf_path = local_path if (local_path is not None and local_path.exists()) else staged_temp_path
        delete_staged_after = pdf_path != staged_temp_path

        document = None
        try:
            from app.ai.loader import load_pdf
            documents = load_pdf(pdf_path)
            if not documents:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Could not extract text from PDF.",
                )

            total_pages = len(documents)
            chunks = self.splitter.split_documents(documents)
            if not chunks:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No text chunks were generated from PDF.",
                )

            embeddings = self.embedder.embed_documents(chunks)

            unique_storage_name = f"{doc_id.hex}_{clean_basename}"
            document = create_document(
                db,
                document_id=doc_id,
                owner_id=owner_id,
                filename=unique_storage_name,
                original_name=clean_basename,
                file_path=str(pdf_path),
                file_size=total_bytes,
                mime_type="application/pdf",
                title=title or clean_basename,
                subject=subject,
                semester=semester,
                branch=branch,
                module=module,
                academic_year=academic_year,
                owner_type=owner_type,
                visibility=resolved_visibility,
                access_scope=resolved_scope,
                total_pages=total_pages,
                total_chunks=len(chunks),
                college_id=college_id,
                storage_backend=storage.backend_name,
                storage_key=storage_key,
                checksum=sha256_checksum,
                storage_status="STORED",
                processing_status="PROCESSING",
            )

            self.vector_store.add_documents(
                documents=chunks,
                embeddings=embeddings,
                document_id=document.id,
            )

            document.processing_status = "READY"
            db.commit()

        except HTTPException:
            if document is not None:
                try:
                    db.rollback()
                    document.processing_status = "FAILED"
                    db.commit()
                except Exception:
                    db.rollback()
            storage.delete(storage_key)
            raise
        except Exception as exc:
            logger.error("Error processing PDF '%s': %s", raw_filename, type(exc).__name__)
            if document is not None:
                try:
                    db.rollback()
                    document.processing_status = "FAILED"
                    db.commit()
                except Exception:
                    db.rollback()
            storage.delete(storage_key)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error processing PDF contents.",
            )
        finally:
            if delete_staged_after and staged_temp_path and staged_temp_path.exists():
                staged_temp_path.unlink(missing_ok=True)

        # 6. Extract textbook diagrams (non-blocking)
        try:
            from app.ai.diagram_extractor import DiagramExtractor
            extractor = DiagramExtractor()
            diagram_source = pdf_path if pdf_path.exists() else (staged_temp_path if staged_temp_path and staged_temp_path.exists() else None)
            if diagram_source is not None:
                extracted_diagrams = extractor.extract_and_store(
                    pdf_path=diagram_source,
                    document_id=document.id,
                    db=db,
                    source_filename=clean_basename,
                )
                logger.info(
                    "Diagram extraction for '%s': %d figure(s) found.",
                    clean_basename,
                    len(extracted_diagrams),
                )
        except Exception as exc:
            logger.warning(
                "Diagram extraction failed for '%s' (non-critical): %s",
                clean_basename,
                type(exc).__name__,
            )
        finally:
            if not delete_staged_after and staged_temp_path and staged_temp_path.exists() and staged_temp_path != local_path:
                staged_temp_path.unlink(missing_ok=True)

        return UploadResponse(
            message="PDF uploaded and indexed successfully.",
            document_id=document.id,
            filename=clean_basename,
            total_pages=total_pages,
            total_chunks=len(chunks),
        )
