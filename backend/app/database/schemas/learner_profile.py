"""
app/database/schemas/learner_profile.py
-----------------------------------------

Pydantic schemas for Phase 34 Explainable Student Performance Classification
and Learner Profile.

Design Principles:
- 100% explainable, deterministic, and objective.
- No intelligence, talent, or fixed ability terminology.
- Explicit null/insufficient-data semantics.
- Structured output ready for Phase 35 learning gap detection.
"""

from __future__ import annotations

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class LearnerClassificationEnum(str, Enum):
    """
    Standardized classification categories for a student's current
    demonstrated academic performance state.
    """
    NEEDS_IMPROVEMENT = "NEEDS_IMPROVEMENT"
    DEVELOPING = "DEVELOPING"
    GOOD = "GOOD"
    HIGH_PERFORMING = "HIGH_PERFORMING"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class ConfidenceLevelEnum(str, Enum):
    """
    Confidence in classification based on volume and consistency of evidence.
    """
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INSUFFICIENT = "INSUFFICIENT"


class DataSufficiencyEnum(str, Enum):
    """
    Data sufficiency level based on number of evaluated attempts.
    """
    NONE = "none"
    LIMITED = "limited"
    SUFFICIENT = "sufficient"


class LearnerProfileResponse(BaseModel):
    """
    Explainable Learner Profile response schema.
    """
    student_id: str = Field(..., description="Student User UUID string.")
    full_name: str = Field(..., description="Student full name.")
    classification: LearnerClassificationEnum = Field(
        ...,
        description="Current performance state classification.",
    )
    display_label: str = Field(
        ...,
        description="Display-friendly label (e.g. 'High Performing', 'Developing').",
    )
    confidence: ConfidenceLevelEnum = Field(
        ...,
        description="Confidence level in the classification.",
    )
    data_sufficiency: DataSufficiencyEnum = Field(
        ...,
        description="Sufficiency of evaluation evidence: none, limited, or sufficient.",
    )
    overall_score: Optional[float] = Field(
        default=None,
        description="All-time overall score percentage (0-100), null if insufficient data.",
    )
    recent_score: Optional[float] = Field(
        default=None,
        description="Recent score percentage from latest evaluation window.",
    )
    trend: Optional[str] = Field(
        default=None,
        description="Performance trend: 'improving', 'stable', 'declining', or null.",
    )
    strengths: List[str] = Field(
        default_factory=list,
        description="Consistently strong modules or topics.",
    )
    areas_needing_attention: List[str] = Field(
        default_factory=list,
        description="Modules or topics requiring additional practice or revision.",
    )
    reasons: List[str] = Field(
        default_factory=list,
        description="Bulleted, non-judgmental human-readable explanation sentences.",
    )
    evidence_count: int = Field(
        ...,
        description="Number of evaluated attempts providing the empirical evidence.",
    )
    generated_at: str = Field(
        ...,
        description="ISO 8601 UTC timestamp of learner profile generation.",
    )
