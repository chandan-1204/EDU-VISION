"""
app/api/rag/schemas.py
----------------------

Pydantic schemas for RAG endpoints.
"""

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