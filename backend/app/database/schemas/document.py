"""
app/database/schemas/document.py
---------------------------------

Pydantic schemas for document management.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    """
    Document information returned to the client.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID

    filename: str
    original_name: str

    file_size: int
    mime_type: str

    title: str | None = None
    subject: str | None = None
    semester: str | None = None

    owner_type: str
    visibility: str

    total_pages: int | None = None
    total_chunks: int | None = None

    uploaded_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    """
    Response containing multiple documents.
    """

    documents: list[DocumentResponse]
    total: int