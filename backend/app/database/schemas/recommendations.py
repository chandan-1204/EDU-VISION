"""
app/database/schemas/recommendations.py
-----------------------------------------

Phase 36 — Personalized Learning Recommendation & Training Engine.

Pydantic schemas for explainable, deterministic personalized learning recommendations.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class RecommendationActionEnum(str, Enum):
    STUDY_CONCEPT = "STUDY_CONCEPT"
    REVIEW_TEXTBOOK = "REVIEW_TEXTBOOK"
    STUDY_EXAMPLE = "STUDY_EXAMPLE"
    PRACTICE_QUESTION = "PRACTICE_QUESTION"
    ANSWER_WRITING_TRAINING = "ANSWER_WRITING_TRAINING"
    SCHEME_ALIGNMENT_TRAINING = "SCHEME_ALIGNMENT_TRAINING"
    APPLICATION_PRACTICE = "APPLICATION_PRACTICE"
    REVISION = "REVISION"
    ADVANCED_LEARNING = "ADVANCED_LEARNING"


class RecommendationDifficultyEnum(str, Enum):
    FOUNDATIONAL = "FOUNDATIONAL"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED = "ADVANCED"


# ---------------------------------------------------------------------------
# Supporting Evidence & Resource Models
# ---------------------------------------------------------------------------

class RecommendedResource(BaseModel):
    """Authorized curricular document/note reference (Phase 32)."""
    document_id: str
    title: str
    subject: Optional[str] = None
    module: Optional[int] = None
    access_scope: Optional[str] = None

    model_config = {"from_attributes": True}


class TextbookEvidence(BaseModel):
    """Grounded textbook excerpt and diagram reference (Phase 29)."""
    excerpt: str
    page: Optional[int] = None
    figure_caption: Optional[str] = None
    figure_url: Optional[str] = None
    context: Optional[str] = None


class LearningAid(BaseModel):
    """
    Pedagogical aid or interactive visualizer.
    Guaranteed never to claim non-existent interactive capabilities.
    """
    type: str
    visualizer_key: Optional[str] = None
    has_interactive_visualizer: bool = False
    guidance: str


class PracticeQuestion(BaseModel):
    """VTU practice question grounded in syllabus or question bank."""
    question: str
    marks: int
    question_type: str
    difficulty: RecommendationDifficultyEnum


# ---------------------------------------------------------------------------
# Main Recommendation Item
# ---------------------------------------------------------------------------

class RecommendationItem(BaseModel):
    """A single deterministic, explainable personalized learning recommendation."""
    id: str = Field(description="Deterministic unique ID for this recommendation.")
    priority: int = Field(ge=1, description="Deterministic priority rank (1 = highest).")
    recommendation_type: RecommendationActionEnum
    title: str
    reason: str = Field(description="Deterministic answer to: WHY am I receiving this?")
    learning_gap: Optional[str] = Field(None, description="Diagnosed learning gap type from Phase 35.")
    topic: str
    module: Optional[str] = None
    difficulty: RecommendationDifficultyEnum
    estimated_effort: str = Field(description="Estimated study effort (e.g., '15 mins').")
    resource: Optional[RecommendedResource] = None
    textbook_evidence: Optional[TextbookEvidence] = None
    learning_aid: Optional[LearningAid] = None
    practice_question: Optional[PracticeQuestion] = None
    expected_outcome: str = Field(description="Concrete expected mastery goal.")

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Container Response Model
# ---------------------------------------------------------------------------

class StudentRecommendationsResponse(BaseModel):
    """Response payload for student recommendations endpoint."""
    student_id: str
    full_name: str
    learner_state: str = Field(description="Phase 34 learner classification state.")
    total_recommendations: int
    recommendations: List[RecommendationItem] = Field(default_factory=list)
    generated_at: str

    model_config = {"from_attributes": True}
