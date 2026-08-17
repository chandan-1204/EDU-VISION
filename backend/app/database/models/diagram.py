"""
app/database/models/diagram.py
--------------------------------

Diagram model for EDU VISION — Phase 14.

Stores metadata about textbook figures/diagrams extracted from uploaded PDFs.

Storage strategy:
  - PostgreSQL stores all metadata (this table).
  - Actual image files are stored on the filesystem under
    uploads/diagrams/<document_id>/<page>_<index>.png
  - image_path stores the relative path from the uploads directory.

This avoids storing large binary blobs in PostgreSQL.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.database import Base


class Diagram(Base):
    """
    Stores metadata for a textbook figure/diagram extracted from a PDF.

    Each Diagram record corresponds to a single image file saved to disk
    during document ingestion. The actual pixel data lives on the filesystem.
    """

    __tablename__ = "diagrams"

    __table_args__ = {
        "extend_existing": True,
    }

    # ---------------------------------------------------------------
    # Primary Key
    # ---------------------------------------------------------------

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for the diagram.",
    )

    # ---------------------------------------------------------------
    # Document Association
    # ---------------------------------------------------------------

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "documents.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
        comment="Document this diagram was extracted from.",
    )

    # ---------------------------------------------------------------
    # Location Information
    # ---------------------------------------------------------------

    page: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Page number (1-based) where the diagram appears.",
    )

    image_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="Index of this image on the page.",
    )

    # ---------------------------------------------------------------
    # Storage
    # ---------------------------------------------------------------

    image_path: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Relative path to image file from uploads root.",
    )

    source_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Original PDF filename this diagram was extracted from.",
    )

    # ---------------------------------------------------------------
    # Content Metadata
    # ---------------------------------------------------------------

    caption: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Figure caption if detected near the image.",
    )

    context_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Nearby text surrounding the image on the page.",
    )

    topic: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
        comment="Detected or inferred topic for this diagram.",
    )

    # ---------------------------------------------------------------
    # Extraction Metadata
    # ---------------------------------------------------------------

    is_full_page: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        comment="True if this is a full-page render (fallback).",
    )

    width: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Image width in pixels.",
    )

    height: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Image height in pixels.",
    )

    # ---------------------------------------------------------------
    # Timestamps
    # ---------------------------------------------------------------

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # ---------------------------------------------------------------
    # Representation
    # ---------------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"<Diagram("
            f"id='{self.id}', "
            f"document_id='{self.document_id}', "
            f"page={self.page}, "
            f"caption='{self.caption[:30] if self.caption else None}'"
            f")>"
        )
