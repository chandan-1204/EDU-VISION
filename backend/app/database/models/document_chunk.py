"""
app/database/models/document_chunk.py
-------------------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
PostgreSQL + pgvector relational model for persistent document chunks and embeddings.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

try:
    from pgvector.sqlalchemy import Vector
except ImportError:  # pragma: no cover
    from sqlalchemy.types import UserDefinedType

    class Vector(UserDefinedType):  # type: ignore
        def __init__(self, dim: int):
            self.dim = dim

        def get_col_spec(self, **kw: Any) -> str:
            return f"vector({self.dim})"

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import settings
from app.database.database import Base

if TYPE_CHECKING:
    from app.database.models.document import Document
    from app.database.models.institution import Institution


class DocumentChunk(Base):
    """
    Relational storage for document text chunks and vector embeddings.

    Supports pgvector cosine similarity search, multi-tenant college scoping,
    and fast cascade deletion alongside Document metadata.
    """

    __tablename__ = "document_chunks"

    __table_args__ = (
        Index("ix_document_chunks_document_id", "document_id"),
        Index("ix_document_chunks_college_id", "college_id"),
        {"extend_existing": True},
    )

    id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
        comment="Deterministic SHA-256 chunk identifier.",
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        comment="Document this chunk belongs to.",
    )

    college_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        comment="College affiliation for multi-tenant isolation.",
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Sequential index of the chunk in the document.",
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Extracted textual content of the chunk.",
    )

    embedding: Mapped[Any] = mapped_column(
        Vector(settings.EMBEDDING_DIMENSION),
        nullable=False,
        comment="Dense vector embedding matching settings.EMBEDDING_DIMENSION.",
    )

    metadata_json: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="JSON-serialized chunk metadata (source, page, module, etc.).",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    document: Mapped["Document"] = relationship("Document", backref="chunks")
    institution: Mapped["Institution | None"] = relationship("Institution")
