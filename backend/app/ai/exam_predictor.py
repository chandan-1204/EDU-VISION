"""
app/ai/exam_predictor.py
------------------------

VTU Exam Prediction & Question Priority Intelligence Engine for EDU VISION.

Combines:
- Historical Previous Question Paper evidence (frequency, exam years, mark levels)
- VTU Scheme of Evaluation criteria (mark distribution, expected points)
- Textbook context presence & grounding

Provides deterministic, evidence-based exam priority scoring, priority
classification ("Very High", "High", "Medium", "Low"), grounded reasoning,
and recommended preparation ordering.

IMPORTANT:
- This is an EVIDENCE-BASED priority system, NOT speculative prediction.
- Does NOT claim a question "will definitely appear".
- Does NOT perform additional LLM calls (100% rule-based & deterministic).
- Does NOT fabricate scores, frequencies, years, or scheme points.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class ExamPrediction:
    """Structured exam priority prediction for a question or topic."""
    priority: str  # "Very High", "High", "Medium", "Low"
    priority_score: float  # 0.0 - 1.0
    confidence: float  # 0.0 - 1.0
    evidence: Dict[str, Any] = field(default_factory=dict)
    reasons: List[str] = field(default_factory=list)
    recommended_marks: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "priority": self.priority,
            "priority_score": round(self.priority_score, 2),
            "confidence": round(self.confidence, 2),
            "evidence": self.evidence,
            "reasons": self.reasons,
            "recommended_marks": self.recommended_marks,
        }


# ---------------------------------------------------------------------------
# Exam Prediction Engine
# ---------------------------------------------------------------------------

class ExamPredictionEngine:
    """
    Deterministic Exam Priority & Prediction Engine.
    
    Combines previous question frequency, year spread, Scheme of Evaluation
    presence, mark distributions, and textbook grounding.
    """

    @staticmethod
    def classify_priority(score: float) -> str:
        """
        Classify priority score (0.0 - 1.0) into discrete categories:
        0.80 - 1.00 -> "Very High"
        0.60 - 0.79 -> "High"
        0.40 - 0.59 -> "Medium"
        0.00 - 0.39 -> "Low"
        """
        score = max(0.0, min(1.0, score))
        if score >= 0.80:
            return "Very High"
        elif score >= 0.60:
            return "High"
        elif score >= 0.40:
            return "Medium"
        else:
            return "Low"

    def predict(
        self,
        question: str,
        topic: str = "",
        module: Optional[str] = None,
        marks: Optional[int] = None,
        question_type: str = "general",
        previous_analysis: Optional[Any] = None,
        scheme_analysis: Optional[Any] = None,
        retrieved_context: str = "",
    ) -> ExamPrediction:
        """
        Predict exam priority and calculate evidence-based score.
        """
        # Extract previous paper evidence
        prev_count = 0
        prev_years: List[str] = []
        prev_marks: List[int] = []
        freq_topics: List[str] = []

        if previous_analysis is not None:
            if isinstance(previous_analysis, dict):
                prev_count = previous_analysis.get("previous_question_count", 0) or previous_analysis.get("question_count", 0)
                prev_years = previous_analysis.get("previous_exam_years", []) or previous_analysis.get("exam_years", [])
                prev_marks = previous_analysis.get("frequently_asked_marks", [])
                freq_topics = previous_analysis.get("frequently_asked_topics", [])
            else:
                for attr in ["question_count", "previous_question_count"]:
                    val = getattr(previous_analysis, attr, None)
                    if val is not None and type(val) in (int, float, str):
                        try:
                            prev_count = int(val)
                            break
                        except ValueError:
                            pass
                for attr in ["previous_exam_years", "exam_years"]:
                    val = getattr(previous_analysis, attr, None)
                    if isinstance(val, (list, tuple)):
                        prev_years = [str(y) for y in val]
                        break
                for attr in ["frequently_asked_marks", "marks"]:
                    val = getattr(previous_analysis, attr, None)
                    if isinstance(val, (list, tuple)):
                        prev_marks = [int(m) for m in val if type(m) in (int, float, str)]
                        break
                for attr in ["frequently_asked_topics", "topics"]:
                    val = getattr(previous_analysis, attr, None)
                    if isinstance(val, (list, tuple)):
                        freq_topics = [str(t) for t in val]
                        break

        # Extract Scheme evidence
        scheme_avail = False
        scheme_mark_dist: Dict[str, int] = {}
        scheme_points: List[str] = []

        if scheme_analysis is not None:
            if isinstance(scheme_analysis, dict):
                scheme_avail = bool(scheme_analysis.get("scheme_available", False))
                scheme_mark_dist = scheme_analysis.get("mark_distribution", {}) or {}
                scheme_points = scheme_analysis.get("expected_points", []) or []
            else:
                s_av = getattr(scheme_analysis, "scheme_available", None)
                if isinstance(s_av, bool):
                    scheme_avail = s_av
                s_dist = getattr(scheme_analysis, "mark_distribution", None)
                if isinstance(s_dist, dict):
                    scheme_mark_dist = s_dist
                s_pts = getattr(scheme_analysis, "expected_points", None)
                if isinstance(s_pts, (list, tuple)):
                    scheme_points = [str(p) for p in s_pts]

        # Filter malformed OCR fragments from scheme_points if any
        scheme_points = [
            p for p in scheme_points
            if p and not p.startswith("=") and not p.startswith(":") and len(p.strip()) > 1
        ]

        textbook_supported = bool(retrieved_context and len(retrieved_context.strip()) > 30)

        # -------------------------------------------------------------------
        # No Evidence Fallback
        # -------------------------------------------------------------------
        if prev_count == 0 and not scheme_avail:
            reasons = ["No previous question paper evidence is available."]
            if textbook_supported:
                reasons.append("Topic is present in authorized textbook context.")
                # Textbook only priority
                p_score = 0.35
                conf = 0.25
                p_class = "Low"
            else:
                p_score = 0.0
                conf = 0.0
                p_class = "Low"

            ev_dict = {
                "previous_question_frequency": 0,
                "previous_exam_years": [],
                "previous_marks": [],
                "scheme_available": False,
                "scheme_mark_distribution": {},
                "textbook_supported": textbook_supported,
            }
            return ExamPrediction(
                priority=p_class,
                priority_score=p_score,
                confidence=conf,
                evidence=ev_dict,
                reasons=reasons,
                recommended_marks=min(marks, 10) if marks else None,
            )

        # -------------------------------------------------------------------
        # Calculate Evidence Sub-Scores
        # -------------------------------------------------------------------
        # 1. Frequency Score (max 0.35)
        # 1 occurrence -> 0.15, 2 -> 0.25, 3+ -> 0.35
        if prev_count >= 3:
            s_freq = 0.35
        elif prev_count == 2:
            s_freq = 0.25
        elif prev_count == 1:
            s_freq = 0.15
        else:
            s_freq = 0.0

        # 2. Year Spread Score (max 0.20)
        unique_years = len(set(prev_years))
        if unique_years >= 3:
            s_year = 0.20
        elif unique_years == 2:
            s_year = 0.15
        elif unique_years == 1:
            s_year = 0.10
        else:
            s_year = 0.0

        # 3. Scheme Score (max 0.25)
        if scheme_avail and len(scheme_mark_dist) > 0:
            s_scheme = 0.25
        elif scheme_avail:
            s_scheme = 0.15
        else:
            s_scheme = 0.0

        # 4. Mark Alignment Score (max 0.10)
        s_mark = 0.0
        if marks is not None:
            if marks in prev_marks or any(v == marks for v in scheme_mark_dist.values()):
                s_mark = 0.10

        # 5. Textbook Support Score (max 0.10)
        s_textbook = 0.10 if textbook_supported else 0.0

        # Total Priority Score (max 1.0)
        total_score = min(1.0, s_freq + s_year + s_scheme + s_mark + s_textbook)
        priority_class = self.classify_priority(total_score)

        # Confidence Score calculation
        # Evaluates richness & multi-source consistency of evidence
        c_components = 0
        if prev_count > 0:
            c_components += 1
        if unique_years > 1:
            c_components += 1
        if scheme_avail:
            c_components += 1
        if textbook_supported:
            c_components += 1

        confidence = min(0.95, 0.25 * c_components + (0.15 if prev_count >= 3 else 0.0))
        if prev_count == 0 and not scheme_avail:
            confidence = 0.25 if textbook_supported else 0.0

        # -------------------------------------------------------------------
        # Build Evidence Dictionary & Grounded Reasons
        # -------------------------------------------------------------------
        evidence_dict = {
            "previous_question_frequency": prev_count,
            "previous_exam_years": sorted(list(set(prev_years))),
            "previous_marks": prev_marks,
            "scheme_available": scheme_avail,
            "scheme_mark_distribution": scheme_mark_dist,
            "textbook_supported": textbook_supported,
        }

        reasons: List[str] = []
        if prev_count > 0:
            if prev_count > 1:
                reasons.append(f"Repeated in previous examination papers ({prev_count} occurrences)")
            else:
                reasons.append("Appeared in previous examination papers")

        if unique_years > 1:
            reasons.append(f"Asked across multiple exam sessions ({', '.join(sorted(list(set(prev_years))))})")
        elif unique_years == 1:
            reasons.append(f"Asked in {prev_years[0]} exam session")

        if scheme_avail:
            if scheme_mark_dist:
                alloc_str = ", ".join(f"{k}: {v}M" for k, v in scheme_mark_dist.items())
                reasons.append(f"Appears in VTU Scheme of Evaluation ({alloc_str})")
            else:
                reasons.append("Appears in VTU Scheme of Evaluation guidance")

        if textbook_supported:
            reasons.append("Has explicit textbook support")

        # Determine recommended mark level (never greater than requested marks)
        rec_marks = marks
        if rec_marks is None and prev_marks:
            rec_marks = max(prev_marks)
        if rec_marks is None:
            rec_marks = 10
        if marks is not None:
            rec_marks = min(marks, rec_marks)

        return ExamPrediction(
            priority=priority_class,
            priority_score=total_score,
            confidence=confidence,
            evidence=evidence_dict,
            reasons=reasons,
            recommended_marks=rec_marks,
        )

    def rank_module_topics(
        self,
        module: str,
        retrieved_topics: List[str],
        previous_analysis: Optional[Any] = None,
        scheme_analysis: Optional[Any] = None,
    ) -> Dict[str, List[str]]:
        """
        Categorize module topics into high and medium priority lists based on evidence.
        """
        freq_topics: Set[str] = set()
        if previous_analysis is not None:
            if hasattr(previous_analysis, "frequently_asked_topics"):
                freq_topics = set(getattr(previous_analysis, "frequently_asked_topics", []) or [])
            elif isinstance(previous_analysis, dict):
                freq_topics = set(previous_analysis.get("frequently_asked_topics", []))

        scheme_topics: Set[str] = set()
        if scheme_analysis is not None:
            if hasattr(scheme_analysis, "expected_points"):
                scheme_topics = set(getattr(scheme_analysis, "expected_points", []) or [])
            elif isinstance(scheme_analysis, dict):
                scheme_topics = set(scheme_analysis.get("expected_points", []))

        high_p: List[str] = []
        med_p: List[str] = []

        all_topics = list(dict.fromkeys(retrieved_topics + list(freq_topics) + list(scheme_topics)))

        for t in all_topics:
            t_clean = t.strip()
            if not t_clean or len(t_clean) < 2 or t_clean.startswith("=") or t_clean.startswith(":"):
                continue

            t_lower = t_clean.lower()
            is_freq = any(t_lower in ft.lower() or ft.lower() in t_lower for ft in freq_topics)
            is_scheme = any(t_lower in st.lower() or st.lower() in t_lower for st in scheme_topics)

            if is_freq or is_scheme:
                if t_clean not in high_p:
                    high_p.append(t_clean)
            else:
                if t_clean not in med_p and t_clean not in high_p:
                    med_p.append(t_clean)

        return {
            "module": module or "Module 5",
            "high_priority_topics": high_p,
            "medium_priority_topics": med_p,
        }

    def build_preparation_order(
        self,
        question: str,
        topic: str,
        prediction: ExamPrediction,
        scheme_analysis: Optional[Any] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generate deterministic preparation order steps for students.
        """
        steps: List[Dict[str, Any]] = []
        rec_marks = prediction.recommended_marks or 10

        # Step 1: Primary Question / Topic
        reason_1 = " + ".join(prediction.reasons[:2]) if prediction.reasons else "Core module concept"
        steps.append({
            "priority": 1,
            "topic": topic or "Primary Exam Topic",
            "reason": reason_1,
            "recommended_marks": rec_marks,
        })

        # Step 2: Scheme Evaluation Requirements (if available)
        if prediction.evidence.get("scheme_available"):
            mark_dist = prediction.evidence.get("scheme_mark_distribution", {})
            for idx, (component, allocated_m) in enumerate(mark_dist.items(), start=2):
                steps.append({
                    "priority": idx,
                    "topic": component,
                    "reason": f"Appears in Scheme evaluation points ({allocated_m} Marks)",
                    "recommended_marks": min(allocated_m, rec_marks),
                })
        elif prediction.evidence.get("previous_question_frequency", 0) > 0:
            steps.append({
                "priority": 2,
                "topic": f"{topic} Variations & Definitions",
                "reason": "Repeated previous-question paper evidence",
                "recommended_marks": min(7, rec_marks),
            })

        return steps
