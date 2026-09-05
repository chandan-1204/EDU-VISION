"""
app/api/documents/service.py
----------------------------

Document management service for EDU VISION.
"""

from __future__ import annotations

from pathlib import Path
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.vector_store import VectorStore
from app.database.models.document import Document
from app.database.repositories.document_repository import (
    create_document,
    delete_document,
    get_document,
    get_user_documents,
)


class DocumentService:
    """
    Business logic for document management.
    """

    # -----------------------------------------------------------------
    # Create
    # -----------------------------------------------------------------

    @staticmethod
    def create(
        db: Session,
        *,
        owner_id: uuid.UUID,
        filename: str,
        original_name: str,
        file_path: str,
        file_size: int,
        mime_type: str = "application/pdf",
        title: str | None = None,
        subject: str | None = None,
        semester: str | None = None,
        owner_type: str = "student",
        visibility: str = "private",
        total_pages: int | None = None,
        total_chunks: int | None = None,
        college_id: uuid.UUID | None = None,
    ) -> Document:
        """
        Create a document record.
        """

        return create_document(
            db,
            owner_id=owner_id,
            filename=filename,
            original_name=original_name,
            file_path=file_path,
            file_size=file_size,
            mime_type=mime_type,
            title=title,
            subject=subject,
            semester=semester,
            owner_type=owner_type,
            visibility=visibility,
            total_pages=total_pages,
            total_chunks=total_chunks,
            college_id=college_id,
        )

    # -----------------------------------------------------------------
    # Get by ID
    # -----------------------------------------------------------------

    @staticmethod
    def get(
        db: Session,
        *,
        document_id: uuid.UUID,
        owner_id: uuid.UUID,
    ) -> Document:
        """
        Get a document belonging to the authenticated user.
        """

        document = get_document(
            db,
            document_id,
        )

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        if document.owner_id != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this document.",
            )

        return document

    # -----------------------------------------------------------------
    # List
    # -----------------------------------------------------------------

    @staticmethod
    def list_user_documents(
        db: Session,
        *,
        owner_id: uuid.UUID,
    ) -> list[Document]:
        """
        Return all documents belonging to the authenticated user.
        """

        return get_user_documents(
            db,
            owner_id,
        )

    # -----------------------------------------------------------------
    # Delete
    # -----------------------------------------------------------------

    @staticmethod
    def delete(
        db: Session,
        *,
        document_id: uuid.UUID,
        owner_id: uuid.UUID,
    ) -> None:
        """
        Delete a document belonging to the authenticated user.

        Deletes ChromaDB chunks, physical PDF file, and
        PostgreSQL document record.
        """

        document = DocumentService.get(
            db,
            document_id=document_id,
            owner_id=owner_id,
        )

        # 1. Delete ChromaDB vector store chunks
        vector_store = VectorStore()
        vector_store.delete_document(document.id)

        # 2. Delete physical PDF file if present
        if document.file_path:
            file_path = Path(document.file_path)
            try:
                if file_path.exists():
                    file_path.unlink()
            except OSError:
                pass

        # 3. Delete PostgreSQL document record
        delete_document(
            db,
            document,
        )