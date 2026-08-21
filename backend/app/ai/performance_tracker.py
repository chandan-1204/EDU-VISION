"""
app/ai/performance_tracker.py
------------------------------

Student Performance Tracking Intelligence for EDU VISION.

Analyzes evaluated student answers (from Phase 24 VTU Mock Answer Evaluations)
and computes:
- Aggregated attempt & mark metrics
- Topic-level performance breakdowns
- Strong, moderate, and weak topic categorization
- Diagram & equation deficiency detection
- Repeated missing requirements tracking
- Longitudinal improvement trends

IMPORTANT:
- 100% rule-based & deterministic (NO extra LLM calls).
- Zero database migrations (calculates over evaluation history payloads).
- Never fabricates evaluation points, marks, or topics.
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
class TopicPerformanceItem:
    """Performance statistics for a single academic topic."""
    topic: str
    attempts: int
    marks_obtained: int
    maximum_marks: int
    percentage: float
    status: str  # "strong", "moderate", "weak"
    missing_requirements: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "attempts": self.attempts,
            "marks_obtained": self.marks_obtained,
            "maximum_marks": self.maximum_marks,
            "percentage": round(self.percentage, 1),
            "status": self.status,
            "missing_requirements": self.missing_requirements,
        }


@dataclass
class PerformanceSummary:
    """Comprehensive performance tracking summary for a student."""
    total_attempts: int
    total_questions: int
    total_marks_obtained: int
    total_maximum_marks: int
    average_percentage: float
    topic_performance: List[Dict[str, Any]]
    strong_topics: List[str]
    moderate_topics: List[str]
    weak_topics: List[str]
    repeated_missing_requirements: List[str]
    diagram_performance: Dict[str, Any]
    equation_performance: Dict[str, Any]
    improvement_trend: str  # "improving", "declining", "stable", "insufficient_data"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_attempts": self.total_attempts,
            "total_questions": self.total_questions,
            "total_marks_obtained": self.total_marks_obtained,
            "total_maximum_marks": self.total_maximum_marks,
            "average_percentage": round(self.average_percentage, 1),
            "topic_performance": self.topic_performance,
            "strong_topics": self.strong_topics,
            "moderate_topics": self.moderate_topics,
            "weak_topics": self.weak_topics,
            "repeated_missing_requirements": self.repeated_missing_requirements,
            "diagram_performance": self.diagram_performance,
            "equation_performance": self.equation_performance,
            "improvement_trend": self.improvement_trend,
        }


# ---------------------------------------------------------------------------
# Student Performance Tracker Class
# ---------------------------------------------------------------------------

class StudentPerformanceTracker:
    """
    Deterministic Student Performance Tracker.
    """

    def _extract_topic_from_question(self, question: str, default_topic: Optional[str] = None) -> str:
        """Extract a canonical topic name from question text if topic is not explicitly given."""
        if default_topic and len(default_topic.strip()) > 1:
            return default_topic.strip().title()

        q_lower = (question or "").lower()
        if "erosion" in q_lower and "dilation" in q_lower:
            return "Erosion and Dilation"
        elif "erosion" in q_lower:
            return "Erosion"
        elif "dilation" in q_lower:
            return "Dilation"
        elif "structuring element" in q_lower:
            return "Structuring Element"
        elif "opening" in q_lower or "closing" in q_lower:
            return "Opening and Closing"
        elif "hole filling" in q_lower:
            return "Hole Filling"
        elif "canny" in q_lower:
            return "Canny Edge Detector"
        elif "sobel" in q_lower:
            return "Sobel Operator"
        elif "otsu" in q_lower:
            return "Otsu Thresholding"
        elif "median" in q_lower:
            return "Median Filter"
        elif "histogram" in q_lower:
            return "Histogram Equalization"
        elif "sift" in q_lower:
            return "SIFT Feature Detector"
        elif "sampling" in q_lower or "quantization" in q_lower:
            return "Sampling and Quantization"
        
        # Fallback: clean up question title
        clean = re.sub(r"^(explain|what is|state|describe|differentiate between|calculate|draw)\s+", "", q_lower, flags=re.IGNORECASE)
        words = clean.split()[:4]
        return " ".join(words).title() if words else "General Topic"

    def track_performance(self, evaluations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compute comprehensive performance metrics from a list of evaluation records.
        """
        if not evaluations:
            return PerformanceSummary(
                total_attempts=0,
                total_questions=0,
                total_marks_obtained=0,
                total_maximum_marks=0,
                average_percentage=0.0,
                topic_performance=[],
                strong_topics=[],
                moderate_topics=[],
                weak_topics=[],
                repeated_missing_requirements=[],
                diagram_performance={
                    "attempts": 0,
                    "diagram_required_count": 0,
                    "diagram_present_count": 0,
                    "weakness_detected": False,
                },
                equation_performance={
                    "attempts": 0,
                    "equation_required_count": 0,
                    "equation_present_count": 0,
                    "weakness_detected": False,
                },
                improvement_trend="insufficient_data",
            ).to_dict()

        total_obtained = 0
        total_max = 0
        pct_history: List[float] = []

        topic_stats: Dict[str, Dict[str, Any]] = {}
        missing_req_counts: Dict[str, int] = {}

        diag_req_cnt = 0
        diag_pres_cnt = 0
        eq_req_cnt = 0
        eq_pres_cnt = 0

        for item in evaluations:
            q_text = item.get("question", "")
            topic = self._extract_topic_from_question(q_text, item.get("topic"))

            max_m = int(item.get("maximum_marks", 10) or 10)
            obt_m = int(item.get("estimated_marks", 0) or 0)
            obt_m = min(max_m, max(0, obt_m))

            pct = (obt_m / max_m) * 100.0 if max_m > 0 else 0.0
            pct_history.append(pct)

            total_obtained += obt_m
            total_max += max_m

            # Track Topic statistics
            if topic not in topic_stats:
                topic_stats[topic] = {
                    "attempts": 0,
                    "marks_obtained": 0,
                    "maximum_marks": 0,
                    "missing_requirements": set(),
                }

            topic_stats[topic]["attempts"] += 1
            topic_stats[topic]["marks_obtained"] += obt_m
            topic_stats[topic]["maximum_marks"] += max_m

            # Extract evaluation metadata
            eval_meta = item.get("evaluation", {})
            if isinstance(eval_meta, dict):
                # Diagram performance
                if eval_meta.get("diagram_required"):
                    diag_req_cnt += 1
                    if eval_meta.get("diagram_present"):
                        diag_pres_cnt += 1

                # Equation performance
                if eval_meta.get("equation_required") or eval_meta.get("numerical_required"):
                    eq_req_cnt += 1
                    if eval_meta.get("equation_present") or "formula" in str(eval_meta.get("covered_points", [])).lower():
                        eq_pres_cnt += 1

                # Missing requirements
                for mr in eval_meta.get("missing_points", []):
                    mr_str = str(mr).strip()
                    if mr_str and len(mr_str) > 2:
                        topic_stats[topic]["missing_requirements"].add(mr_str)
                        missing_req_counts[mr_str] = missing_req_counts.get(mr_str, 0) + 1

                for sm in eval_meta.get("scheme_points_missing", []):
                    sm_str = str(sm).strip()
                    if sm_str and len(sm_str) > 2:
                        topic_stats[topic]["missing_requirements"].add(sm_str)
                        missing_req_counts[sm_str] = missing_req_counts.get(sm_str, 0) + 1

        # Process topic performance items
        topic_perf_list: List[TopicPerformanceItem] = []
        strong_topics: List[str] = []
        moderate_topics: List[str] = []
        weak_topics: List[str] = []

        for t_name, t_data in topic_stats.items():
            t_max = t_data["maximum_marks"]
            t_obt = t_data["marks_obtained"]
            t_pct = (t_obt / t_max) * 100.0 if t_max > 0 else 0.0

            if t_pct >= 75.0:
                t_status = "strong"
                strong_topics.append(t_name)
            elif t_pct >= 50.0:
                t_status = "moderate"
                moderate_topics.append(t_name)
            else:
                t_status = "weak"
                weak_topics.append(t_name)

            topic_perf_list.append(
                TopicPerformanceItem(
                    topic=t_name,
                    attempts=t_data["attempts"],
                    marks_obtained=t_obt,
                    maximum_marks=t_max,
                    percentage=t_pct,
                    status=t_status,
                    missing_requirements=sorted(list(t_data["missing_requirements"])),
                )
            )

        # Repeated missing requirements (appeared in >= 2 submissions)
        repeated_missing = [req for req, count in missing_req_counts.items() if count >= 2]
        if not repeated_missing and missing_req_counts:
            repeated_missing = list(missing_req_counts.keys())[:3]

        # Diagram & Equation deficiency flags
        diag_weakness = diag_req_cnt > 0 and (diag_pres_cnt / diag_req_cnt) < 0.6
        eq_weakness = eq_req_cnt > 0 and (eq_pres_cnt / eq_req_cnt) < 0.6

        # Improvement Trend calculation
        trend = "insufficient_data"
        if len(pct_history) >= 2:
            mid = len(pct_history) // 2
            first_half = pct_history[:mid]
            second_half = pct_history[mid:]
            avg_first = sum(first_half) / len(first_half) if first_half else 0.0
            avg_second = sum(second_half) / len(second_half) if second_half else 0.0

            diff = avg_second - avg_first
            if diff >= 5.0:
                trend = "improving"
            elif diff <= -5.0:
                trend = "declining"
            else:
                trend = "stable"

        avg_overall = (total_obtained / total_max) * 100.0 if total_max > 0 else 0.0

        return PerformanceSummary(
            total_attempts=len(evaluations),
            total_questions=len(evaluations),
            total_marks_obtained=total_obtained,
            total_maximum_marks=total_max,
            average_percentage=avg_overall,
            topic_performance=[tp.to_dict() for tp in topic_perf_list],
            strong_topics=strong_topics,
            moderate_topics=moderate_topics,
            weak_topics=weak_topics,
            repeated_missing_requirements=sorted(repeated_missing),
            diagram_performance={
                "attempts": len(evaluations),
                "diagram_required_count": diag_req_cnt,
                "diagram_present_count": diag_pres_cnt,
                "weakness_detected": diag_weakness,
            },
            equation_performance={
                "attempts": len(evaluations),
                "equation_required_count": eq_req_cnt,
                "equation_present_count": eq_pres_cnt,
                "weakness_detected": eq_weakness,
            },
            improvement_trend=trend,
        ).to_dict()
