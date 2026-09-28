"""
app/api/rag/upload_service.py
-----------------------------

PDF upload service for EDU VISION.

Handles:
- PDF validation (path traversal prevention, extension checks, size limits)
- Collision-free file storage
- PDF loading
- Chunking
- Embedding
- PostgreSQL document metadata
- ChromaDB indexing
- Phase 14: Textbook diagram extraction (runs after indexing)
- Production error cleanup
"""

from __future__ import annotations

import logging
import re
import uuid
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

import hashlib
from app.ai.embedder import Embedder
from app.ai.loader import load_pdf
from app.ai.splitter import DocumentSplitter
from app.ai.vector_store import VectorStore
from app.api.rag.upload_schema import UploadResponse
from app.core.config import settings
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


class UploadService:
    """
    Handles PDF upload, security validation, and AI indexing.
    """

    def __init__(self) -> None:
        self.splitter = DocumentSplitter()
        self.embedder = Embedder()
        self.vector_store = VectorStore()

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
        """
        Upload and index a PDF with Phase 32 resource metadata and Phase 44 security hardening.
        """

        # -------------------------------------------------------------
        # 1. Validate Filename & Path Traversal Guards
        # -------------------------------------------------------------
        if not file.filename or not file.filename.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename is required.",
            )

        raw_filename = file.filename.strip()

        # Reject directory traversal and null byte injections
        if any(pt in raw_filename for pt in ("..", "/", "\\", "\0", "%00")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename: path traversal sequences are prohibited.",
            )

        # Reject hidden files
        if raw_filename.startswith("."):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename: hidden files are prohibited.",
            )

        # Enforce .pdf extension
        lower_name = raw_filename.lower()
        if not lower_name.endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are allowed.",
            )

        # Reject dangerous executable/script extensions embedded in the name
        if any(ext in lower_name for ext in DANGEROUS_EXTENSIONS):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Files with executable or script extensions are prohibited.",
            )

        # Clean sanitized base filename
        clean_basename = re.sub(r"[^\w\s\.-]", "_", Path(raw_filename).name).strip()
        if not clean_basename or clean_basename.lower() == ".pdf":
            clean_basename = f"document_{uuid.uuid4().hex[:8]}.pdf"

        # -------------------------------------------------------------
        # 2. Determine ownership & default scopes
        # -------------------------------------------------------------
        owner_id: UUID = current_user.id
        role_val = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
        owner_type = role_val if role_val in {"student", "teacher", "admin"} else "student"
        college_id = getattr(current_user, "college_id", None)

        if visibility is None:
            resolved_visibility = "shared" if owner_type in {"teacher", "admin"} else "private"
        else:
            resolved_visibility = visibility

        if access_scope is None:
            resolved_scope = "institution" if owner_type in {"teacher", "admin"} else "private"
        else:
            resolved_scope = access_scope.lower()

        # -------------------------------------------------------------
        # 3. Stream File with Size Ceiling (50MB) & SHA-256 Checksum
        # -------------------------------------------------------------
        total_bytes = 0
        max_bytes = settings.MAX_UPLOAD_SIZE_BYTES
        chunk_size = 1024 * 1024  # 1MB
        hasher = hashlib.sha256()
        buffer_chunks: list[bytes] = []

        try:
            while True:
                chunk = file.file.read(chunk_size)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds maximum allowed upload size of {max_bytes // (1024 * 1024)}MB.",
                    )
                hasher.update(chunk)
                buffer_chunks.append(chunk)
        except HTTPException:
            raise
        except Exception as exc:
            logger.error("Failed reading upload file '%s': %s", raw_filename, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to read uploaded file.",
            )

        payload_bytes = b"".join(buffer_chunks)
        sha256_checksum = hasher.hexdigest()

        # -------------------------------------------------------------
        # 4. Phase 52 Deterministic Object Key & Storage Put
        # -------------------------------------------------------------
        doc_id = uuid.uuid4()
        storage_key = build_document_storage_key(
            college_id=college_id,
            document_id=doc_id,
            filename="original.pdf",
        )
        storage = get_file_storage()
        storage.put(
            key=storage_key,
            data=payload_bytes,
            content_type=file.content_type or "application/pdf",
            checksum_sha256=sha256_checksum,
        )

        # Determine local access path for PyMuPDF & DiagramExtractor
        is_temp_file = False
        local_path = storage.get_local_path(storage_key)
        if local_path is not None and local_path.exists():
            pdf_path = local_path
        else:
            import tempfile
            temp_file = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
            temp_file.write(payload_bytes)
            temp_file.close()
            pdf_path = Path(temp_file.name)
            is_temp_file = True

        document = None
        # -------------------------------------------------------------
        # 5. Load, Split, Embed & Store Metadata & Vectors
        # -------------------------------------------------------------
        try:
            documents = load_pdf(pdf_path)
            if not documents:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Could not extract text from PDF.",
                )

            total_pages = len(documents)

            # Split
            chunks = self.splitter.split_documents(documents)
            if not chunks:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No text chunks were generated from PDF.",
                )

            # Embed
            embeddings = self.embedder.embed_documents(chunks)

            # Store document metadata in PostgreSQL
            unique_storage_name = f"{doc_id.hex}_{clean_basename}"
            document = create_document(
                db,
                document_id=doc_id,
                owner_id=owner_id,
                filename=unique_storage_name,
                original_name=clean_basename,
                file_path=str(pdf_path),
                file_size=total_bytes,
                mime_type=file.content_type or "application/pdf",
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

            # Store chunks in VectorStore (Chroma or PGVector)
            self.vector_store.add_documents(
                documents=chunks,
                embeddings=embeddings,
                document_id=document.id,
            )

            # Update document to READY
            document.processing_status = "READY"
            db.commit()

        except HTTPException:
            if document is not None:
                document.processing_status = "FAILED"
                db.commit()
            storage.delete(storage_key)
            raise
        except Exception as exc:
            logger.error("Error processing PDF '%s': %s", raw_filename, exc)
            if document is not None:
                document.processing_status = "FAILED"
                db.commit()
            storage.delete(storage_key)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error processing PDF contents.",
            )
        finally:
            if is_temp_file and pdf_path.exists():
                try:
                    pdf_path.unlink()
                except OSError:
                    pass

        # -------------------------------------------------------------
        # 6. Phase 14: Extract textbook diagrams (non-blocking)
        # -------------------------------------------------------------
        try:
            from app.ai.diagram_extractor import DiagramExtractor
            extractor = DiagramExtractor()
            extracted_diagrams = extractor.extract_and_store(
                pdf_path=pdf_path if pdf_path.exists() else storage.get_local_path(storage_key),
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
                exc,
            )

        # -------------------------------------------------------------
        # 7. Return response
        # -------------------------------------------------------------
        return UploadResponse(
            message="PDF uploaded and indexed successfully.",
            document_id=document.id,
            filename=clean_basename,
            total_pages=total_pages,
            total_chunks=len(chunks),
        )