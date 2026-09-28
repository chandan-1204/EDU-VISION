"""
app/database/models/document.py
--------------------------------

Document model for EDU VISION.

Stores metadata about PDFs uploaded by
students and teachers.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base

if TYPE_CHECKING:
    from app.database.models.institution import Institution


class Document(Base):
    """
    Stores metadata for an uploaded document.

    The actual PDF is stored on the filesystem.
    ChromaDB stores the document embeddings.
    PostgreSQL stores metadata and ownership.
    """

    __tablename__ = "documents"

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
        comment="Unique identifier for the document.",
    )

    # ---------------------------------------------------------------
    # Ownership
    # ---------------------------------------------------------------

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
        comment="User who uploaded the document.",
    )

    college_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "institutions.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
        comment="College / Institution affiliation for resource isolation.",
    )

    institution: Mapped["Institution | None"] = relationship(
        "Institution",
        back_populates="documents",
    )

    # ---------------------------------------------------------------
    # Document Information
    # ---------------------------------------------------------------

    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Stored filename.",
    )

    original_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Original filename supplied by the user.",
    )

    file_path: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Filesystem path of the uploaded PDF.",
    )

    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="File size in bytes.",
    )

    mime_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="application/pdf",
        server_default="application/pdf",
    )

    # ---------------------------------------------------------------
    # Academic Information
    # ---------------------------------------------------------------

    title: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Optional document title.",
    )

    subject: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
        comment="Academic subject.",
    )

    semester: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
        comment="Semester associated with the document.",
    )

    branch: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="Academic branch/department (e.g. CSE, ISE, ECE).",
    )

    module: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        index=True,
        comment="Specific syllabus module (e.g. 1, 2, 3, 4, 5).",
    )

    academic_year: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        index=True,
        comment="Academic year (e.g. 2025-2026).",
    )

    # ---------------------------------------------------------------
    # Access Control
    # ---------------------------------------------------------------

    owner_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="student",
        server_default="student",
        index=True,
        comment="Uploader type: student or teacher.",
    )

    visibility: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="private",
        server_default="private",
        index=True,
        comment="Document visibility: private or shared.",
    )

    access_scope: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="institution",
        server_default="institution",
        index=True,
        comment="Access scope: public, institution, branch, semester, subject, module, private.",
    )

    # ---------------------------------------------------------------
    # Processing Information
    # ---------------------------------------------------------------

    total_pages: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Number of pages in the PDF.",
    )

    total_chunks: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Number of chunks indexed in vector store.",
    )

    # ---------------------------------------------------------------
    # Storage & Integrity Metadata (Phase 52)
    # ---------------------------------------------------------------

    storage_backend: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="local",
        server_default="local",
        comment="Storage backend: local or s3.",
    )

    storage_key: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        index=True,
        comment="Deterministic multi-tenant object storage key.",
    )

    checksum: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True,
        comment="SHA-256 integrity checksum hex string.",
    )

    storage_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="STORED",
        server_default="STORED",
        comment="Storage lifecycle status: UPLOADING, STORED, MIGRATED, FAILED.",
    )

    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="READY",
        server_default="READY",
        comment="Document processing status: PENDING, PROCESSING, READY, FAILED.",
    )

    # ---------------------------------------------------------------
    # Timestamps
    # ---------------------------------------------------------------

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # ---------------------------------------------------------------
    # Representation
    # ---------------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"<Document("
            f"id='{self.id}', "
            f"filename='{self.original_name}', "
            f"owner_id='{self.owner_id}'"
            f")>"
        )