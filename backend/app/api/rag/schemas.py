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

class ChatHistoryItem(BaseModel):
    """A past turn in the chat session for multi-turn conversational context."""
    role: str = Field(description="Role of the sender: 'user' or 'ai'")
    text: str = Field(..., min_length=1, max_length=2000, description="Text message content")

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        clean = (v or "").strip().lower()
        if clean in ("user", "human"):
            return "user"
        if clean in ("ai", "assistant", "model", "edu-vision ai"):
            return "ai"
        raise ValueError(
            "Invalid role: must be 'user' or 'ai'. Unauthorized roles such as 'system', 'admin', or 'developer' are prohibited."
        )


class ChatRequest(BaseModel):
    """
    Chat request schema supporting multi-turn conversation and context.
    """

    question: str = Field(
        ...,
        min_length=1,
        max_length=4000,
        description="Student, teacher, or administrator question or instruction",
    )
    document_id: UUID | None = Field(
        default=None,
        description="Optional document ID filter",
    )
    history: list[ChatHistoryItem] | None = Field(
        default=None,
        max_length=20,
        description="Recent conversation message history for multi-turn conversational context (max 20 turns)",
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
    intent: Optional[str] = Field(
        default="general",
        description="Detected intent: 'greeting', 'report', 'academic', 'general', 'unauthorized', 'error'",
    )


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

    Phase 29: Added optional `snippet` field — first 300 chars of the retrieved
    chunk text, so the frontend can display an inline evidence excerpt.
    Never fabricated — taken directly from the retrieved chunk content.
    """

    source: str
    page: int
    document_id: str | None = None
    score: float | None = None
    snippet: Optional[str] = Field(
        default=None,
        description="First ~300 chars of the retrieved text chunk (evidence excerpt).",
    )


class DiagramResponse(BaseModel):
    """
    Textbook diagram/figure result schema — Phase 14.

    Each diagram comes from an actual uploaded textbook page.
    Never fabricated.

    Phase 29: Added optional `context_text` — surrounding page text stored
    alongside each extracted figure. Shown as collapsible accordion in the
    DiagramCard UI. Never fabricated.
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
    context_text: Optional[str] = Field(
        default=None,
        description="Surrounding page text extracted near this figure.",
    )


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
    # Phase 22 & Phase 23 Study Intelligence extensions
    study_intelligence: dict = Field(
        default_factory=dict,
        description="Comprehensive exam study intelligence metadata",
    )
    exam_prediction: dict = Field(
        default_factory=dict,
        description="Phase 22 evidence-based exam priority prediction",
    )
    study_plan: dict | None = Field(
        default=None,
        description="Phase 23 personalized day-by-day study plan roadmap",
    )
    answer_quality: dict = Field(
        default_factory=dict,
        description="Phase 27 deterministic answer quality and scheme alignment metadata",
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


# ---------------------------------------------------------------------------
# Phase 24 — Mock Exam & Evaluation Schemas
# ---------------------------------------------------------------------------

class MockExamRequest(BaseModel):
    """Request schema for generating VTU Mock Question Papers."""
    subject: Optional[str] = Field(default="Computer Vision", description="Subject name")
    module: Optional[str] = Field(default="Module 5", description="Module identifier (e.g. Module 5)")
    total_marks: Optional[int] = Field(default=50, description="Total paper marks")
    num_questions: Optional[int] = Field(default=5, description="Number of questions to generate")
    marks: Optional[int] = Field(default=None, description="Specific marks per question (5, 6, 7, 8, 10)")
    difficulty: Optional[str] = Field(default="medium", description="Difficulty level")
    document_id: Optional[UUID] = Field(default=None, description="Optional document ID filter")


class MockExamResponse(BaseModel):
    """Response schema for VTU Mock Question Papers."""
    title: str
    subject: str
    module: str
    total_marks: int
    number_of_questions: int
    questions: list[dict]
    evidence_summary: dict


class MockEvaluateRequest(BaseModel):
    """Request schema for evaluating student submitted answers."""
    question: str = Field(..., min_length=3, description="VTU question text")
    maximum_marks: int = Field(default=10, ge=1, le=10, description="Maximum question marks (5, 6, 7, 8, 10)")
    student_answer: str = Field(..., min_length=1, description="Student submitted answer text")
    document_id: Optional[UUID] = Field(default=None, description="Optional document ID filter")


class MockEvaluateResponse(BaseModel):
    """Response schema for VTU student answer evaluations."""
    question: str
    maximum_marks: int
    estimated_marks: int
    score_percentage: float
    evaluation: dict
    feedback: dict


# ---------------------------------------------------------------------------
# Phase 25 — Performance Tracking & Adaptive Learning Schemas
# ---------------------------------------------------------------------------

class TrackPerformanceRequest(BaseModel):
    """Request schema for tracking student performance across evaluation attempts."""
    evaluations: list[dict] = Field(..., description="List of previous mock answer evaluation results")


class TrackPerformanceResponse(BaseModel):
    """Response schema for student performance tracking metrics."""
    total_attempts: int
    total_questions: int
    total_marks_obtained: int
    total_maximum_marks: int
    average_percentage: float
    topic_performance: list[dict]
    strong_topics: list[str]
    moderate_topics: list[str]
    weak_topics: list[str]
    repeated_missing_requirements: list[str]
    diagram_performance: dict
    equation_performance: dict
    improvement_trend: str


class AdaptiveRecommendationsRequest(BaseModel):
    """Request schema for generating adaptive learning recommendations."""
    evaluations: list[dict] = Field(..., description="List of previous mock answer evaluation results")
    subject: Optional[str] = Field(default="Computer Vision", description="Subject name")
    module: Optional[str] = Field(default="Module 5", description="Module name")


class AdaptiveRecommendationsResponse(BaseModel):
    """Response schema for adaptive learning recommendations."""
    priority_topics: list[str]
    revision_topics: list[str]
    recommended_questions: list[str]
    recommended_mark_levels: list[int]
    focus_areas: list[str]
    improvement_actions: list[str]


class AdaptiveMockExamRequest(BaseModel):
    """Request schema for generating an adaptive mock exam tailored to student performance."""
    evaluations: list[dict] = Field(..., description="List of previous mock answer evaluation results")
    subject: Optional[str] = Field(default="Computer Vision", description="Subject name")
    module: Optional[str] = Field(default="Module 5", description="Module name")
    total_marks: Optional[int] = Field(default=50, description="Total marks")
    num_questions: Optional[int] = Field(default=5, description="Number of questions")
    document_id: Optional[UUID] = Field(default=None, description="Optional document ID filter")


# ---------------------------------------------------------------------------
# Phase 26 — Full Exam Simulation & Readiness Schemas
# ---------------------------------------------------------------------------

class FullMockExamRequest(BaseModel):
    """Request schema for generating full 50-mark or 100-mark VTU mock examination papers."""
    subject: Optional[str] = Field(default="Computer Vision", description="Subject name")
    modules: Optional[list[str]] = Field(default=None, description="List of modules to cover")
    total_marks: Optional[int] = Field(default=100, description="Total examination marks (50 or 100)")
    num_questions: Optional[int] = Field(default=10, description="Number of questions")
    difficulty: Optional[str] = Field(default="medium", description="Difficulty level")
    document_id: Optional[UUID] = Field(default=None, description="Optional document ID filter")


class FullMockEvaluateRequest(BaseModel):
    """Request schema for evaluating complete mock examination submissions."""
    exam_paper: dict = Field(..., description="The mock exam question paper dict")
    student_answers: list[dict] = Field(..., description="List of student answers containing question_number and student_answer")
    document_id: Optional[UUID] = Field(default=None, description="Optional document ID filter")


class FullMockEvaluateResponse(BaseModel):
    """Response schema for full mock examination evaluation."""
    title: str
    subject: str
    total_marks_obtained: int
    total_maximum_marks: int
    overall_percentage: float
    module_wise_scores: dict
    question_evaluations: list[dict]
    missing_requirements: list[str]
    diagram_deficiencies: list[str]
    equation_deficiencies: list[str]
    scheme_coverage: float
    strong_areas: list[str]
    weak_areas: list[str]


class ExamReadinessRequest(BaseModel):
    """Request schema for evaluating student exam readiness."""
    evaluations: Optional[list[dict]] = Field(default=None, description="List of evaluation results")
    performance_summary: Optional[dict] = Field(default=None, description="Optional precomputed performance summary")
    document_id: Optional[UUID] = Field(default=None, description="Optional document ID filter")


class ExamReadinessResponse(BaseModel):
    """Response schema for VTU exam readiness metrics."""
    readiness_score: float
    readiness_percentage: int
    readiness_level: str
    overall_percentage: float
    module_readiness: list[dict]
    strong_topics: list[str]
    weak_topics: list[str]
    must_revise: list[str]
    must_practice_questions: list[str]
    must_practice_diagrams: list[str]
    scheme_coverage: float
    previous_question_preparation: float
    recommended_final_revision_days: int
    improvement_priorities: list[str]


class FinalRevisionRequest(BaseModel):
    """Request schema for generating final revision roadmap."""
    evaluations: Optional[list[dict]] = Field(default=None, description="List of evaluation results")
    document_id: Optional[UUID] = Field(default=None, description="Optional document ID filter")