"""
app/api/rag/schemas.py
----------------------

Pydantic schemas for RAG endpoints.
"""

from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """
    Chat request schema.
    """

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Student question",
    )
    document_id: UUID | None = Field(
        default=None,
        description="Optional document ID filter",
    )


class SourceResponse(BaseModel):
    """
    Source document metadata.
    """

    source: str
    page: int


class ChatResponse(BaseModel):
    """
    Chat response schema.
    """

    answer: str
    sources: list[SourceResponse]


class AskRequest(BaseModel):
    """
    RAG Ask request schema.
    """

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Student question",
    )
    document_id: UUID | None = Field(
        default=None,
        description="Optional document ID filter",
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of relevant chunks to retrieve",
    )


class AskSourceResponse(BaseModel):
    """
    Source document metadata for RAG Ask endpoint.
    """

    source: str
    page: int
    document_id: str | None = None
    score: float | None = None


class AskResponse(BaseModel):
    """
    RAG Ask response schema.
    """

    answer: str
    sources: list[AskSourceResponse]
    document_id: UUID | None = None