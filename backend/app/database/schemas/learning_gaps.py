"""
app/database/schemas/learning_gaps.py
---------------------------------------

Pydantic schemas for Phase 35 Learning Gap Detection & Personalized Learning Needs.

Design Principles:
- Purely diagnostic and explainable: identifies WHAT and WHY.
- No automatic interventions or recommendations (reserved for Phase 36).
- Structured output ready for prioritization and personalized revision planning.
"""

from __future__ import annotations

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class GapTypeEnum(str, Enum):
    """Supported categories of academic learning gaps."""
    CONCEPT_GAP = "CONCEPT_GAP"
    ANSWER_WRITING_GAP = "ANSWER_WRITING_GAP"
    SCHEME_ALIGNMENT_GAP = "SCHEME_ALIGNMENT_GAP"
    APPLICATION_GAP = "APPLICATION_GAP"
    REVISION_GAP = "REVISION_GAP"
    CONSISTENCY_GAP = "CONSISTENCY_GAP"


class GapSeverityEnum(str, Enum):
    """Explainable severity level of the identified learning gap."""
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"


class GapConfidenceEnum(str, Enum):
    """Confidence level in the detection based on evidence volume and consistency."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class LearningGapItem(BaseModel):
    """Detailed diagnostic object for a specific identified learning gap."""
    topic: str = Field(..., description="Academic topic or subject area of the gap.")
    module: Optional[str] = Field(default=None, description="Module identifier if available.")
    gap_type: GapTypeEnum = Field(..., description="Category of learning gap.")
    gap_type_label: str = Field(..., description="Human-friendly label (e.g., 'Concept Gap').")
    severity: GapSeverityEnum = Field(..., description="Severity level: HIGH, MODERATE, or LOW.")
    performance_score: Optional[float] = Field(
        default=None,
        description="Empirical score percentage on this topic or metric (0-100).",
    )
    evidence_count: int = Field(..., description="Number of evaluated questions/attempts used as evidence.")
    trend: Optional[str] = Field(
        default=None,
        description="Performance trend: 'improving', 'stable', 'declining', or null.",
    )
    confidence: GapConfidenceEnum = Field(..., description="Confidence: HIGH, MEDIUM, or LOW.")
    priority_score: float = Field(..., description="Deterministic priority score for sorting.")
    evidence: List[str] = Field(default_factory=list, description="Specific supporting evidence bullet points.")
    explanation: str = Field(..., description="Concise human-readable explanation of the gap.")


class StudentLearningGapsResponse(BaseModel):
    """Student-level response object aggregating all identified learning gaps."""
    student_id: str = Field(..., description="Student user UUID.")
    full_name: str = Field(..., description="Student full name.")
    total_gaps: int = Field(..., description="Total number of learning gaps detected.")
    high_severity_count: int = Field(..., description="Count of HIGH severity gaps.")
    moderate_severity_count: int = Field(..., description="Count of MODERATE severity gaps.")
    low_severity_count: int = Field(..., description="Count of LOW severity gaps.")
    primary_gap_type: Optional[GapTypeEnum] = Field(
        default=None,
        description="Dominant or most critical gap type for this student.",
    )
    gaps: List[LearningGapItem] = Field(
        default_factory=list,
        description="Deterministic priority-sorted list of learning gaps.",
    )
    generated_at: str = Field(..., description="ISO 8601 UTC timestamp when profile was generated.")
