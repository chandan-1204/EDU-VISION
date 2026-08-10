"""
app/api/rag/upload_schema.py
----------------------------

Schemas for PDF upload API.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel


class UploadResponse(BaseModel):
    """
    Response returned after a successful PDF upload.
    """

    message: str
    document_id: UUID
    filename: str
    total_pages: int
    total_chunks: int