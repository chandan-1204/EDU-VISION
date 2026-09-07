"""
app/api/students/classification_service.py
--------------------------------------------

Phase 34 — Explainable Student Performance Classification & Learner Profile.

Core Design Principles:
1. Purely deterministic and rule-based: No black-box ML, 100% reproducible.
2. Non-judgmental language: Never uses fixed ability or intelligence terms
   (e.g., "talented", "smart", "dull"). Classifications describe current
   demonstrated academic performance only.
3. No artificial penalties: Missing metrics (e.g., scheme coverage or answer
   quality) renormalize weights dynamically rather than defaulting to zero.
4. Transparent evidence: Explanations clearly cite empirical scores, trend
   deltas, topic strengths, and sample sizes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional, Tuple

from app.database.schemas.learner_profile import (
    ConfidenceLevelEnum,
    DataSufficiencyEnum,
    LearnerClassificationEnum,
    LearnerProfileResponse,
)
from app.database.schemas.performance_profile import StudentPerformanceProfile


# ─────────────────────────────────────────────────────────────────────────────
# Label Mapping
# ─────────────────────────────────────────────────────────────────────────────

DISPLAY_LABELS: dict[LearnerClassificationEnum, str] = {
    LearnerClassificationEnum.NEEDS_IMPROVEMENT: "Needs Improvement",
    LearnerClassificationEnum.DEVELOPING: "Developing",
    LearnerClassificationEnum.GOOD: "Good",
    LearnerClassificationEnum.HIGH_PERFORMING: "High Performing",
    LearnerClassificationEnum.INSUFFICIENT_DATA: "Insufficient Data",
}


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Confidence Evaluation
# ─────────────────────────────────────────────────────────────────────────────

def _determine_confidence(
    total_attempts: int,
    consistency_score: Optional[float],
) -> Tuple[ConfidenceLevelEnum, DataSufficiencyEnum]:
    """
    Determine confidence and data sufficiency strictly from evidence volume
    and variance.

    Rules:
    - 0 attempts: INSUFFICIENT confidence, 'none' sufficiency.
    - 1 attempt: LOW confidence, 'limited' sufficiency.
    - 2-3 attempts: MEDIUM confidence, 'sufficient' sufficiency.
    - >= 4 attempts: HIGH confidence if consistency >= 65.0 (low variance),
      otherwise MEDIUM confidence.
    """
    if total_attempts == 0:
        return ConfidenceLevelEnum.INSUFFICIENT, DataSufficiencyEnum.NONE

    if total_attempts == 1:
        return ConfidenceLevelEnum.LOW, DataSufficiencyEnum.LIMITED

    if 2 <= total_attempts <= 3:
        return ConfidenceLevelEnum.MEDIUM, DataSufficiencyEnum.SUFFICIENT

    # >= 4 attempts
    if consistency_score is not None and consistency_score >= 65.0:
        return ConfidenceLevelEnum.HIGH, DataSufficiencyEnum.SUFFICIENT

    return ConfidenceLevelEnum.MEDIUM, DataSufficiencyEnum.SUFFICIENT


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Composite Score Calculation
# ─────────────────────────────────────────────────────────────────────────────

def _calculate_composite_score(profile: StudentPerformanceProfile) -> Optional[float]:
    """
    Calculate a deterministic composite score (0.0–100.0) from available signals.

    Base weights:
    - Recent performance: 40% (reflects current state)
    - Overall performance: 35% (reflects baseline)
    - Scheme alignment / Answer quality: 25% (reflects exam rubric rigor)

    Missing value handling:
    - If scheme or quality is missing, available signals renormalize so weights
      sum to 1.0. No metric is artificially treated as zero.
    - For 1 attempt, recent == overall, composite score equals overall score.

    Trend adjustment:
    - 'improving': +4.0 points
    - 'declining': -4.0 points
    - 'stable' / 'insufficient_data': 0.0 points
    """
    if profile.overall_performance_score is None:
        return None

    if profile.total_attempts <= 1:
        # Single attempt baseline
        return round(float(profile.overall_performance_score), 1)

    components: list[Tuple[float, float]] = []  # (score, weight)

    # 1. Overall performance
    components.append((float(profile.overall_performance_score), 0.35))

    # 2. Recent performance
    if profile.recent_performance_score is not None:
        components.append((float(profile.recent_performance_score), 0.40))
    else:
        # Fallback to overall if recent is somehow absent
        components.append((float(profile.overall_performance_score), 0.40))

    # 3. Scheme alignment and answer quality
    scheme = profile.scheme_alignment_score
    quality = profile.answer_quality_average

    if scheme is not None and quality is not None:
        components.append((float(scheme), 0.125))
        components.append((float(quality), 0.125))
    elif scheme is not None:
        components.append((float(scheme), 0.25))
    elif quality is not None:
        components.append((float(quality), 0.25))
    # If neither is present, the 0.25 weight is redistributed by renormalization

    # Calculate weighted average with dynamic renormalization
    total_weight = sum(w for _, w in components)
    if total_weight <= 0:
        return round(float(profile.overall_performance_score), 1)

    base_score = sum(s * w for s, w in components) / total_weight

    # Trend adjustment
    trend_adj = 0.0
    if profile.improvement_trend == "improving":
        trend_adj = 4.0
    elif profile.improvement_trend == "declining":
        trend_adj = -4.0

    final_score = max(0.0, min(100.0, base_score + trend_adj))
    return round(final_score, 1)


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Determine Category
# ─────────────────────────────────────────────────────────────────────────────

def _determine_classification(
    profile: StudentPerformanceProfile,
    composite_score: Optional[float],
) -> LearnerClassificationEnum:
    """
    Deterministically map composite score and topic mastery to classification.

    Thresholds:
    - composite_score is None or attempts == 0 -> INSUFFICIENT_DATA
    - composite_score >= 80.0:
      HIGH_PERFORMING unless there is a persistent critical topic failure
      (a topic with >= 2 attempts having < 40% accuracy drops to GOOD).
    - 65.0 <= composite_score < 80.0 -> GOOD
    - 50.0 <= composite_score < 65.0 -> DEVELOPING
    - composite_score < 50.0 -> NEEDS_IMPROVEMENT
    """
    if composite_score is None or profile.total_attempts == 0:
        return LearnerClassificationEnum.INSUFFICIENT_DATA

    if composite_score >= 80.0:
        # Verify no persistent weak topics (< 40% with >= 2 attempts)
        has_critical_weakness = any(
            t.accuracy_percentage is not None
            and t.accuracy_percentage < 40.0
            and t.attempts >= 2
            for t in profile.topic_performance
        )
        if has_critical_weakness:
            return LearnerClassificationEnum.GOOD
        return LearnerClassificationEnum.HIGH_PERFORMING

    if composite_score >= 65.0:
        return LearnerClassificationEnum.GOOD

    if composite_score >= 50.0:
        return LearnerClassificationEnum.DEVELOPING

    return LearnerClassificationEnum.NEEDS_IMPROVEMENT


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Generate Objective Explanations
# ─────────────────────────────────────────────────────────────────────────────

def _generate_explanations(
    profile: StudentPerformanceProfile,
    classification: LearnerClassificationEnum,
    composite_score: Optional[float],
    confidence: ConfidenceLevelEnum,
) -> List[str]:
    """
    Generate transparent, respectful, non-judgmental reason sentences.
    Cites empirical metrics, trends, and topic breakdowns.
    """
    if classification == LearnerClassificationEnum.INSUFFICIENT_DATA:
        return [
            "No evaluation attempts recorded yet. Complete mock exams or evaluations to generate your learner profile."
        ]

    reasons: List[str] = []

    # 1. Performance Summary
    rec = profile.recent_performance_score
    ovr = profile.overall_performance_score
    n = profile.total_attempts
    if rec is not None and ovr is not None:
        reasons.append(
            f"Your recent performance average is {rec:.1f}%, with an overall average of {ovr:.1f}% across {n} evaluated attempt{'s' if n != 1 else ''}."
        )
    elif ovr is not None:
        reasons.append(
            f"Your current overall performance average is {ovr:.1f}% across {n} evaluated attempt{'s' if n != 1 else ''}."
        )

    # 2. Trend Explanation
    if profile.improvement_trend == "improving":
        reasons.append(
            "Performance shows positive momentum, improving by 5% or more compared with earlier attempts."
        )
    elif profile.improvement_trend == "declining":
        reasons.append(
            "Recent scores have dipped compared with earlier attempts; targeted revision on weak topics is recommended."
        )
    elif profile.improvement_trend == "stable":
        reasons.append(
            f"Demonstrated steady performance across {n} evaluated attempt{'s' if n != 1 else ''}."
        )

    # 3. Strengths & Topics
    strengths = profile.strong_areas[:3]
    if strengths:
        reasons.append(
            f"Strongest demonstrated areas: {', '.join(strengths)}."
        )

    # 4. Areas needing attention
    weak = profile.areas_needing_attention[:3]
    if weak:
        reasons.append(
            f"Areas needing focused attention: {', '.join(weak)}."
        )
    elif profile.topic_performance:
        reasons.append(
            "No persistent weak modules or topics identified across evaluated attempts."
        )

    # 5. Scheme of evaluation alignment
    if profile.scheme_alignment_score is not None:
        sc = profile.scheme_alignment_score
        quality_desc = "strong" if sc >= 75.0 else "moderate" if sc >= 50.0 else "developing"
        reasons.append(
            f"Answer evaluation shows {quality_desc} alignment ({sc:.1f}%) with grading rubrics."
        )

    # 6. Confidence context
    if confidence == ConfidenceLevelEnum.LOW:
        reasons.append(
            "Classification is provisional with Low confidence based on a single evaluated attempt. Additional attempts will increase reliability."
        )

    return reasons


# ─────────────────────────────────────────────────────────────────────────────
# Main Classification Function
# ─────────────────────────────────────────────────────────────────────────────

def classify_learner(
    profile: StudentPerformanceProfile,
) -> LearnerProfileResponse:
    """
    Derive an explainable LearnerProfileResponse from a StudentPerformanceProfile.

    Args:
        profile: The Phase 33 StudentPerformanceProfile.

    Returns:
        LearnerProfileResponse with classification, confidence, sufficiency,
        bounded strengths, areas needing attention, and explainable reasons.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    n = profile.total_attempts

    # Insufficient Data Gate
    if n == 0 or profile.overall_performance_score is None:
        return LearnerProfileResponse(
            student_id=profile.student_id,
            full_name=profile.full_name,
            classification=LearnerClassificationEnum.INSUFFICIENT_DATA,
            display_label=DISPLAY_LABELS[LearnerClassificationEnum.INSUFFICIENT_DATA],
            confidence=ConfidenceLevelEnum.INSUFFICIENT,
            data_sufficiency=DataSufficiencyEnum.NONE,
            overall_score=None,
            recent_score=None,
            trend=None,
            strengths=[],
            areas_needing_attention=[],
            reasons=[
                "No evaluation attempts recorded yet. Complete mock exams or evaluations to generate your learner profile."
            ],
            evidence_count=0,
            generated_at=now_iso,
        )

    confidence, sufficiency = _determine_confidence(n, profile.consistency_score)
    composite_score = _calculate_composite_score(profile)
    classification = _determine_classification(profile, composite_score)
    display_label = DISPLAY_LABELS[classification]

    reasons = _generate_explanations(profile, classification, composite_score, confidence)

    # Bounded lists for strengths and areas needing attention
    strengths = profile.strong_areas[:5]
    areas_needing_attention = profile.areas_needing_attention[:5]

    trend_val = None
    if profile.improvement_trend != "insufficient_data":
        trend_val = profile.improvement_trend

    return LearnerProfileResponse(
        student_id=profile.student_id,
        full_name=profile.full_name,
        classification=classification,
        display_label=display_label,
        confidence=confidence,
        data_sufficiency=sufficiency,
        overall_score=profile.overall_performance_score,
        recent_score=profile.recent_performance_score,
        trend=trend_val,
        strengths=strengths,
        areas_needing_attention=areas_needing_attention,
        reasons=reasons,
        evidence_count=n,
        generated_at=now_iso,
    )
