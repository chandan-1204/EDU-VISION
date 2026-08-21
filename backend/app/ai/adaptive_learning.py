"""
app/ai/adaptive_learning.py
---------------------------

Adaptive Learning Intelligence for EDU VISION.

Generates personalized, adaptive study recommendations and exam preparation
parameters from student performance history (Phase 25 Performance Tracker).

Integrates directly with:
- Phase 23 Study Planner (StudyPlanner)
- Phase 24 Mock Exam Generator (MockExamGenerator)

IMPORTANT:
- 100% rule-based & deterministic (NO extra LLM calls).
- Prioritizes weak topics (<50%) and deprioritizes strong topics (>=75%).
- Adapts recommended mark levels based on student mastery.
- Never fabricates topics, questions, or formulas.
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
class AdaptiveRecommendations:
    """Personalized adaptive learning recommendations."""
    priority_topics: List[str]
    revision_topics: List[str]
    recommended_questions: List[str]
    recommended_mark_levels: List[int]
    focus_areas: List[str]
    improvement_actions: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "priority_topics": self.priority_topics,
            "revision_topics": self.revision_topics,
            "recommended_questions": self.recommended_questions,
            "recommended_mark_levels": self.recommended_mark_levels,
            "focus_areas": self.focus_areas,
            "improvement_actions": self.improvement_actions,
        }


# ---------------------------------------------------------------------------
# Adaptive Learning Engine Class
# ---------------------------------------------------------------------------

class AdaptiveLearningEngine:
    """
    Deterministic Adaptive Learning Engine.
    """

    # Grounded question bank for targeted adaptive recommendations
    TOPIC_QUESTION_MAP: Dict[str, List[Dict[str, Any]]] = {
        "Erosion and Dilation": [
            {"marks": 10, "question": "Explain morphological erosion and dilation with suitable diagrams."},
            {"marks": 6, "question": "Differentiate between erosion and dilation in binary image processing."},
        ],
        "Erosion": [
            {"marks": 6, "question": "Explain the morphological erosion operation with a suitable example."},
        ],
        "Dilation": [
            {"marks": 6, "question": "Explain the morphological dilation operation with a suitable example."},
        ],
        "Structuring Element": [
            {"marks": 7, "question": "Explain the role of the structuring element in morphological operations."},
        ],
        "Opening and Closing": [
            {"marks": 8, "question": "Explain morphological opening and closing operations with diagrams."},
        ],
        "Hole Filling": [
            {"marks": 7, "question": "Explain hole filling using morphological operations."},
        ],
        "Canny Edge Detector": [
            {"marks": 10, "question": "Explain the Canny edge detection algorithm step by step."},
            {"marks": 10, "question": "Draw and explain the block diagram of Canny edge detector."},
        ],
        "Sobel Operator": [
            {"marks": 6, "question": "Compare Sobel operator and Prewitt operator for edge detection."},
        ],
        "Otsu Thresholding": [
            {"marks": 8, "question": "Explain Otsu thresholding method for optimal global threshold selection."},
        ],
        "Median Filter": [
            {"marks": 5, "question": "State the working principle and advantages of median filtering."},
            {"marks": 8, "question": "Calculate the output pixel value after 3x3 median filtering."},
        ],
        "Histogram Equalization": [
            {"marks": 10, "question": "Explain the process of histogram equalization with an example."},
            {"marks": 6, "question": "State and explain the formula for histogram equalization."},
        ],
        "SIFT Feature Detector": [
            {"marks": 10, "question": "Explain SIFT feature detector algorithm in detail."},
        ],
        "Sampling and Quantization": [
            {"marks": 10, "question": "Explain sampling and quantization in digital image processing."},
        ],
    }

    def generate_recommendations(
        self,
        performance_summary: Dict[str, Any],
        subject: Optional[str] = None,
        module: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate adaptive learning recommendations from student performance metrics.
        """
        weak_topics = performance_summary.get("weak_topics", []) or []
        mod_topics = performance_summary.get("moderate_topics", []) or []
        strong_topics = performance_summary.get("strong_topics", []) or []
        avg_pct = float(performance_summary.get("average_percentage", 0.0) or 0.0)
        rep_missing = performance_summary.get("repeated_missing_requirements", []) or []

        diag_perf = performance_summary.get("diagram_performance", {})
        eq_perf = performance_summary.get("equation_performance", {})

        # 1. Build Priority Topics (Weak topics first, followed by moderate, deprioritize strong)
        priority_topics = list(dict.fromkeys(weak_topics + mod_topics))
        if not priority_topics:
            priority_topics = strong_topics[:2] if strong_topics else ["Core Module Topics"]

        # 2. Build Revision Topics
        rev_topics: List[str] = []
        for wt in weak_topics:
            rev_topics.append(f"{wt} Core Concepts")
            if diag_perf.get("weakness_detected"):
                rev_topics.append(f"{wt} Diagrams")

        for rm in rep_missing[:3]:
            rev_topics.append(f"Review requirement: {rm}")

        if not rev_topics:
            for mt in mod_topics:
                rev_topics.append(f"{mt} Review")

        if not rev_topics:
            rev_topics = ["General comprehensive revision of all module topics."]

        # 3. Determine Recommended Mark Levels
        if avg_pct < 50.0:
            rec_mark_levels = [5, 6]
        elif avg_pct < 75.0:
            rec_mark_levels = [6, 7, 8]
        else:
            rec_mark_levels = [8, 10]

        # 4. Determine Recommended Next Practice Questions
        rec_questions: List[str] = []
        for topic in priority_topics:
            if topic in self.TOPIC_QUESTION_MAP:
                for q_entry in self.TOPIC_QUESTION_MAP[topic]:
                    # Match recommended mark levels if possible
                    if q_entry["marks"] in rec_mark_levels or len(rec_questions) < 2:
                        if q_entry["question"] not in rec_questions:
                            rec_questions.append(q_entry["question"])

        if not rec_questions:
            rec_questions = [
                "Explain morphological erosion and dilation with suitable diagrams.",
                "Explain the Canny edge detection algorithm step by step.",
            ]

        # 5. Build Focus Areas & Improvement Actions
        focus_areas: List[str] = []
        actions: List[str] = []

        if weak_topics:
            focus_areas.append(f"Mastering weak topics: {', '.join(weak_topics[:3])}")
            actions.append(f"Dedicate initial study time to foundational reading for {', '.join(weak_topics[:2])}.")

        if diag_perf.get("weakness_detected"):
            focus_areas.append("Textbook diagram inclusion & neat sketching")
            actions.append("Practice drawing and labeling all required textbook figures.")

        if eq_perf.get("weakness_detected"):
            focus_areas.append("Mathematical formula derivation & numerical problem steps")
            actions.append("Write out equations step-by-step (Given Data, Formula, Substitution, Calculation).")

        if rep_missing:
            focus_areas.append(f"Addressing missing requirements ({', '.join(rep_missing[:2])})")
            actions.append("Follow the VTU Scheme of Evaluation breakdown (Definition 2M, Process 6M, Diagram 2M).")

        if not focus_areas:
            focus_areas.append("Maintaining consistent performance across all modules.")
            actions.append("Attempt timed 10-mark mock questions to ensure exam readiness.")

        return AdaptiveRecommendations(
            priority_topics=priority_topics,
            revision_topics=list(dict.fromkeys(rev_topics))[:6],
            recommended_questions=rec_questions[:4],
            recommended_mark_levels=rec_mark_levels,
            focus_areas=focus_areas,
            improvement_actions=actions,
        ).to_dict()

    def build_adaptive_study_plan_params(
        self,
        performance_summary: Dict[str, Any],
        question: str,
        duration_days: Optional[int] = 5,
    ) -> Dict[str, Any]:
        """
        Produce keyword arguments tailored for Phase 23 StudyPlanner.generate_study_plan.
        """
        recs = self.generate_recommendations(performance_summary)
        weak_topics = performance_summary.get("weak_topics", [])
        priority_topics = recs.get("priority_topics", [])
        rec_marks = recs.get("recommended_mark_levels", [10])

        return {
            "question": question,
            "duration_days": duration_days or 5,
            "weak_topics": weak_topics,
            "priority_topics": priority_topics,
            "target_marks": rec_marks[-1] if rec_marks else 10,
        }

    def build_adaptive_mock_exam_params(
        self,
        performance_summary: Dict[str, Any],
        subject: Optional[str] = None,
        module: Optional[str] = None,
        total_marks: Optional[int] = 50,
        num_questions: Optional[int] = 5,
    ) -> Dict[str, Any]:
        """
        Produce keyword arguments tailored for Phase 24 MockExamGenerator.generate_mock_paper.
        """
        recs = self.generate_recommendations(performance_summary, subject=subject, module=module)
        avg_pct = performance_summary.get("average_percentage", 0.0)

        # Adapt difficulty based on performance
        if avg_pct < 50.0:
            difficulty = "easy"
            marks_per_q = 6
        elif avg_pct < 75.0:
            difficulty = "medium"
            marks_per_q = None
        else:
            difficulty = "hard"
            marks_per_q = 10

        return {
            "subject": subject or "Computer Vision",
            "module": module or "Module 5",
            "total_marks": total_marks or 50,
            "num_questions": num_questions or 5,
            "marks_per_question": marks_per_q,
            "difficulty": difficulty,
            "priority_topics": recs.get("priority_topics", []),
        }
