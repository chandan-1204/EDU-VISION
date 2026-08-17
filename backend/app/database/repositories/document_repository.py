"""
app/database/repositories/document_repository.py
-------------------------------------------------

Database operations for Document model.
"""

from __future__ import annotations

import uuid

from sqlalchemy import or_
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
    document_id: uuid.UUID | str,
) -> Document | None:
    """Get a document by its ID."""

    if isinstance(document_id, str):
        try:
            doc_uuid = uuid.UUID(document_id)
        except ValueError:
            return None
    else:
        doc_uuid = document_id

    return (
        db.query(Document)
        .filter(Document.id == doc_uuid)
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


def get_accessible_document_ids(
    db: Session,
    user_id: uuid.UUID | str | None,
) -> list[str]:
    """
    Get all document IDs accessible to a user as strings.

    Accessible documents include:
    - User's own documents (owner_id == user_id)
    - Shared teacher/public documents (visibility in ['shared', 'public'] or owner_type == 'teacher')
    """

    if user_id is None:
        docs = (
            db.query(Document.id)
            .filter(
                or_(
                    Document.visibility.in_(["shared", "public"]),
                    Document.owner_type == "teacher",
                )
            )
            .all()
        )
        return [str(doc.id) for doc in docs]

    if isinstance(user_id, str):
        try:
            user_uuid = uuid.UUID(user_id)
        except ValueError:
            user_uuid = user_id
    else:
        user_uuid = user_id

    docs = (
        db.query(Document.id)
        .filter(
            or_(
                Document.owner_id == user_uuid,
                Document.visibility.in_(["shared", "public"]),
                Document.owner_type == "teacher",
            )
        )
        .all()
    )

    return [str(doc.id) for doc in docs]


def is_document_accessible(
    db: Session,
    document_id: uuid.UUID | str,
    user_id: uuid.UUID | str | None,
) -> tuple[bool, Document | None]:
    """
    Check if a document exists and is accessible to a user.

    Returns (is_accessible, document_object).
    """

    doc = get_document(db, document_id)

    if doc is None:
        return False, None

    if doc.visibility in ["shared", "public"] or doc.owner_type == "teacher":
        return True, doc

    if user_id is not None:
        user_str = str(user_id)
        owner_str = str(doc.owner_id)
        if owner_str == user_str:
            return True, doc

    return False, doc


def delete_document(
    db: Session,
    document: Document,
) -> None:
    """Delete a document record."""

    db.delete(document)
    db.commit()