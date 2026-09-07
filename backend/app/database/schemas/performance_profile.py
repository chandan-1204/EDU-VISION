"""
app/database/schemas/performance_profile.py
--------------------------------------------

Pydantic schemas for Phase 33 Student Performance Intelligence Profile.

All fields have explicit null/unavailability semantics.
No "Poor/Average/Good/Talented" classification is applied here.
Every metric returned to the student includes an explanation string.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class TopicPerformanceMetric(BaseModel):
    """Performance breakdown for a single topic/module area."""

    topic: str = Field(..., description="Academic topic or concept name.")
    attempts: int = Field(..., description="Number of questions attempted on this topic.")
    questions_attempted: int = Field(..., description="Total individual questions on this topic.")
    average_score: Optional[float] = Field(
        default=None,
        description="Average score percentage for this topic (0–100). null if insufficient data.",
    )
    accuracy_percentage: Optional[float] = Field(
        default=None,
        description="Marks obtained / maximum marks × 100. null if no attempts.",
    )
    strength_indicator: str = Field(
        ...,
        description="'strong' (≥75%), 'moderate' (≥50%), 'weak' (<50%), or 'insufficient_data'.",
    )
    trend: Optional[str] = Field(
        default=None,
        description="'improving', 'stable', 'declining', or null if fewer than 2 attempts.",
    )


class StudentPerformanceProfile(BaseModel):
    """
    Comprehensive, explainable performance profile for a student.

    All metrics are derived from persisted EvaluationAttempt records.
    Fields are null when no data exists — never fabricated as zeros.
    Trend and consistency require at least 2 attempts.
    """

    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------

    student_id: str
    full_name: str
    usn: Optional[str] = None
    branch: Optional[str] = None
    semester: Optional[int] = None
    college_id: Optional[str] = None
    college_name: Optional[str] = None

    # ------------------------------------------------------------------
    # Activity Counts
    # ------------------------------------------------------------------

    total_attempts: int = Field(
        ...,
        description="Total number of individually evaluated questions.",
    )
    total_questions_attempted: int = Field(
        ...,
        description="Total individual answer submissions stored server-side.",
    )
    data_availability: str = Field(
        ...,
        description="'none' (0 attempts), 'limited' (1–2), 'sufficient' (≥3).",
    )

    # ------------------------------------------------------------------
    # Core Performance Metrics
    # All nullable — null = no data, not zero
    # ------------------------------------------------------------------

    overall_performance_score: Optional[float] = Field(
        default=None,
        description=(
            "Overall score: total marks obtained / total maximum marks × 100. "
            "Requires at least 1 attempt."
        ),
    )
    average_mock_score: Optional[float] = Field(
        default=None,
        description="Mean of per-attempt score percentages. Requires at least 1 attempt.",
    )
    recent_performance_score: Optional[float] = Field(
        default=None,
        description=(
            "Average score of the most recent 3 attempts. "
            "Uses all attempts if fewer than 3 available."
        ),
    )
    scheme_alignment_score: Optional[float] = Field(
        default=None,
        description=(
            "Average scheme_coverage from evaluations where scheme data is available. "
            "null if no scheme data exists in any evaluation."
        ),
    )
    answer_quality_average: Optional[float] = Field(
        default=None,
        description=(
            "Average overall_quality_score from evaluation dicts where field is present. "
            "null if no quality data exists."
        ),
    )
    consistency_score: Optional[float] = Field(
        default=None,
        description=(
            "Consistency = 100 - standard_deviation(score_pct_history). "
            "Requires at least 2 attempts. null otherwise."
        ),
    )

    # ------------------------------------------------------------------
    # Trend
    # ------------------------------------------------------------------

    improvement_trend: str = Field(
        ...,
        description=(
            "'improving' (Δavg ≥ 5%), 'declining' (Δavg ≤ -5%), 'stable' (|Δ| < 5%), "
            "or 'insufficient_data' (< 2 attempts)."
        ),
    )
    improvement_trend_explanation: str = Field(
        ...,
        description="Human-readable sentence explaining the trend and its data basis.",
    )

    # ------------------------------------------------------------------
    # Topic Breakdowns
    # ------------------------------------------------------------------

    topic_performance: list[TopicPerformanceMetric] = Field(
        default_factory=list,
        description="Per-topic breakdown of performance metrics.",
    )
    strong_areas: list[str] = Field(
        default_factory=list,
        description="Topics with average ≥ 75%.",
    )
    areas_needing_attention: list[str] = Field(
        default_factory=list,
        description="Topics with average < 50%.",
    )

    # ------------------------------------------------------------------
    # Timestamps & Meta
    # ------------------------------------------------------------------

    profile_generated_at: str = Field(
        ...,
        description="ISO 8601 UTC timestamp when this profile was computed.",
    )
    most_recent_attempt_at: Optional[str] = Field(
        default=None,
        description="ISO 8601 UTC timestamp of the student's latest evaluated answer.",
    )
