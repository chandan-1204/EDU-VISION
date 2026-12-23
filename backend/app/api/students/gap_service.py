"""
app/api/students/gap_service.py
---------------------------------

Phase 35 — Learning Gap Detection & Personalized Learning Needs.

Purely deterministic diagnostic service that identifies WHAT a student needs
to improve and WHY, based on verified evaluation data from Phase 33 & Phase 34.

Design Principles:
1. Deterministic & Explainable: Explicit rules, no black-box ML.
2. Evidence-backed: Requires empirical attempts; 0 attempts produces 0 gaps.
3. No artificial zeroes: Missing rubrics do not generate false gaps.
4. Strictly Diagnostic: Identifies gaps only; NO recommendations (Phase 36).
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.api.students.performance_service import build_performance_profile
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.user import User
from app.database.repositories.evaluation_attempt_repository import (
    get_attempts_for_student,
)
from app.database.schemas.learning_gaps import (
    GapConfidenceEnum,
    GapSeverityEnum,
    GapTypeEnum,
    LearningGapItem,
    StudentLearningGapsResponse,
)
from app.database.schemas.performance_profile import StudentPerformanceProfile


# ─────────────────────────────────────────────────────────────────────────────
# Label Mapping
# ─────────────────────────────────────────────────────────────────────────────

GAP_TYPE_LABELS: Dict[GapTypeEnum, str] = {
    GapTypeEnum.CONCEPT_GAP: "Concept Gap",
    GapTypeEnum.ANSWER_WRITING_GAP: "Answer Writing Gap",
    GapTypeEnum.SCHEME_ALIGNMENT_GAP: "Scheme Alignment Gap",
    GapTypeEnum.APPLICATION_GAP: "Application Gap",
    GapTypeEnum.REVISION_GAP: "Revision Gap",
    GapTypeEnum.CONSISTENCY_GAP: "Consistency Gap",
}

APPLICATION_QUESTION_TYPES = {
    "numerical",
    "algorithm",
    "case_study",
    "diagram",
    "application",
    "practical",
    "code",
}


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Priority Scoring
# ─────────────────────────────────────────────────────────────────────────────

def _compute_priority_score(
    severity: GapSeverityEnum,
    confidence: GapConfidenceEnum,
    evidence_count: int,
    performance_score: Optional[float],
) -> float:
    """
    Deterministic priority score to rank learning gaps.

    Weights:
    - Severity: HIGH = 300, MODERATE = 200, LOW = 100
    - Confidence: HIGH = 150, MEDIUM = 100, LOW = 50
    - Evidence Count: 10 points per piece of evidence (up to 50)
    - Deficit Score: (100 - score) points
    """
    sev_weight = {GapSeverityEnum.HIGH: 300.0, GapSeverityEnum.MODERATE: 200.0, GapSeverityEnum.LOW: 100.0}
    conf_weight = {GapConfidenceEnum.HIGH: 150.0, GapConfidenceEnum.MEDIUM: 100.0, GapConfidenceEnum.LOW: 50.0}

    s_pts = sev_weight.get(severity, 100.0)
    c_pts = conf_weight.get(confidence, 50.0)
    e_pts = min(50.0, evidence_count * 10.0)
    d_pts = (100.0 - performance_score) if performance_score is not None else 50.0

    return round(s_pts + c_pts + e_pts + d_pts, 1)


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Severity & Confidence
# ─────────────────────────────────────────────────────────────────────────────

def _determine_severity(
    score: Optional[float],
    repeated_evidence: bool = False,
) -> GapSeverityEnum:
    if score is None:
        return GapSeverityEnum.MODERATE
    if score < 35.0:
        return GapSeverityEnum.HIGH
    if score < 50.0:
        return GapSeverityEnum.HIGH if repeated_evidence else GapSeverityEnum.MODERATE
    if score < 65.0:
        return GapSeverityEnum.MODERATE
    return GapSeverityEnum.LOW


def _determine_confidence(evidence_count: int) -> GapConfidenceEnum:
    if evidence_count >= 3:
        return GapConfidenceEnum.HIGH
    if evidence_count == 2:
        return GapConfidenceEnum.MEDIUM
    return GapConfidenceEnum.LOW


# ─────────────────────────────────────────────────────────────────────────────
# Gap Detection Engine
# ─────────────────────────────────────────────────────────────────────────────

def detect_learning_gaps(
    db: Session,
    student_user: User,
    performance_profile: Optional[StudentPerformanceProfile] = None,
) -> StudentLearningGapsResponse:
    """
    Diagnose all active learning gaps for a student based on verified performance data.

    Returns:
        StudentLearningGapsResponse sorted by priority score descending.
    """
    now_iso = datetime.now(timezone.utc).isoformat()

    # 1. Fetch raw attempts and performance profile
    attempts: List[EvaluationAttempt] = get_attempts_for_student(db, student_user.id, limit=500)
    n = len(attempts)

    # Zero-data gate: New student with 0 attempts has NO false gaps
    if n == 0:
        return StudentLearningGapsResponse(
            student_id=str(student_user.id),
            full_name=student_user.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            primary_gap_type=None,
            gaps=[],
            generated_at=now_iso,
        )

    profile: StudentPerformanceProfile = (
        performance_profile
        if performance_profile is not None
        else build_performance_profile(db, student_user)
    )

    detected_gaps: List[LearningGapItem] = []

    # 2. Group attempts by topic
    topic_buckets: Dict[str, Dict[str, Any]] = {}
    for a in attempts:
        raw_topic = (a.topic or "").strip()
        topic = raw_topic if raw_topic else "General"

        if topic not in topic_buckets:
            topic_buckets[topic] = {
                "module": a.module,
                "obtained": 0,
                "maximum": 0,
                "count": 0,
                "attempts": [],
                "scores": [],
                "scheme_scores": [],
                "quality_scores": [],
                "question_types": [],
            }

        tb = topic_buckets[topic]
        if not tb["module"] and a.module:
            tb["module"] = a.module
        tb["obtained"] += a.estimated_marks
        tb["maximum"] += a.maximum_marks
        tb["count"] += 1
        tb["attempts"].append(a)
        tb["scores"].append(a.score_percentage)
        if a.question_type:
            tb["question_types"].append(a.question_type.lower())

        ev = a.evaluation or {}
        sc = ev.get("scheme_coverage")
        if sc is not None:
            try:
                tb["scheme_scores"].append(float(sc))
            except (ValueError, TypeError):
                pass

        aq_dict = ev.get("answer_quality") or {}
        aq_score = aq_dict.get("overall_quality_score") if isinstance(aq_dict, dict) else ev.get("overall_quality_score")
        if aq_score is not None:
            try:
                tb["quality_scores"].append(float(aq_score))
            except (ValueError, TypeError):
                pass

    # ── DETECTOR A: Topic-level Concept Gaps ──────────────────────────────────
    for topic, data in topic_buckets.items():
        count = data["count"]
        total_max = data["maximum"]
        total_obt = data["obtained"]
        topic_acc = round((total_obt / total_max) * 100.0, 1) if total_max > 0 else 0.0
        module = data["module"]
        scores = data["scores"]

        # Concept Gap requires low accuracy (< 50%) with evidence
        if topic_acc < 50.0:
            # If 1 attempt, confidence is LOW. If >= 2, confidence increases.
            repeated = count >= 2
            sev = _determine_severity(topic_acc, repeated_evidence=repeated)
            conf = _determine_confidence(count)
            priority = _compute_priority_score(sev, conf, count, topic_acc)

            evidence = [
                f"{count} evaluated attempt{'s' if count != 1 else ''} with an average accuracy of {topic_acc:.1f}%.",
            ]
            if count >= 2:
                recent_sub = scores[:2]  # attempts are newest first
                recent_avg = sum(recent_sub) / len(recent_sub)
                evidence.append(f"Recent attempts on this topic average {recent_avg:.1f}%.")

            detected_gaps.append(
                LearningGapItem(
                    topic=topic,
                    module=module,
                    gap_type=GapTypeEnum.CONCEPT_GAP,
                    gap_type_label=GAP_TYPE_LABELS[GapTypeEnum.CONCEPT_GAP],
                    severity=sev,
                    performance_score=topic_acc,
                    evidence_count=count,
                    trend="declining" if len(scores) >= 2 and scores[0] < scores[-1] else None,
                    confidence=conf,
                    priority_score=priority,
                    evidence=evidence,
                    explanation=f"Repeated low performance ({topic_acc:.1f}%) on {topic} indicates difficulty understanding the foundational concepts.",
                )
            )

    # ── DETECTOR B: Answer-Writing Gaps ───────────────────────────────────────
    # Conceptual understanding is reasonable (>= 50%), but evaluated answer quality is weak (< 50%)
    for topic, data in topic_buckets.items():
        count = data["count"]
        total_max = data["maximum"]
        total_obt = data["obtained"]
        topic_acc = round((total_obt / total_max) * 100.0, 1) if total_max > 0 else 0.0
        qual_scores = data["quality_scores"]

        if topic_acc >= 50.0 and qual_scores:
            avg_qual = round(sum(qual_scores) / len(qual_scores), 1)
            if avg_qual < 50.0 and len(qual_scores) >= 2:
                sev = GapSeverityEnum.MODERATE if avg_qual < 40.0 else GapSeverityEnum.LOW
                conf = _determine_confidence(len(qual_scores))
                priority = _compute_priority_score(sev, conf, len(qual_scores), avg_qual)

                detected_gaps.append(
                    LearningGapItem(
                        topic=topic,
                        module=data["module"],
                        gap_type=GapTypeEnum.ANSWER_WRITING_GAP,
                        gap_type_label=GAP_TYPE_LABELS[GapTypeEnum.ANSWER_WRITING_GAP],
                        severity=sev,
                        performance_score=avg_qual,
                        evidence_count=len(qual_scores),
                        trend=None,
                        confidence=conf,
                        priority_score=priority,
                        evidence=[
                            f"Conceptual score is satisfactory at {topic_acc:.1f}%.",
                            f"Evaluated answer quality score is {avg_qual:.1f}% across {len(qual_scores)} evaluated answer(s).",
                        ],
                        explanation=f"Topic performance is satisfactory ({topic_acc:.1f}%), but answer structure, completeness, and technical depth remain weak ({avg_qual:.1f}%).",
                    )
                )

    # ── DETECTOR C: Scheme Alignment Gaps ─────────────────────────────────────
    # Conceptual understanding is reasonable (>= 50%), but scheme coverage is weak (< 50%)
    for topic, data in topic_buckets.items():
        count = data["count"]
        total_max = data["maximum"]
        total_obt = data["obtained"]
        topic_acc = round((total_obt / total_max) * 100.0, 1) if total_max > 0 else 0.0
        scheme_scores = data["scheme_scores"]

        if topic_acc >= 50.0 and scheme_scores:
            avg_scheme = round(sum(scheme_scores) / len(scheme_scores), 1)
            if avg_scheme < 50.0 and len(scheme_scores) >= 2:
                sev = GapSeverityEnum.MODERATE if avg_scheme < 40.0 else GapSeverityEnum.LOW
                conf = _determine_confidence(len(scheme_scores))
                priority = _compute_priority_score(sev, conf, len(scheme_scores), avg_scheme)

                detected_gaps.append(
                    LearningGapItem(
                        topic=topic,
                        module=data["module"],
                        gap_type=GapTypeEnum.SCHEME_ALIGNMENT_GAP,
                        gap_type_label=GAP_TYPE_LABELS[GapTypeEnum.SCHEME_ALIGNMENT_GAP],
                        severity=sev,
                        performance_score=avg_scheme,
                        evidence_count=len(scheme_scores),
                        trend=None,
                        confidence=conf,
                        priority_score=priority,
                        evidence=[
                            f"Conceptual understanding is {topic_acc:.1f}%.",
                            f"Scheme-of-evaluation coverage is {avg_scheme:.1f}% across {len(scheme_scores)} evaluated answers.",
                        ],
                        explanation=f"Demonstrated topic grasp is adequate ({topic_acc:.1f}%), but answers consistently miss VTU scheme-of-evaluation rubric requirements ({avg_scheme:.1f}%).",
                    )
                )

    # ── DETECTOR D: Application Gaps ──────────────────────────────────────────
    # Struggles specifically with numerical, algorithm, diagram, case-study questions
    app_attempts: List[EvaluationAttempt] = [
        a for a in attempts
        if a.question_type and a.question_type.lower() in APPLICATION_QUESTION_TYPES
    ]
    if len(app_attempts) >= 2:
        app_scores = [a.score_percentage for a in app_attempts]
        app_avg = round(sum(app_scores) / len(app_scores), 1)
        if app_avg < 50.0:
            app_types_set = sorted({a.question_type for a in app_attempts if a.question_type})
            types_str = ", ".join(app_types_set)
            sev = _determine_severity(app_avg, repeated_evidence=True)
            conf = _determine_confidence(len(app_attempts))
            priority = _compute_priority_score(sev, conf, len(app_attempts), app_avg)

            detected_gaps.append(
                LearningGapItem(
                    topic="Practical & Application Problems",
                    module=app_attempts[0].module if app_attempts[0].module else None,
                    gap_type=GapTypeEnum.APPLICATION_GAP,
                    gap_type_label=GAP_TYPE_LABELS[GapTypeEnum.APPLICATION_GAP],
                    severity=sev,
                    performance_score=app_avg,
                    evidence_count=len(app_attempts),
                    trend=None,
                    confidence=conf,
                    priority_score=priority,
                    evidence=[
                        f"{len(app_attempts)} application-focused questions evaluated ({types_str}).",
                        f"Average performance on application problems is {app_avg:.1f}%.",
                    ],
                    explanation=f"Demonstrated difficulty applying theoretical concepts to practical, numerical, or algorithmic questions ({app_avg:.1f}%).",
                )
            )

    # ── DETECTOR E: Revision Gaps ─────────────────────────────────────────────
    # Earlier performance was strong (>= 60%), but recent performance declined (< 50% or drop >= 15%)
    for topic, data in topic_buckets.items():
        scores_chron = list(reversed(data["scores"]))  # chronological order (oldest to newest)
        if len(scores_chron) >= 3:
            mid = len(scores_chron) // 2
            early = scores_chron[:mid]
            late = scores_chron[mid:]
            early_avg = sum(early) / len(early)
            late_avg = sum(late) / len(late)
            drop = early_avg - late_avg

            if early_avg >= 60.0 and (late_avg < 50.0 or drop >= 15.0):
                sev = GapSeverityEnum.HIGH if late_avg < 40.0 else GapSeverityEnum.MODERATE
                conf = _determine_confidence(len(scores_chron))
                priority = _compute_priority_score(sev, conf, len(scores_chron), round(late_avg, 1))

                detected_gaps.append(
                    LearningGapItem(
                        topic=topic,
                        module=data["module"],
                        gap_type=GapTypeEnum.REVISION_GAP,
                        gap_type_label=GAP_TYPE_LABELS[GapTypeEnum.REVISION_GAP],
                        severity=sev,
                        performance_score=round(late_avg, 1),
                        evidence_count=len(scores_chron),
                        trend="declining",
                        confidence=conf,
                        priority_score=priority,
                        evidence=[
                            f"Prior proficiency on {topic} was {early_avg:.1f}%.",
                            f"Recent performance dropped to {late_avg:.1f}% (decline of {drop:.1f}%).",
                        ],
                        explanation=f"Earlier performance on {topic} was solid ({early_avg:.1f}%), but recent scores have dropped to {late_avg:.1f}%, indicating a need for spaced revision.",
                    )
                )

    # ── DETECTOR F: Consistency Gaps ──────────────────────────────────────────
    # Large score variance across multiple attempts (N >= 3)
    if n >= 3:
        pct_history = [a.score_percentage for a in attempts]
        mean_score = sum(pct_history) / len(pct_history)
        variance = sum((x - mean_score) ** 2 for x in pct_history) / len(pct_history)
        stdev = round(math.sqrt(variance), 1)

        if stdev >= 25.0 or (profile.consistency_score is not None and profile.consistency_score < 70.0):
            consist = profile.consistency_score if profile.consistency_score is not None else round(100.0 - stdev, 1)
            sev = GapSeverityEnum.HIGH if stdev >= 35.0 else GapSeverityEnum.MODERATE
            conf = _determine_confidence(n)
            priority = _compute_priority_score(sev, conf, n, consist)

            detected_gaps.append(
                LearningGapItem(
                    topic="Exam Consistency & Execution",
                    module=None,
                    gap_type=GapTypeEnum.CONSISTENCY_GAP,
                    gap_type_label=GAP_TYPE_LABELS[GapTypeEnum.CONSISTENCY_GAP],
                    severity=sev,
                    performance_score=consist,
                    evidence_count=n,
                    trend=profile.improvement_trend if profile.improvement_trend != "insufficient_data" else None,
                    confidence=conf,
                    priority_score=priority,
                    evidence=[
                        f"Score standard deviation across {n} attempts is {stdev:.1f}%.",
                        f"Consistency score is {consist:.1f}% (threshold 70.0%).",
                    ],
                    explanation=f"Performance shows high variance across evaluations (std dev {stdev:.1f}%); structured review is needed to stabilize exam results.",
                )
            )

    # ── 3. Prioritization & Deduplication ─────────────────────────────────────
    # Sort descending by priority_score, then alphabetical by topic for tiebreaker
    detected_gaps.sort(key=lambda g: (-g.priority_score, g.topic))

    high_c = sum(1 for g in detected_gaps if g.severity == GapSeverityEnum.HIGH)
    mod_c = sum(1 for g in detected_gaps if g.severity == GapSeverityEnum.MODERATE)
    low_c = sum(1 for g in detected_gaps if g.severity == GapSeverityEnum.LOW)

    primary_gap = detected_gaps[0].gap_type if detected_gaps else None

    return StudentLearningGapsResponse(
        student_id=str(student_user.id),
        full_name=student_user.full_name,
        total_gaps=len(detected_gaps),
        high_severity_count=high_c,
        moderate_severity_count=mod_c,
        low_severity_count=low_c,
        primary_gap_type=primary_gap,
        gaps=detected_gaps,
        generated_at=now_iso,
    )
