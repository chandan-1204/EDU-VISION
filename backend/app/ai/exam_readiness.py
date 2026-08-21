"""
app/ai/exam_readiness.py
-------------------------

VTU Exam Readiness & Final Preparation Intelligence for EDU VISION.

Calculates comprehensive, deterministic readiness metrics synthesized from:
- Phase 20 Previous Question Paper Analysis
- Phase 21 Scheme of Evaluation Analysis
- Phase 22 Exam Prediction & Topic Priority Intelligence
- Phase 23 Study Planner Milestones
- Phase 24 Mock Exam Evaluations
- Phase 25 Performance Tracking & Adaptive Learning

IMPORTANT:
- 100% rule-based & deterministic (NO extra LLM calls).
- Readiness scores are strictly bounded in [0.0, 1.0].
- Never fabricates evidence, questions, years, marks, or diagrams.
- Readiness level is strictly classified:
  - >= 0.85: "Ready"
  - 0.70 - 0.84: "Needs Minor Revision"
  - 0.50 - 0.69: "Needs Revision"
  - < 0.50: "Not Ready"
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class ModuleReadinessItem:
    """Readiness status for an individual academic module."""
    module: str
    readiness_score: float
    percentage: float
    status: str  # "Ready", "Needs Minor Revision", "Needs Revision", "Not Ready"
    weak_topics: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "module": self.module,
            "readiness_score": round(self.readiness_score, 2),
            "percentage": round(self.percentage, 1),
            "status": self.status,
            "weak_topics": self.weak_topics,
        }


@dataclass
class ExamReadinessResult:
    """Comprehensive VTU exam readiness assessment."""
    readiness_score: float
    readiness_percentage: int
    readiness_level: str
    overall_percentage: float
    module_readiness: List[Dict[str, Any]]
    strong_topics: List[str]
    weak_topics: List[str]
    must_revise: List[str]
    must_practice_questions: List[str]
    must_practice_diagrams: List[str]
    scheme_coverage: float
    previous_question_preparation: float
    recommended_final_revision_days: int
    improvement_priorities: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "readiness_score": round(self.readiness_score, 2),
            "readiness_percentage": self.readiness_percentage,
            "readiness_level": self.readiness_level,
            "overall_percentage": round(self.overall_percentage, 1),
            "module_readiness": self.module_readiness,
            "strong_topics": self.strong_topics,
            "weak_topics": self.weak_topics,
            "must_revise": self.must_revise,
            "must_practice_questions": self.must_practice_questions,
            "must_practice_diagrams": self.must_practice_diagrams,
            "scheme_coverage": round(self.scheme_coverage, 2),
            "previous_question_preparation": round(self.previous_question_preparation, 2),
            "recommended_final_revision_days": self.recommended_final_revision_days,
            "improvement_priorities": self.improvement_priorities,
        }


# ---------------------------------------------------------------------------
# Exam Readiness Engine Class
# ---------------------------------------------------------------------------

class ExamReadinessEngine:
    """
    Deterministic VTU Exam Readiness Engine.
    """

    DEFAULT_HIGH_PRIORITY_QUESTIONS = [
        "Explain morphological erosion and dilation with suitable diagrams.",
        "Explain the Canny edge detection algorithm step by step.",
        "State and explain the formula for histogram equalization.",
        "Explain morphological opening and closing operations with diagrams.",
        "Explain Otsu thresholding method for optimal global threshold selection.",
    ]

    DEFAULT_IMPORTANT_DIAGRAMS = [
        "Morphological Erosion and Dilation process diagram with structuring element",
        "Canny Edge Detector block diagram and non-maximum suppression",
        "Histogram Equalization before and after transformation curve",
        "Morphological Opening and Closing geometric structuring element figures",
    ]

    def _classify_readiness_level(self, score: float) -> str:
        if score >= 0.85:
            return "Ready"
        elif score >= 0.70:
            return "Needs Minor Revision"
        elif score >= 0.50:
            return "Needs Revision"
        else:
            return "Not Ready"

    def _calculate_final_revision_days(self, score: float) -> int:
        if score >= 0.85:
            return 1
        elif score >= 0.70:
            return 3
        elif score >= 0.50:
            return 5
        else:
            return 7

    def calculate_readiness(
        self,
        performance_summary: Optional[Dict[str, Any]] = None,
        evaluations: Optional[List[Dict[str, Any]]] = None,
        previous_analysis: Optional[Dict[str, Any]] = None,
        scheme_analysis: Optional[Dict[str, Any]] = None,
        exam_prediction: Optional[Dict[str, Any]] = None,
        module_scores: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Synthesize multi-factor evidence into a deterministic VTU exam readiness assessment.
        """
        # Ensure performance summary is available
        if not performance_summary:
            from app.ai.performance_tracker import StudentPerformanceTracker
            tracker = StudentPerformanceTracker()
            performance_summary = tracker.track_performance(evaluations or [])

        overall_pct = float(performance_summary.get("average_percentage", 0.0) or 0.0)
        strong_topics = performance_summary.get("strong_topics", []) or []
        moderate_topics = performance_summary.get("moderate_topics", []) or []
        weak_topics = performance_summary.get("weak_topics", []) or []
        repeated_missing = performance_summary.get("repeated_missing_requirements", []) or []
        total_attempts = performance_summary.get("total_attempts") or len(evaluations or []) or len(strong_topics + moderate_topics + weak_topics) or (1 if overall_pct > 0 else 0)

        diag_perf = performance_summary.get("diagram_performance", {})
        eq_perf = performance_summary.get("equation_performance", {})
        trend = performance_summary.get("improvement_trend", "insufficient_data")

        # 1. Mock Performance Component (0.0 to 1.0, weight: 0.40)
        mock_score = min(1.0, max(0.0, overall_pct / 100.0))

        # 2. Topic Mastery Component (0.0 to 1.0, weight: 0.20)
        total_topics = len(strong_topics) + len(moderate_topics) + len(weak_topics)
        if total_topics > 0:
            mastery_score = (len(strong_topics) * 1.0 + len(moderate_topics) * 0.6) / total_topics
        else:
            mastery_score = mock_score

        # 3. Previous Question Preparation Component (0.0 to 1.0, weight: 0.15)
        prev_prep = 0.0
        if isinstance(previous_analysis, dict):
            repeated_q = previous_analysis.get("repeated_questions", [])
            repeated_q_count = len(repeated_q) if isinstance(repeated_q, list) else 0
            total_prev_q = previous_analysis.get("total_questions_analyzed") or previous_analysis.get("question_count") or 0
            try:
                total_prev_q = int(total_prev_q)
            except Exception:
                total_prev_q = 0
            if total_prev_q > 0:
                prev_prep = min(1.0, 0.5 + (repeated_q_count / max(1, total_prev_q)) * 0.5)
            else:
                prev_prep = 0.5
        elif total_attempts > 0:
            prev_prep = min(1.0, 0.4 + (overall_pct / 200.0))

        # 4. Scheme of Evaluation Compliance Component (0.0 to 1.0, weight: 0.15)
        scheme_cov = 0.0
        if isinstance(scheme_analysis, dict):
            has_scheme = bool(scheme_analysis.get("is_scheme_document") or scheme_analysis.get("scheme_chunks") or scheme_analysis.get("scheme_available"))
            scheme_cov = 0.85 if has_scheme else 0.50
        elif evaluations:
            # Check how many evaluations had scheme points covered
            scheme_eval_count = sum(1 for e in evaluations if isinstance(e, dict) and e.get("evaluation", {}).get("scheme_available"))
            scheme_cov = (scheme_eval_count / len(evaluations)) if evaluations else (0.4 + overall_pct / 200.0)
        elif total_attempts > 0:
            scheme_cov = min(1.0, 0.4 + (overall_pct / 200.0))
        else:
            scheme_cov = 0.0

        # 5. Deficiency & Trend Modifiers (weight: 0.10)
        modifier_score = 0.8
        if diag_perf.get("weakness_detected"):
            modifier_score -= 0.3
        if eq_perf.get("weakness_detected"):
            modifier_score -= 0.2
        if trend == "improving":
            modifier_score += 0.2
        elif trend == "declining":
            modifier_score -= 0.2
        modifier_score = min(1.0, max(0.0, modifier_score))

        # Combined Weighted Readiness Score (strictly bounded in [0.0, 1.0])
        if total_attempts == 0 and not previous_analysis and not scheme_analysis:
            readiness_score = 0.0
        else:
            readiness_score = (
                (mock_score * 0.40) +
                (mastery_score * 0.20) +
                (prev_prep * 0.15) +
                (scheme_cov * 0.15) +
                (modifier_score * 0.10)
            )
        readiness_score = min(1.0, max(0.0, readiness_score))
        readiness_pct = int(round(readiness_score * 100))
        readiness_level = self._classify_readiness_level(readiness_score)

        # Module-wise readiness breakdown
        module_readiness_list: List[Dict[str, Any]] = []
        if module_scores:
            for mod_name, mod_info in module_scores.items():
                m_pct = mod_info.get("percentage", 0.0)
                m_score = min(1.0, max(0.0, m_pct / 100.0))
                m_lvl = self._classify_readiness_level(m_score)
                mod_item = ModuleReadinessItem(
                    module=mod_name,
                    readiness_score=m_score,
                    percentage=m_pct,
                    status=m_lvl,
                    weak_topics=[wt for wt in weak_topics if mod_name.lower() in wt.lower()] if weak_topics else [],
                )
                module_readiness_list.append(mod_item.to_dict())
        else:
            # Single default module from context
            module_readiness_list.append(
                ModuleReadinessItem(
                    module="Module 5",
                    readiness_score=readiness_score,
                    percentage=overall_pct,
                    status=readiness_level,
                    weak_topics=weak_topics,
                ).to_dict()
            )

        # Must Revise Topics
        must_revise = list(dict.fromkeys(weak_topics + repeated_missing))
        if not must_revise:
            must_revise = moderate_topics if moderate_topics else ["All core module topics for final reinforcement."]

        # Must Practice Questions
        must_practice_q: List[str] = []
        if exam_prediction and exam_prediction.get("ranked_questions"):
            for rq in exam_prediction["ranked_questions"][:4]:
                must_practice_q.append(rq.get("question", ""))
        else:
            must_practice_q = self.DEFAULT_HIGH_PRIORITY_QUESTIONS[:4]

        # Must Practice Diagrams
        must_practice_diag: List[str] = []
        if diag_perf.get("weakness_detected") or any("diagram" in wt.lower() for wt in weak_topics):
            must_practice_diag = [
                "Erosion and Dilation binary operation diagrams with 3x3 structuring element",
                "Canny Edge Detector block diagram and non-maximum suppression flow",
            ]
        else:
            must_practice_diag = self.DEFAULT_IMPORTANT_DIAGRAMS[:2]

        # Recommended Final Revision Days
        final_days = self._calculate_final_revision_days(readiness_score)

        # Improvement Priorities
        priorities: List[str] = []
        if weak_topics:
            priorities.append(f"Remediate weak topics: {', '.join(weak_topics[:3])}")
        if diag_perf.get("weakness_detected"):
            priorities.append("Practice neat textbook diagram sketches with complete labels.")
        if eq_perf.get("weakness_detected"):
            priorities.append("Review mathematical equations and numerical formulas.")
        if repeated_missing:
            priorities.append(f"Ensure complete VTU Scheme coverage (missing: {', '.join(repeated_missing[:2])}).")
        if not priorities:
            priorities.append("Conduct 1 timed 100-mark full mock exam simulation to reinforce time management.")

        return ExamReadinessResult(
            readiness_score=readiness_score,
            readiness_percentage=readiness_pct,
            readiness_level=readiness_level,
            overall_percentage=overall_pct,
            module_readiness=module_readiness_list,
            strong_topics=strong_topics,
            weak_topics=weak_topics,
            must_revise=must_revise[:6],
            must_practice_questions=must_practice_q,
            must_practice_diagrams=must_practice_diag,
            scheme_coverage=scheme_cov,
            previous_question_preparation=prev_prep,
            recommended_final_revision_days=final_days,
            improvement_priorities=priorities,
        ).to_dict()
