"""
app/api/rag/schemas.py
----------------------

Pydantic schemas for RAG endpoints.

Phase 14 upgrade:
  - AskRequest: Added optional 'marks' field (5/6/7/8/10).
  - AskResponse: Added marks, subject, module, topic, question_type,
                 important_keywords, diagrams fields.
  - DiagramResponse: New schema for textbook diagram results.
  - All existing fields preserved — backwards compatible.
"""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Supported marks
# ---------------------------------------------------------------------------

SUPPORTED_MARKS = {5, 6, 7, 8, 10}


# ---------------------------------------------------------------------------
# Chat schemas (unchanged)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Ask schemas — Phase 14 upgraded
# ---------------------------------------------------------------------------

class AskRequest(BaseModel):
    """
    RAG Ask request schema.

    Phase 14: Added optional 'marks' field.
    Supported values: 5, 6, 7, 8, 10.
    If omitted, marks are estimated from the question.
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
    marks: Optional[int] = Field(
        default=None,
        description=(
            "Marks for this question (5, 6, 7, 8, or 10). "
            "If omitted, marks are estimated from the question."
        ),
    )

    @field_validator("marks")
    @classmethod
    def validate_marks(cls, v: Optional[int]) -> Optional[int]:
        """Validate that marks is in the supported set or None."""
        if v is not None and v not in SUPPORTED_MARKS:
            raise ValueError(
                f"Unsupported marks value: {v}. "
                f"Supported values are: {sorted(SUPPORTED_MARKS)}. "
                f"(2-mark and 15-mark modes are not supported.)"
            )
        return v


class AskSourceResponse(BaseModel):
    """
    Source document metadata for RAG Ask endpoint.
    """

    source: str
    page: int
    document_id: str | None = None
    score: float | None = None


class DiagramResponse(BaseModel):
    """
    Textbook diagram/figure result schema — Phase 14.

    Each diagram comes from an actual uploaded textbook page.
    Never fabricated.
    """

    diagram_id: str
    document_id: str
    page: int
    caption: Optional[str] = None
    image_url: str
    topic: Optional[str] = None
    is_full_page: bool = False
    source_filename: Optional[str] = None
    relevance_score: float


class AskResponse(BaseModel):
    """
    RAG Ask response schema.

    Phase 14: Added VTU exam fields.
    All Phase 11/12/13 fields are preserved unchanged.
    """

    # ---------------------------------------------------------------
    # Original fields (unchanged)
    # ---------------------------------------------------------------
    answer: str
    sources: list[AskSourceResponse]
    document_id: UUID | None = None

    # ---------------------------------------------------------------
    # Phase 14 fields (new — additive)
    # ---------------------------------------------------------------
    marks: Optional[int] = Field(
        default=None,
        description="Marks level used for this answer (5/6/7/8/10).",
    )
    subject: Optional[str] = Field(
        default=None,
        description="Identified subject area.",
    )
    module: Optional[str] = Field(
        default=None,
        description="Identified module (if detectable).",
    )
    topic: Optional[str] = Field(
        default=None,
        description="Identified topic from the question.",
    )
    question_type: Optional[str] = Field(
        default=None,
        description="Classified question type (e.g. 'architecture', 'explanation').",
    )
    important_keywords: list[str] = Field(
        default_factory=list,
        description="Important exam keywords extracted from the answer.",
    )
    diagrams: list[DiagramResponse] = Field(
        default_factory=list,
        description="Relevant textbook figures retrieved from uploaded study material.",
    )