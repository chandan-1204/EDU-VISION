"""
app/database/repositories/diagram_repository.py
------------------------------------------------

Database operations for the Diagram model — Phase 14.
"""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database.models.diagram import Diagram
from app.database.models.document import Document


def create_diagram(
    db: Session,
    *,
    document_id: uuid.UUID,
    page: int,
    image_index: int = 0,
    image_path: str,
    source_filename: str,
    caption: Optional[str] = None,
    context_text: Optional[str] = None,
    topic: Optional[str] = None,
    is_full_page: bool = False,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> Diagram:
    """Create and persist a diagram metadata record."""

    diagram = Diagram(
        document_id=document_id,
        page=page,
        image_index=image_index,
        image_path=image_path,
        source_filename=source_filename,
        caption=caption,
        context_text=context_text,
        topic=topic,
        is_full_page=is_full_page,
        width=width,
        height=height,
    )

    db.add(diagram)
    db.commit()
    db.refresh(diagram)

    return diagram


def get_diagrams_for_document(
    db: Session,
    document_id: uuid.UUID | str,
) -> list[Diagram]:
    """Get all diagram records for a given document."""

    if isinstance(document_id, str):
        try:
            doc_uuid = uuid.UUID(document_id)
        except ValueError:
            return []
    else:
        doc_uuid = document_id

    return (
        db.query(Diagram)
        .filter(Diagram.document_id == doc_uuid)
        .order_by(Diagram.page, Diagram.image_index)
        .all()
    )


def get_diagram_by_id(
    db: Session,
    diagram_id: uuid.UUID | str,
) -> Optional[Diagram]:
    """Get a single diagram by its ID."""

    if isinstance(diagram_id, str):
        try:
            diagram_uuid = uuid.UUID(diagram_id)
        except ValueError:
            return None
    else:
        diagram_uuid = diagram_id

    return (
        db.query(Diagram)
        .filter(Diagram.id == diagram_uuid)
        .first()
    )


def search_diagrams_by_keywords(
    db: Session,
    keywords: list[str],
    allowed_document_ids: list[str],
    limit: int = 30,
) -> list[Diagram]:
    """
    Search for diagrams matching any of the given keywords across accessible documents.

    Matches against topic, caption, context_text, and source_filename (case-insensitive).

    Args:
        db: Database session.
        keywords: List of keyword/keyphrase strings.
        allowed_document_ids: List of document IDs the user may access.
        limit: Maximum number of candidate results to return.

    Returns:
        List of matching Diagram records.
    """
    if not allowed_document_ids:
        return []

    uuid_list: list[uuid.UUID] = []
    for doc_id in allowed_document_ids:
        try:
            uuid_list.append(uuid.UUID(str(doc_id)))
        except ValueError:
            continue

    if not uuid_list:
        return []

    query = db.query(Diagram).filter(Diagram.document_id.in_(uuid_list))

    clean_keywords = [kw.strip().lower() for kw in keywords if kw and len(kw.strip()) >= 2]
    if clean_keywords:
        conditions = []
        for kw in clean_keywords:
            pattern = f"%{kw}%"
            conditions.extend([
                Diagram.topic.ilike(pattern),
                Diagram.caption.ilike(pattern),
                Diagram.context_text.ilike(pattern),
                Diagram.source_filename.ilike(pattern),
            ])
        query = query.filter(or_(*conditions))

    return query.order_by(Diagram.page).limit(limit).all()


def search_diagrams_by_topic(
    db: Session,
    topic: str,
    allowed_document_ids: list[str],
    limit: int = 20,
) -> list[Diagram]:
    """
    Search for diagrams by topic/keywords across accessible documents.

    Args:
        db: Database session.
        topic: Topic string to match.
        allowed_document_ids: List of document IDs the user may access.
        limit: Maximum number of results.

    Returns:
        List of matching Diagram records.
    """
    if not allowed_document_ids:
        return []

    if not topic or not topic.strip():
        return search_diagrams_by_keywords(db, [], allowed_document_ids, limit=limit)

    words = [w.strip() for w in topic.split() if len(w.strip()) > 2]
    keywords = [topic.strip()] + words
    return search_diagrams_by_keywords(db, keywords, allowed_document_ids, limit=limit)


def get_document_diagram_count(
    db: Session,
    document_id: uuid.UUID | str,
) -> int:
    """Return the number of diagram records for a document."""

    if isinstance(document_id, str):
        try:
            doc_uuid = uuid.UUID(document_id)
        except ValueError:
            return 0
    else:
        doc_uuid = document_id

    return (
        db.query(Diagram)
        .filter(Diagram.document_id == doc_uuid)
        .count()
    )


def delete_diagrams_for_document(
    db: Session,
    document_id: uuid.UUID | str,
) -> int:
    """
    Delete all diagram records for a document.

    Returns number of records deleted.
    Note: does NOT delete the image files from disk.
    """
    if isinstance(document_id, str):
        try:
            doc_uuid = uuid.UUID(document_id)
        except ValueError:
            return 0
    else:
        doc_uuid = document_id

    count = (
        db.query(Diagram)
        .filter(Diagram.document_id == doc_uuid)
        .delete(synchronize_session=False)
    )
    db.commit()
    return count
