"""
app/ai/mock_answer_evaluator.py
-------------------------------

VTU Student Answer Evaluator for EDU VISION.

Evaluates student submitted answers against:
- Retrieved course textbook context (ground truth)
- VTU Scheme of Evaluation mark distributions (Phase 21)
- Extracted Question Requirements (Phase 17/18)
- Diagram, Equation, and Numerical requirements

IMPORTANT:
- 100% rule-based & deterministic (NO extra LLM calls).
- Estimated marks MUST NEVER exceed the question's maximum marks.
- Scheme of Evaluation is evaluation guidance; textbook context is ground truth.
- Does NOT fabricate figure numbers, formulas, or scheme points.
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
class EvaluationResult:
    """Structured evaluation output for a student answer submission."""
    question: str
    maximum_marks: int
    estimated_marks: int
    score_percentage: float
    evaluation: Dict[str, Any] = field(default_factory=dict)
    feedback: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question": self.question,
            "maximum_marks": self.maximum_marks,
            "estimated_marks": self.estimated_marks,
            "score_percentage": round(self.score_percentage, 1),
            "evaluation": self.evaluation,
            "feedback": self.feedback,
        }


# ---------------------------------------------------------------------------
# Mock Answer Evaluator Class
# ---------------------------------------------------------------------------

class MockAnswerEvaluator:
    """
    Deterministic VTU Student Answer Evaluator.
    """

    def evaluate_student_answer(
        self,
        question: str,
        maximum_marks: int,
        student_answer: str,
        retrieved_context: str = "",
        scheme_analysis: Optional[Any] = None,
        retrieved_diagrams: Optional[List[Dict[str, Any]]] = None,
        requirements: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate student submitted answer against retrieved context & scheme.
        """
        max_m = max(1, min(10, maximum_marks or 10))
        ans = (student_answer or "").strip()
        ans_lower = ans.lower()
        ctx = (retrieved_context or "").strip()
        ctx_lower = ctx.lower()
        q_lower = (question or "").lower()

        # Empty answer fallback
        if not ans or len(ans) < 5:
            return EvaluationResult(
                question=question,
                maximum_marks=max_m,
                estimated_marks=0,
                score_percentage=0.0,
                evaluation={
                    "covered_points": [],
                    "missing_points": ["Complete answer submission"],
                    "scheme_points_covered": [],
                    "scheme_points_missing": [],
                    "diagram_required": "diagram" in q_lower or "figure" in q_lower,
                    "diagram_present": False,
                    "equation_required": "equation" in q_lower or "formula" in q_lower,
                    "grounding_score": 0.0,
                    "completeness_score": 0.0,
                    "scheme_available": False,
                },
                feedback={
                    "strengths": [],
                    "improvements": ["Provide a complete answer submission."],
                    "revision_topics": [question.title()],
                },
            ).to_dict()

        # Parse Scheme evidence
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
                    scheme_mark_dist = s_dist
                s_pts = getattr(scheme_analysis, "expected_points", None)
                if isinstance(s_pts, (list, tuple)):
                    scheme_points = [str(p) for p in s_pts]

        scheme_points = [p for p in scheme_points if p and not p.startswith("=") and len(p.strip()) > 1]

        # Diagram requirement check
        diagram_req = False
        if requirements is not None:
            diagram_req = bool(getattr(requirements, "diagram_required", False))
        if not diagram_req:
            diagram_req = any(w in q_lower for w in ["diagram", "sketch", "figure", "draw"]) or "Diagram" in scheme_dist

        diagram_present = any(w in ans_lower for w in ["diagram", "figure", "fig", "sketch", "drawing", "illustration", "block diagram"])

        # Equation requirement check
        equation_req = False
        if requirements is not None:
            equation_req = bool(getattr(requirements, "equation_required", False))
        if not equation_req:
            equation_req = any(w in q_lower for w in ["equation", "formula", "mathematical", "expression", "calculate"]) or "Equation" in scheme_dist

        equation_present = any(w in ans_lower for w in ["=", "+", "-", "*", "/", "sum", "equation", "formula", "integral", "matrix"])

        # Numerical requirement check
        numerical_req = False
        if requirements is not None:
            numerical_req = bool(getattr(requirements, "numerical_required", False))
        if not numerical_req:
            numerical_req = any(w in q_lower for w in ["compute", "calculate", "solve", "numerical"])

        num_components_covered = 0
        if numerical_req:
            if "given" in ans_lower or "data" in ans_lower:
                num_components_covered += 1
            if equation_present:
                num_components_covered += 1
            if any(char.isdigit() for char in ans):
                num_components_covered += 2  # Substitution + calculation

        # Key concepts matching from context / question
        ignore_words = {"explain", "suitable", "diagram", "with", "from", "that", "this", "image", "processing", "draw", "block", "what", "how"}
        raw_kws = re.findall(r"\b[a-zA-Z]{3,}\b", (ctx_lower or q_lower))
        keywords = [w for w in raw_kws if w not in ignore_words]
        keywords = list(dict.fromkeys(keywords))[:12]

        matched_kws = [kw for kw in keywords if kw in ans_lower]
        completeness_score = len(matched_kws) / max(1, len(keywords)) if keywords else 0.5

        # Boost completeness for comprehensive answer text
        if len(ans) > 100:
            completeness_score = max(completeness_score, min(1.0, len(ans.split()) / 30.0))

        grounding_score = min(1.0, completeness_score + (0.1 if ctx_lower and any(kw in ctx_lower for kw in matched_kws) else 0.0))

        # Evaluate Scheme Points
        scheme_covered: List[str] = []
        scheme_missing: List[str] = []

        for sp in scheme_points:
            sp_clean = sp.strip()
            sp_lower = sp_clean.lower()
            if any(w in ans_lower for w in sp_lower.split() if len(w) > 3):
                scheme_covered.append(sp_clean)
            else:
                scheme_missing.append(sp_clean)

        # -------------------------------------------------------------------
        # Mark Allocation Logic
        # -------------------------------------------------------------------
        assigned_marks = 0

        if scheme_avail and scheme_dist:
            # Scheme-based explicit evaluation
            for component, alloc_m in scheme_dist.items():
                c_lower = component.lower()
                if "definition" in c_lower:
                    if any(w in ans_lower for w in ["define", "definition", "refers to", "is a", "is defined"]):
                        assigned_marks += alloc_m
                    else:
                        scheme_missing.append(f"{component} ({alloc_m} Marks)")
                elif "diagram" in c_lower or "figure" in c_lower:
                    if diagram_present:
                        assigned_marks += alloc_m
                    else:
                        scheme_missing.append(f"{component} ({alloc_m} Marks)")
                elif "process" in c_lower or "explanation" in c_lower or "working" in c_lower:
                    prop = min(1.0, len(matched_kws) / max(1, len(keywords))) if keywords else 0.8
                    assigned_marks += int(round(alloc_m * max(0.5, prop)))
                else:
                    if any(w in ans_lower for w in c_lower.split() if len(w) > 3):
                        assigned_marks += alloc_m
                    else:
                        scheme_missing.append(f"{component} ({alloc_m} Marks)")

            if assigned_marks == 0 and len(ans) > 20:
                assigned_marks = int(round(max_m * completeness_score))
        else:
            # Deterministic requirement-based scoring when Scheme unavailable
            if numerical_req:
                num_score = num_components_covered / 4.0
                assigned_marks = int(round(max_m * max(completeness_score, num_score)))
            else:
                assigned_marks = int(round(max_m * completeness_score))

            # Deduct penalty for missing required diagram
            if diagram_req and not diagram_present and max_m >= 6:
                assigned_marks = max(0, assigned_marks - 2)
                scheme_missing.append("Required Diagram (2 Marks)")

            # Deduct penalty for missing required equation
            if equation_req and not equation_present and max_m >= 6:
                assigned_marks = max(0, assigned_marks - 2)
                scheme_missing.append("Required Equations/Formulas (2 Marks)")

        # HARD CONSTRAINT: Marks MUST NOT exceed maximum_marks
        final_marks = min(max_m, max(0, assigned_marks))
        if final_marks == 0 and len(ans) > 30 and matched_kws:
            final_marks = min(max_m, 1)

        score_pct = (final_marks / max_m) * 100.0

        # -------------------------------------------------------------------
        # Build Feedback & Revision Intelligence
        # -------------------------------------------------------------------
        strengths: List[str] = []
        improvements: List[str] = []
        rev_topics: List[str] = []

        if matched_kws:
            strengths.append(f"Clear coverage of technical concepts ({', '.join(matched_kws[:3])}).")
        if diagram_req and diagram_present:
            strengths.append("Included required diagram description/reference.")
        if equation_req and equation_present:
            strengths.append("Included relevant mathematical equations.")

        if diagram_req and not diagram_present:
            improvements.append("Include the required textbook diagram to earn full diagram marks.")
            rev_topics.append(f"{question} Diagrams")

        if equation_req and not equation_present:
            improvements.append("Include mathematical equations and formulas for full mark allocation.")
            rev_topics.append("Mathematical Equations & Formulas")

        if len(matched_kws) < len(keywords) // 2:
            improvements.append("Elaborate further on process steps and parameter definitions.")

        return EvaluationResult(
            question=question,
            maximum_marks=max_m,
            estimated_marks=final_marks,
            score_percentage=score_pct,
            evaluation={
                "covered_points": matched_kws,
                "missing_points": [kw for kw in keywords if kw not in matched_kws],
                "scheme_points_covered": scheme_covered,
                "scheme_points_missing": list(set(scheme_missing)),
                "diagram_required": diagram_req,
                "diagram_present": diagram_present,
                "equation_required": equation_req,
                "numerical_required": numerical_req,
                "grounding_score": round(grounding_score, 2),
                "completeness_score": round(completeness_score, 2),
                "scheme_available": scheme_avail,
            },
            feedback={
                "strengths": strengths,
                "improvements": improvements,
                "revision_topics": list(set(rev_topics)),
            },
        ).to_dict()

    def evaluate_full_exam(
        self,
        exam_paper: Dict[str, Any],
        student_answers: List[Dict[str, Any]],
        retrieved_contexts: Optional[Dict[int, str]] = None,
        scheme_analyses: Optional[Dict[int, Any]] = None,
        retrieved_diagrams: Optional[Dict[int, List[Dict[str, Any]]]] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate a complete VTU mock examination submission containing multiple answers.
        """
        questions = exam_paper.get("questions", [])
        ans_map: Dict[int, str] = {}
        for ans_item in student_answers:
            q_num = ans_item.get("question_number")
            ans_text = ans_item.get("student_answer", "")
            if q_num is not None:
                ans_map[int(q_num)] = ans_text

        q_evals: List[Dict[str, Any]] = []
        module_stats: Dict[str, Dict[str, int]] = {}
        total_obtained = 0
        total_max = 0

        missing_reqs_all: List[str] = []
        diag_defs: List[str] = []
        eq_defs: List[str] = []
        scheme_cov_count = 0
        strong_areas: List[str] = []
        weak_areas: List[str] = []

        for q in questions:
            q_num = int(q.get("question_number", len(q_evals) + 1))
            q_text = q.get("question", "")
            q_max = int(q.get("marks", 10) or 10)
            q_mod = q.get("module", "Module 5") or "Module 5"
            ans_text = ans_map.get(q_num, "")

            ctx = (retrieved_contexts or {}).get(q_num, "")
            sch = (scheme_analyses or {}).get(q_num)
            diag = (retrieved_diagrams or {}).get(q_num, [])

            eval_res = self.evaluate_student_answer(
                question=q_text,
                maximum_marks=q_max,
                student_answer=ans_text,
                retrieved_context=ctx,
                scheme_analysis=sch,
                retrieved_diagrams=diag,
            )
            eval_res["question_number"] = q_num
            eval_res["module"] = q_mod
            q_evals.append(eval_res)

            obt_m = eval_res["estimated_marks"]
            total_obtained += obt_m
            total_max += q_max

            if q_mod not in module_stats:
                module_stats[q_mod] = {"marks_obtained": 0, "maximum_marks": 0}
            module_stats[q_mod]["marks_obtained"] += obt_m
            module_stats[q_mod]["maximum_marks"] += q_max

            eval_meta = eval_res.get("evaluation", {})
            if eval_meta.get("scheme_available"):
                scheme_cov_count += 1
            if eval_meta.get("diagram_required") and not eval_meta.get("diagram_present"):
                diag_defs.append(f"Q{q_num}: {q_text[:40]}... (Missing Diagram)")
            if (eval_meta.get("equation_required") or eval_meta.get("numerical_required")) and not eval_meta.get("equation_present"):
                eq_defs.append(f"Q{q_num}: {q_text[:40]}... (Missing Equation)")

            missing_reqs_all.extend(eval_meta.get("missing_points", []))
            missing_reqs_all.extend(eval_meta.get("scheme_points_missing", []))

            pct = eval_res.get("score_percentage", 0.0)
            topic_name = q.get("topic") or q_text[:30]
            if pct >= 75.0:
                strong_areas.append(topic_name)
            elif pct < 50.0:
                weak_areas.append(topic_name)

        # Module wise aggregation
        mod_wise_scores: Dict[str, Dict[str, Any]] = {}
        for m_name, m_data in module_stats.items():
            m_obt = m_data["marks_obtained"]
            m_max = m_data["maximum_marks"]
            m_pct = (m_obt / m_max) * 100.0 if m_max > 0 else 0.0
            mod_wise_scores[m_name] = {
                "marks_obtained": m_obt,
                "maximum_marks": m_max,
                "percentage": round(m_pct, 1),
            }

        overall_pct = (total_obtained / total_max) * 100.0 if total_max > 0 else 0.0
        scheme_cov = (scheme_cov_count / len(questions)) if questions else 0.0

        return {
            "title": exam_paper.get("title", "VTU Mock Examination"),
            "subject": exam_paper.get("subject", "Computer Vision"),
            "total_marks_obtained": total_obtained,
            "total_maximum_marks": total_max,
            "overall_percentage": round(overall_pct, 1),
            "module_wise_scores": mod_wise_scores,
            "question_evaluations": q_evals,
            "missing_requirements": list(dict.fromkeys(missing_reqs_all)),
            "diagram_deficiencies": diag_defs,
            "equation_deficiencies": eq_defs,
            "scheme_coverage": round(scheme_cov, 2),
            "strong_areas": list(dict.fromkeys(strong_areas)),
            "weak_areas": list(dict.fromkeys(weak_areas)),
        }

