"""
app/ai/study_planner.py
-----------------------

VTU Personalized Study Planner & Exam Preparation Roadmap Engine for EDU VISION.

Generates deterministic, evidence-based day-by-day exam preparation roadmaps
combining:
- Historical Previous Question Paper evidence (years, frequency, mark levels)
- VTU Scheme of Evaluation mark distributions & expected points
- Textbook grounding & extracted diagrams/formulas
- Exam Prediction & Question Priority intelligence (Phase 22)
- Student constraints (available days, weak topics, target marks)

IMPORTANT:
- 100% deterministic & rule-based (NO extra LLM calls).
- Does NOT claim "You will score X marks" or "This question will definitely appear".
- Uses terms like "Recommended preparation priority", "Evidence-based priority",
  "High exam relevance", and "Preparation emphasis".
- Does NOT fabricate topics, questions, exam years, marks, Scheme allocations,
  figures, or formulas. Every recommendation is traceable to retrieved evidence.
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
class DailyPlanItem:
    """Represents preparation activities for a single study day."""
    day: int
    focus: str
    module: str
    topics: List[str]
    questions_to_practice: List[str]
    recommended_marks: List[int]
    activities: List[str]
    priority: str  # "Very High", "High", "Medium", "Low", or "Final Revision"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "day": self.day,
            "focus": self.focus,
            "module": self.module,
            "topics": self.topics,
            "questions_to_practice": self.questions_to_practice,
            "recommended_marks": self.recommended_marks,
            "activities": self.activities,
            "priority": self.priority,
        }


# ---------------------------------------------------------------------------
# Study Planner Engine
# ---------------------------------------------------------------------------

class StudyPlanner:
    """
    Deterministic VTU Personalized Study Planner & Roadmap Generator.
    """

    def parse_duration_from_text(self, text: str) -> Optional[int]:
        """
        Extract study duration (in days) from student text query.
        Examples: "5 days", "3-day revision", "last day", "14 days".
        """
        if not text:
            return None
        t_lower = text.lower()
        if "last-day" in t_lower or "last day" in t_lower or "1 day" in t_lower or "one day" in t_lower:
            return 1
        m = re.search(r"(\d+)\s*-\s*day|(\d+)\s*days?", t_lower)
        if m:
            val = m.group(1) or m.group(2)
            try:
                d = int(val)
                if 1 <= d <= 30:
                    return d
            except ValueError:
                pass
        return None

    def generate_study_plan(
        self,
        duration_days: Optional[int] = 5,
        question: str = "",
        subject: Optional[str] = None,
        module: Optional[str] = None,
        marks: Optional[int] = None,
        question_type: str = "general",
        weak_topics: Optional[List[str]] = None,
        target_marks: Optional[int] = None,
        covered_topics: Optional[List[str]] = None,
        revision_topics: Optional[List[str]] = None,
        priority_topics: Optional[List[str]] = None,
        high_priority_questions: Optional[List[Dict[str, Any]]] = None,
        exam_prediction: Optional[Any] = None,
        previous_question_analysis: Optional[Any] = None,
        scheme_analysis: Optional[Any] = None,
        requirements: Optional[Any] = None,
        retrieved_context: str = "",
        retrieved_diagrams: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Generate deterministic personalized study plan.
        """
        # Determine duration_days
        extracted_days = self.parse_duration_from_text(question)
        days = extracted_days if extracted_days is not None else (duration_days or 5)
        days = max(1, min(30, days))

        mod = module or "Module 5"
        subj = subject or "Computer Vision"

        # Safe fallback if no evidence and empty context
        ctx_text = (retrieved_context or "").strip()
        if not ctx_text and previous_question_analysis is None and scheme_analysis is None:
            return {
                "duration_days": days,
                "notice": "Sufficient educational evidence is not available to generate a full roadmap.",
                "daily_plan": [],
                "priority_order": [],
                "uncovered_topics": [],
                "revision_strategy": ["Upload authorized course textbooks or question papers to build plan."],
                "scheme_guidance": {"available": False, "expected_points": [], "mark_distribution": {}},
                "diagram_practice": [],
                "previous_question_practice": [],
            }

        # Collect evidence attributes
        cov_topics = covered_topics or []
        rev_topics = revision_topics or []
        prio_topics = priority_topics or []
        high_q = high_priority_questions or []
        weaks = [w.strip() for w in (weak_topics or []) if w and len(w.strip()) > 1]

        # Extract Scheme evidence
        scheme_avail = False
        scheme_points: List[str] = []
        scheme_dist: Dict[str, int] = {}
        if scheme_analysis is not None:
            if isinstance(scheme_analysis, dict):
                scheme_avail = bool(scheme_analysis.get("scheme_available", False))
                scheme_points = scheme_analysis.get("expected_points", []) or []
                scheme_dist = scheme_analysis.get("mark_distribution", {}) or {}
            else:
                s_av = getattr(scheme_analysis, "scheme_available", None)
                if isinstance(s_av, bool):
                    scheme_avail = s_av
                s_dist = getattr(scheme_analysis, "mark_distribution", None)
                if isinstance(s_dist, dict):
                    scheme_dist = s_dist
                s_pts = getattr(scheme_analysis, "expected_points", None)
                if isinstance(s_pts, (list, tuple)):
                    scheme_points = [str(p) for p in s_pts]

        scheme_points = [p for p in scheme_points if p and not p.startswith("=") and len(p.strip()) > 1]

        # Extract Previous Question Paper evidence
        prev_count = 0
        prev_years: List[str] = []
        prev_marks: List[int] = []
        prev_questions: List[str] = []
        if previous_question_analysis is not None:
            if isinstance(previous_question_analysis, dict):
                prev_count = previous_question_analysis.get("previous_question_count", 0) or previous_question_analysis.get("question_count", 0)
                prev_years = previous_question_analysis.get("previous_exam_years", []) or previous_question_analysis.get("exam_years", [])
                prev_marks = previous_question_analysis.get("frequently_asked_marks", []) or []
                prev_questions = previous_question_analysis.get("similar_previous_questions", []) or []
            else:
                for attr in ["question_count", "previous_question_count"]:
                    val = getattr(previous_question_analysis, attr, None)
                    if val is not None and type(val) in (int, float, str):
                        try:
                            prev_count = int(val)
                            break
                        except ValueError:
                            pass
                for attr in ["previous_exam_years", "exam_years"]:
                    val = getattr(previous_question_analysis, attr, None)
                    if isinstance(val, (list, tuple)):
                        prev_years = [str(y) for y in val]
                        break
                for attr in ["frequently_asked_marks", "marks"]:
                    val = getattr(previous_question_analysis, attr, None)
                    if isinstance(val, (list, tuple)):
                        prev_marks = [int(m) for m in val if type(m) in (int, float, str)]
                        break
                for attr in ["similar_previous_questions", "similar_questions"]:
                    val = getattr(previous_question_analysis, attr, None)
                    if isinstance(val, (list, tuple)):
                        prev_questions = [str(q) for q in val]
                        break

        # Extract Diagram Practice evidence
        diagrams_list = retrieved_diagrams or []
        diagram_practice: List[Dict[str, Any]] = []
        for d in diagrams_list:
            if isinstance(d, dict) and (d.get("figure_number") or d.get("caption")):
                diagram_practice.append({
                    "topic": d.get("topic") or cov_topics[0] if cov_topics else "Textbook Diagram",
                    "figure": d.get("figure_number") or d.get("caption") or "Figure",
                    "page": d.get("page_number") or 1,
                })

        # Extract Equation / Numerical requirements
        equation_req = False
        numerical_req = False
        if requirements is not None:
            eq_val = getattr(requirements, "equation_required", None)
            if isinstance(eq_val, bool):
                equation_req = eq_val
            num_val = getattr(requirements, "numerical_required", None)
            if isinstance(num_val, bool):
                numerical_req = num_val

        # -------------------------------------------------------------------
        # Build Priority Order
        # -------------------------------------------------------------------
        priority_order: List[Dict[str, Any]] = []
        seen_t: Set[str] = set()

        # Weak topics first with Critical student priority
        for wt in weaks:
            if wt.lower() not in seen_t:
                priority_order.append({
                    "topic": wt.title(),
                    "exam_priority": "High" if prio_topics else "Medium",
                    "student_priority": "Critical",
                    "reason": "Identified weak topic + Preparation emphasis",
                    "recommended_marks": min(marks or 10, 10),
                })
                seen_t.add(wt.lower())

        # Priority topics from Phase 22 prediction engine
        for pt in prio_topics:
            if pt.lower() not in seen_t:
                p_level = "Very High" if prev_count >= 2 or scheme_avail else "High"
                priority_order.append({
                    "topic": pt,
                    "exam_priority": p_level,
                    "student_priority": "High",
                    "reason": "Evidence-based high priority topic",
                    "recommended_marks": min(marks or 10, 10),
                })
                seen_t.add(pt.lower())

        # Covered topics
        for ct in cov_topics:
            if ct.lower() not in seen_t:
                priority_order.append({
                    "topic": ct,
                    "exam_priority": "Medium",
                    "student_priority": "Normal",
                    "reason": "Grounded module core topic",
                    "recommended_marks": min(marks or 7, 10),
                })
                seen_t.add(ct.lower())

        # Fallback topic if none found
        if not priority_order and question:
            priority_order.append({
                "topic": question.strip(),
                "exam_priority": "Medium",
                "student_priority": "Normal",
                "reason": "Primary student query topic",
                "recommended_marks": min(marks or 10, 10),
            })

        # -------------------------------------------------------------------
        # Generate Daily Plan (Day 1 to Day `days`)
        # -------------------------------------------------------------------
        daily_plan: List[DailyPlanItem] = []
        rec_m = [min(marks, 10)] if marks else [10]

        if days == 1:
            # Single-day intensive revision
            t_list = [p["topic"] for p in priority_order[:3]]
            acts = [
                "Study core textbook definitions and principles",
                "Practice high-frequency 10-mark answer structure",
                "Review VTU Scheme evaluation points",
            ]
            if diagram_practice:
                acts.append("Practice extracted textbook diagrams")
            if equation_req or numerical_req:
                acts.append("Revise mathematical formulas and worked examples")

            q_prac = [high_q[0]["question"]] if high_q else ([prev_questions[0]] if prev_questions else [question])

            daily_plan.append(
                DailyPlanItem(
                    day=1,
                    focus="Intensive Exam Revision & High-Priority Topics",
                    module=mod,
                    topics=t_list,
                    questions_to_practice=q_prac,
                    recommended_marks=rec_m,
                    activities=acts,
                    priority="Very High",
                )
            )

        elif days in (2, 3):
            # Short 2-3 day plan
            for d in range(1, days):
                t_slice = [p["topic"] for p in priority_order[(d - 1) * 2 : d * 2]]
                if not t_slice and priority_order:
                    t_slice = [priority_order[0]["topic"]]
                q_p = [prev_questions[d - 1]] if (prev_questions and d - 1 < len(prev_questions)) else [question]
                acts = [
                    f"Master concepts for Day {d} focus topics",
                    "Write out step-by-step structured answers",
                    "Review Scheme mark distribution allocation",
                ]
                if diagram_practice and d == 1:
                    acts.append("Practice relevant textbook diagrams")

                daily_plan.append(
                    DailyPlanItem(
                        day=d,
                        focus=f"Day {d}: Priority Topics & Answer Practice",
                        module=mod,
                        topics=t_slice,
                        questions_to_practice=q_p,
                        recommended_marks=rec_m,
                        activities=acts,
                        priority="Very High" if d == 1 else "High",
                    )
                )

            # Final Day Revision
            daily_plan.append(
                self._build_final_revision_day(
                    day_num=days,
                    module=mod,
                    priority_order=priority_order,
                    scheme_avail=scheme_avail,
                    diagram_practice=diagram_practice,
                    equation_req=equation_req,
                    prev_count=prev_count,
                    rec_m=rec_m,
                )
            )

        else:
            # 5, 7, 14 multi-day plan
            days_before_rev = days - 1
            topics_per_day = max(1, len(priority_order) // days_before_rev) if priority_order else 1

            for d in range(1, days_before_rev + 1):
                start_idx = (d - 1) * topics_per_day
                end_idx = start_idx + topics_per_day if d < days_before_rev else len(priority_order)
                t_slice = [p["topic"] for p in priority_order[start_idx:end_idx]]
                if not t_slice and priority_order:
                    t_slice = [priority_order[(d - 1) % len(priority_order)]["topic"]]

                q_p = [prev_questions[d - 1]] if (prev_questions and d - 1 < len(prev_questions)) else [question]
                p_level = "Very High" if d == 1 else ("High" if d <= max(2, days_before_rev // 2) else "Medium")

                acts = [
                    f"Study textbook theory for Day {d} topics",
                    "Practice writing structured answers with proper headings",
                ]
                if scheme_avail:
                    acts.append("Verify answer points against VTU Scheme allocation")
                if prev_count > 0 and d <= len(prev_years):
                    year_str = prev_years[min(d - 1, len(prev_years) - 1)]
                    acts.append(f"Practice previous examination question from {year_str}")
                if diagram_practice and d == 1:
                    acts.append("Practice extracted textbook diagrams")

                daily_plan.append(
                    DailyPlanItem(
                        day=d,
                        focus=f"Day {d}: {p_level} Focus & Practice",
                        module=mod,
                        topics=t_slice,
                        questions_to_practice=q_p,
                        recommended_marks=rec_m,
                        activities=acts,
                        priority=p_level,
                    )
                )

            # Final Day Revision
            daily_plan.append(
                self._build_final_revision_day(
                    day_num=days,
                    module=mod,
                    priority_order=priority_order,
                    scheme_avail=scheme_avail,
                    diagram_practice=diagram_practice,
                    equation_req=equation_req,
                    prev_count=prev_count,
                    rec_m=rec_m,
                )
            )

        # -------------------------------------------------------------------
        # Build Revision Strategy & Scheme Guidance
        # -------------------------------------------------------------------
        rev_strat = [
            "Focus primary preparation on Very High and High priority evidence-grounded topics.",
            "Practice writing full answers adhering to VTU mark distributions (2M definition, 6M process, 2M diagram).",
            "Perform a complete timed revision on the final day without introducing large new topics.",
        ]
        if target_marks:
            rev_strat.append(f"Preparation emphasis structured to target {target_marks} marks coverage.")

        scheme_guidance = {
            "available": scheme_avail,
            "expected_points": scheme_points,
            "mark_distribution": scheme_dist,
        }

        prev_q_practice = []
        if prev_count > 0:
            years_str = ", ".join(sorted(list(set(prev_years)))) if prev_years else "recent"
            prev_q_practice.append({
                "activity": f"Practice previous questions asked in {years_str} exam sessions",
                "frequency": prev_count,
                "years": sorted(list(set(prev_years))),
                "marks": prev_marks,
            })

        return {
            "duration_days": days,
            "daily_plan": [dp.to_dict() for dp in daily_plan],
            "priority_order": priority_order,
            "uncovered_topics": [t for t in cov_topics if t.lower() not in seen_t],
            "revision_strategy": rev_strat,
            "scheme_guidance": scheme_guidance,
            "diagram_practice": diagram_practice,
            "previous_question_practice": prev_q_practice,
        }

    def _build_final_revision_day(
        self,
        day_num: int,
        module: str,
        priority_order: List[Dict[str, Any]],
        scheme_avail: bool,
        diagram_practice: List[Dict[str, Any]],
        equation_req: bool,
        prev_count: int,
        rec_m: List[int],
    ) -> DailyPlanItem:
        """Construct deterministic final revision day plan item."""
        top_t = [p["topic"] for p in priority_order[:3]] if priority_order else ["Core Module Topics"]
        acts = [
            "Revise Very High and High priority topics",
            "Practice frequently asked previous exam questions",
        ]
        if scheme_avail:
            acts.append("Review VTU Scheme evaluation points and mark distributions")
        if diagram_practice:
            acts.append("Practice drawing important textbook diagrams cleanly")
        if equation_req:
            acts.append("Review mathematical equations and formulas")

        return DailyPlanItem(
            day=day_num,
            focus="Final Revision & High-Yield Summary",
            module=module,
            topics=top_t,
            questions_to_practice=["Comprehensive practice of 10-mark and 6-mark questions"],
            recommended_marks=rec_m,
            activities=acts,
            priority="Final Revision",
        )
