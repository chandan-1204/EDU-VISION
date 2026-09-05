"""
app/api/rag/upload_service.py
-----------------------------

PDF upload service for EDU VISION.

Handles:
- PDF validation
- File storage
- PDF loading
- Chunking
- Embedding
- PostgreSQL document metadata
- ChromaDB indexing
- Phase 14: Textbook diagram extraction (runs after indexing)
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.ai.embedder import Embedder
from app.ai.loader import load_pdf
from app.ai.splitter import DocumentSplitter
from app.ai.vector_store import VectorStore

from app.api.rag.upload_schema import UploadResponse

from app.database.models.user import User
from app.database.repositories.document_repository import create_document

logger = logging.getLogger(__name__)


UPLOAD_DIR = Path("uploads/pdfs")


class UploadService:
    """
    Handles PDF upload and AI indexing.
    """

    def __init__(self) -> None:

        UPLOAD_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.splitter = DocumentSplitter()
        self.embedder = Embedder()
        self.vector_store = VectorStore()

    def upload_pdf(
        self,
        db: Session,
        file: UploadFile,
        current_user: User,
    ) -> UploadResponse:
        """
        Upload and index a PDF.

        The authenticated user's ID is stored as
        the document owner.
        """

        # -------------------------------------------------------------
        # Validate file
        # -------------------------------------------------------------

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Filename is required.",
            )

        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed.",
            )

        # -------------------------------------------------------------
        # Determine ownership
        # -------------------------------------------------------------

        owner_id: UUID = current_user.id

        owner_type = current_user.role.value

        if owner_type not in {"student", "teacher"}:
            owner_type = "student"

        visibility = (
            "shared"
            if owner_type == "teacher"
            else "private"
        )

        # -------------------------------------------------------------
        # Save PDF
        # -------------------------------------------------------------

        pdf_path = UPLOAD_DIR / file.filename

        with pdf_path.open("wb") as buffer:
            shutil.copyfileobj(
                file.file,
                buffer,
            )

        # -------------------------------------------------------------
        # Load PDF
        # -------------------------------------------------------------

        documents = load_pdf(pdf_path)

        if not documents:
            raise HTTPException(
                status_code=400,
                detail="Could not extract text from PDF.",
            )

        total_pages = len(documents)

        # -------------------------------------------------------------
        # Split
        # -------------------------------------------------------------

        chunks = self.splitter.split_documents(
            documents
        )

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No text chunks were generated from PDF.",
            )

        # -------------------------------------------------------------
        # Embed
        # -------------------------------------------------------------

        embeddings = self.embedder.embed_documents(
            chunks
        )

        # -------------------------------------------------------------
        # Store document metadata in PostgreSQL FIRST
        # -------------------------------------------------------------

        document = create_document(
            db,
            owner_id=owner_id,
            filename=file.filename,
            original_name=file.filename,
            file_path=str(pdf_path),
            file_size=pdf_path.stat().st_size,
            mime_type=file.content_type or "application/pdf",
            owner_type=owner_type,
            visibility=visibility,
            total_pages=total_pages,
            total_chunks=len(chunks),
            college_id=getattr(current_user, "college_id", None),
        )

        # -------------------------------------------------------------
        # Store chunks in ChromaDB
        # -------------------------------------------------------------

        self.vector_store.add_documents(
            documents=chunks,
            embeddings=embeddings,
            document_id=document.id,
        )

        # -------------------------------------------------------------
        # Phase 14: Extract textbook diagrams
        # Runs after ChromaDB indexing — failure does NOT block upload.
        # -------------------------------------------------------------
        try:
            from app.ai.diagram_extractor import DiagramExtractor
            extractor = DiagramExtractor()
            extracted_diagrams = extractor.extract_and_store(
                pdf_path=pdf_path,
                document_id=document.id,
                db=db,
                source_filename=file.filename,
            )
            logger.info(
                "Diagram extraction for '%s': %d figure(s) found.",
                file.filename,
                len(extracted_diagrams),
            )
            diagram_count = len(extracted_diagrams)
        except Exception as exc:
            logger.warning(
                "Diagram extraction failed for '%s' (non-critical): %s",
                file.filename,
                exc,
            )
            diagram_count = 0

        # -------------------------------------------------------------
        # Return response
        # -------------------------------------------------------------

        return UploadResponse(
            message="PDF uploaded and indexed successfully.",
            document_id=document.id,
            filename=file.filename,
            total_pages=total_pages,
            total_chunks=len(chunks),
        )