"""
app/database/repositories/document_repository.py
-------------------------------------------------

Database operations for Document model.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.database.models.document import Document


def create_document(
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
) -> Document:
    """Create and persist a document record."""

    document = Document(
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
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    return document


def get_document(
    db: Session,
    document_id: uuid.UUID,
) -> Document | None:
    """Get a document by its ID."""

    return (
        db.query(Document)
        .filter(Document.id == document_id)
        .first()
    )


def get_user_documents(
    db: Session,
    owner_id: uuid.UUID,
) -> list[Document]:
    """Get all documents belonging to a user."""

    return (
        db.query(Document)
        .filter(Document.owner_id == owner_id)
        .order_by(Document.uploaded_at.desc())
        .all()
    )


def delete_document(
    db: Session,
    document: Document,
) -> None:
    """Delete a document record."""

    db.delete(document)
    db.commit()