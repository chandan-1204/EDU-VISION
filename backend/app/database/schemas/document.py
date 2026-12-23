"""
app/database/schemas/document.py
---------------------------------

Pydantic schemas for document and resource management.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    """
    Document information returned to the client.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    college_id: UUID | None = None
    college_name: str | None = None

    filename: str
    original_name: str

    file_size: int
    mime_type: str

    title: str | None = None
    subject: str | None = None
    semester: str | None = None
    branch: str | None = None
    module: int | None = None
    academic_year: str | None = None

    owner_type: str
    visibility: str
    access_scope: str = "institution"

    total_pages: int | None = None
    total_chunks: int | None = None

    storage_backend: str = "local"
    storage_key: str | None = None
    checksum: str | None = None
    storage_status: str = "STORED"
    processing_status: str = "READY"

    uploaded_at: datetime
    updated_at: datetime

    @classmethod
    def from_document(cls, doc, role=None) -> "DocumentResponse":
        college_name = None
        if hasattr(doc, "institution") and doc.institution:
            college_name = getattr(doc.institution, "name", None)

        role_val = role.value if hasattr(role, "value") else str(role).lower() if role else ""
        expose_storage_key = role_val in {"admin", "super_admin"}

        return cls(
            id=doc.id,
            owner_id=doc.owner_id,
            college_id=doc.college_id,
            college_name=college_name,
            filename=doc.filename,
            original_name=doc.original_name,
            file_size=doc.file_size,
            mime_type=doc.mime_type,
            title=doc.title,
            subject=doc.subject,
            semester=doc.semester,
            branch=doc.branch,
            module=doc.module,
            academic_year=doc.academic_year,
            owner_type=doc.owner_type,
            visibility=doc.visibility,
            access_scope=getattr(doc, "access_scope", "institution"),
            total_pages=doc.total_pages,
            total_chunks=doc.total_chunks,
            storage_backend=getattr(doc, "storage_backend", "local"),
            storage_key=getattr(doc, "storage_key", None) if expose_storage_key else None,
            checksum=getattr(doc, "checksum", None),
            storage_status=getattr(doc, "storage_status", "STORED"),
            processing_status=getattr(doc, "processing_status", "READY"),
            uploaded_at=doc.uploaded_at,
            updated_at=doc.updated_at,
        )


class DocumentListResponse(BaseModel):
    """
    Response containing multiple documents.
    """

    documents: list[DocumentResponse]
    total: int


class DocumentMetadataUpdate(BaseModel):
    """
    Request payload to update document metadata and resource access scope.
    """

    title: str | None = Field(default=None, max_length=255)
    subject: str | None = Field(default=None, max_length=255)
    semester: str | None = Field(default=None, max_length=50)
    branch: str | None = Field(default=None, max_length=100)
    module: int | None = Field(default=None, ge=1, le=20)
    academic_year: str | None = Field(default=None, max_length=20)
    access_scope: str | None = Field(default=None, max_length=50)
    visibility: str | None = Field(default=None, max_length=20)