"""
app/api/students/performance_service.py
-----------------------------------------

Phase 33 — Student Performance Intelligence Profile.

Aggregation service that derives StudentPerformanceProfile from
persisted EvaluationAttempt records.

Design principles:
  - 100% rule-based and deterministic. No LLM calls.
  - Null = no data. Never return misleading zeros.
  - Every metric is explained in the schema docstring.
  - Institution isolation is enforced by the caller (router).
  - Existing AI modules (StudentPerformanceTracker, MockAnswerEvaluator)
    are not modified — this service re-uses their output data.
"""

from __future__ import annotations

import logging
import math
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.repositories.evaluation_attempt_repository import (
    get_attempts_for_student,
)
from app.database.schemas.performance_profile import (
    StudentPerformanceProfile,
    TopicPerformanceMetric,
)

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Data-availability labels
# ─────────────────────────────────────────────────────────────────────────────

def _data_availability(n: int) -> str:
    if n == 0:
        return "none"
    if n <= 2:
        return "limited"
    return "sufficient"


# ─────────────────────────────────────────────────────────────────────────────
# Helper: safe standard deviation
# ─────────────────────────────────────────────────────────────────────────────

def _stdev(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    n = len(values)
    mean = sum(values) / n
    variance = sum((x - mean) ** 2 for x in values) / n
    return math.sqrt(variance)


# ─────────────────────────────────────────────────────────────────────────────
# Helper: improvement trend
# ─────────────────────────────────────────────────────────────────────────────

def _compute_trend(
    pct_history: list[float],
) -> tuple[str, str]:
    """
    Returns (trend_key, explanation_sentence).

    trend_key: "improving" | "stable" | "declining" | "insufficient_data"
    explanation: human-readable sentence citing number of attempts used.
    """
    n = len(pct_history)
    if n < 2:
        return (
            "insufficient_data",
            f"Trend analysis requires at least 2 attempts. "
            f"You have {n} recorded attempt{'s' if n != 1 else ''}.",
        )

    mid = n // 2
    first_half = pct_history[:mid]
    second_half = pct_history[mid:]
    avg_first = sum(first_half) / len(first_half)
    avg_second = sum(second_half) / len(second_half)
    delta = avg_second - avg_first

    if delta >= 5.0:
        trend = "improving"
        explanation = (
            f"Your scores improved by {delta:.1f}% comparing your earlier "
            f"{len(first_half)} attempt(s) (avg {avg_first:.1f}%) to your "
            f"more recent {len(second_half)} attempt(s) (avg {avg_second:.1f}%)."
        )
    elif delta <= -5.0:
        trend = "declining"
        explanation = (
            f"Your scores declined by {abs(delta):.1f}% comparing your earlier "
            f"{len(first_half)} attempt(s) (avg {avg_first:.1f}%) to your "
            f"more recent {len(second_half)} attempt(s) (avg {avg_second:.1f}%). "
            f"Consider revisiting weak topics."
        )
    else:
        trend = "stable"
        explanation = (
            f"Your performance is stable across {n} attempts "
            f"(earlier avg {avg_first:.1f}%, recent avg {avg_second:.1f}%, "
            f"Δ={delta:+.1f}%)."
        )

    return trend, explanation


# ─────────────────────────────────────────────────────────────────────────────
# Helper: topic breakdown
# ─────────────────────────────────────────────────────────────────────────────

def _aggregate_topic_metrics(
    attempts: list[EvaluationAttempt],
) -> list[TopicPerformanceMetric]:
    """Build per-topic performance metrics from attempt records."""

    topic_buckets: dict[str, dict[str, Any]] = {}

    for a in attempts:
        raw_topic = (a.topic or "").strip()
        topic = raw_topic if raw_topic else "General"

        if topic not in topic_buckets:
            topic_buckets[topic] = {
                "obtained": 0,
                "maximum": 0,
                "count": 0,
                "pct_history": [],
            }

        topic_buckets[topic]["obtained"] += a.estimated_marks
        topic_buckets[topic]["maximum"] += a.maximum_marks
        topic_buckets[topic]["count"] += 1
        topic_buckets[topic]["pct_history"].append(a.score_percentage)

    metrics: list[TopicPerformanceMetric] = []

    for topic, data in topic_buckets.items():
        total_max = data["maximum"]
        total_obtained = data["obtained"]
        pct_list: list[float] = data["pct_history"]
        count = data["count"]

        if total_max > 0:
            accuracy_pct = round((total_obtained / total_max) * 100.0, 1)
        else:
            accuracy_pct = None

        avg_score = round(sum(pct_list) / len(pct_list), 1) if pct_list else None

        if accuracy_pct is None:
            indicator = "insufficient_data"
        elif accuracy_pct >= 75.0:
            indicator = "strong"
        elif accuracy_pct >= 50.0:
            indicator = "moderate"
        else:
            indicator = "weak"

        # Topic-level trend requires ≥ 2 attempts
        topic_trend: str | None = None
        if len(pct_list) >= 2:
            t, _ = _compute_trend(pct_list)
            topic_trend = t

        metrics.append(
            TopicPerformanceMetric(
                topic=topic,
                attempts=count,
                questions_attempted=count,
                average_score=avg_score,
                accuracy_percentage=accuracy_pct,
                strength_indicator=indicator,
                trend=topic_trend,
            )
        )

    # Sort: strong first, then moderate, then weak, then insufficient
    order = {"strong": 0, "moderate": 1, "weak": 2, "insufficient_data": 3}
    metrics.sort(key=lambda m: (order.get(m.strength_indicator, 4), -( m.attempts)))
    return metrics


# ─────────────────────────────────────────────────────────────────────────────
# Main aggregation function
# ─────────────────────────────────────────────────────────────────────────────

def build_performance_profile(
    db: Session,
    student_user: User,
) -> StudentPerformanceProfile:
    """
    Aggregate all persisted EvaluationAttempts for a student into a
    StudentPerformanceProfile.

    Args:
        db: SQLAlchemy session.
        student_user: The User object for the student (must be STUDENT role).

    Returns:
        StudentPerformanceProfile — all metrics are null-safe.
    """

    now_iso = datetime.now(timezone.utc).isoformat()

    # ── Pull student profile metadata ─────────────────────────────────────
    sp: StudentProfile | None = getattr(student_user, "student_profile", None)
    usn = getattr(sp, "usn", None)
    branch = getattr(sp, "branch", None)
    semester = getattr(sp, "semester", None)
    college_name = None
    if getattr(student_user, "institution", None):
        college_name = getattr(student_user.institution, "name", None)

    # ── Fetch evaluation attempts ─────────────────────────────────────────
    attempts: list[EvaluationAttempt] = get_attempts_for_student(
        db, student_user.id, limit=500
    )

    n = len(attempts)
    availability = _data_availability(n)

    # ── Null-safe: no attempts ────────────────────────────────────────────
    if n == 0:
        return StudentPerformanceProfile(
            student_id=str(student_user.id),
            full_name=student_user.full_name,
            usn=usn,
            branch=branch,
            semester=semester,
            college_id=str(student_user.college_id) if student_user.college_id else None,
            college_name=college_name,
            total_attempts=0,
            total_questions_attempted=0,
            data_availability="none",
            overall_performance_score=None,
            average_mock_score=None,
            recent_performance_score=None,
            scheme_alignment_score=None,
            answer_quality_average=None,
            consistency_score=None,
            improvement_trend="insufficient_data",
            improvement_trend_explanation=(
                "No evaluation attempts found. Complete a mock exam or answer "
                "evaluation to see your performance profile."
            ),
            topic_performance=[],
            strong_areas=[],
            areas_needing_attention=[],
            profile_generated_at=now_iso,
            most_recent_attempt_at=None,
        )

    # ── Aggregate core metrics ────────────────────────────────────────────
    total_obtained = sum(a.estimated_marks for a in attempts)
    total_maximum = sum(a.maximum_marks for a in attempts)

    overall_pct: float | None = None
    if total_maximum > 0:
        overall_pct = round((total_obtained / total_maximum) * 100.0, 1)

    # Chronological order for trend (attempts are newest-first from repo)
    chron_attempts = list(reversed(attempts))
    pct_history = [a.score_percentage for a in chron_attempts]

    avg_mock_score = round(sum(pct_history) / len(pct_history), 1) if pct_history else None

    # Recent performance: last 3 (already newest-first, so first 3 reversed)
    recent_window = chron_attempts[-3:]  # last 3 chronologically
    if recent_window:
        recent_pct = [a.score_percentage for a in recent_window]
        recent_score = round(sum(recent_pct) / len(recent_pct), 1)
        recent_label_count = len(recent_window)
    else:
        recent_score = None
        recent_label_count = 0

    # Scheme alignment: average evaluation.scheme_coverage where present
    scheme_vals = []
    quality_vals = []
    for a in attempts:
        ev = a.evaluation or {}
        sc = ev.get("scheme_coverage")
        if sc is not None:
            try:
                scheme_vals.append(float(sc))
            except (ValueError, TypeError):
                pass
        # answer quality from answer_quality sub-dict
        aq_dict = ev.get("answer_quality") or {}
        aq_score = aq_dict.get("overall_quality_score") if isinstance(aq_dict, dict) else None
        if aq_score is None:
            # also try top-level overall_quality_score
            aq_score = ev.get("overall_quality_score")
        if aq_score is not None:
            try:
                quality_vals.append(float(aq_score))
            except (ValueError, TypeError):
                pass

    scheme_alignment: float | None = (
        round(sum(scheme_vals) / len(scheme_vals), 1) if scheme_vals else None
    )
    quality_avg: float | None = (
        round(sum(quality_vals) / len(quality_vals), 1) if quality_vals else None
    )

    # Consistency
    sd = _stdev(pct_history)
    consistency: float | None = round(100.0 - sd, 1) if sd is not None else None

    # Improvement trend
    trend, trend_explanation = _compute_trend(pct_history)

    # Topic breakdown (must receive chronological attempts so per-topic trends match time order!)
    topic_metrics = _aggregate_topic_metrics(chron_attempts)

    strong_areas = [
        m.topic for m in topic_metrics if m.strength_indicator == "strong"
    ]
    weak_areas = [
        m.topic for m in topic_metrics if m.strength_indicator == "weak"
    ]

    # Most recent attempt timestamp
    most_recent_at: str | None = None
    if attempts:
        most_recent_at = attempts[0].submitted_at.isoformat()

    return StudentPerformanceProfile(
        student_id=str(student_user.id),
        full_name=student_user.full_name,
        usn=usn,
        branch=branch,
        semester=semester,
        college_id=str(student_user.college_id) if student_user.college_id else None,
        college_name=college_name,
        total_attempts=n,
        total_questions_attempted=n,
        data_availability=availability,
        overall_performance_score=overall_pct,
        average_mock_score=avg_mock_score,
        recent_performance_score=recent_score,
        scheme_alignment_score=scheme_alignment,
        answer_quality_average=quality_avg,
        consistency_score=consistency,
        improvement_trend=trend,
        improvement_trend_explanation=trend_explanation,
        topic_performance=topic_metrics,
        strong_areas=strong_areas,
        areas_needing_attention=weak_areas,
        profile_generated_at=now_iso,
        most_recent_attempt_at=most_recent_at,
    )
