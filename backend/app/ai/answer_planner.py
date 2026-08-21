"""
app/ai/answer_planner.py
------------------------

VTU Marks-Aware Answer Planner for EDU VISION — Phase 14.

Produces a structured answer plan based on:
  - Marks (5, 6, 7, 8, or 10)
  - Question type
  - Whether a diagram is needed

The plan guides the Generator on how to structure the response.
It does NOT generate content itself.

Supported marks: 5, 6, 7, 8, 10
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from app.ai.question_analyzer import SUPPORTED_MARKS


# ---------------------------------------------------------------------------
# Answer plan dataclass
# ---------------------------------------------------------------------------

@dataclass
class AnswerPlan:
    """
    Structured plan for generating a VTU exam answer.

    This is consumed by the Generator to build the prompt structure.
    """

    marks: int
    question_type: str
    topic: str

    # Structure guidance
    include_introduction: bool = True
    include_definition: bool = False
    include_working: bool = False
    include_steps: bool = False
    include_examples: bool = False
    include_applications: bool = False
    include_advantages: bool = False
    include_disadvantages: bool = False
    include_comparison_table: bool = False
    include_conclusion: bool = False
    include_diagram_note: bool = False

    # Depth guidance
    approximate_points: int = 5
    depth_level: str = "moderate"  # "brief" | "moderate" | "detailed"

    # Phase 21 Scheme guidance
    scheme_available: bool = False
    scheme_expected_points: list[str] = field(default_factory=list)
    scheme_mark_distribution: dict[str, int] = field(default_factory=dict)

    # Structured section labels for the prompt
    sections: list[str] = field(default_factory=list)

    def to_prompt_instructions(self) -> str:
        """
        Convert this plan to a set of concise instructions for the Generator.

        Returns a multi-line string of bullet instructions.
        """
        lines: list[str] = []

        lines.append(f"Target marks: {self.marks}")
        lines.append(f"Question type: {self.question_type.replace('_', ' ').title()}")
        lines.append(f"Depth: {self.depth_level}")
        lines.append(
            f"Aim for approximately {self.approximate_points} well-substantiated "
            f"points/sub-sections (fewer high-quality points are better than many filler points)."
        )

        if self.scheme_available and self.scheme_expected_points:
            lines.append("SCHEME OF EVALUATION REQUIREMENTS:")
            lines.append("The VTU scheme explicitly expects the following evaluation components:")
            for pt in self.scheme_expected_points:
                m_val = self.scheme_mark_distribution.get(pt)
                if m_val is not None:
                    lines.append(f"  - {pt} ({m_val} marks)")
                else:
                    lines.append(f"  - {pt}")
            lines.append(
                "Ensure each of these expected evaluation points is covered naturally under clear headings. "
                "Do NOT output internal scheme tags, mark brackets, or raw evaluation metadata in the student-facing answer."
            )

        if self.sections:
            lines.append("Recommended structure:")
            for section in self.sections:
                lines.append(f"  - {section}")

        if getattr(self, "include_comparison_table", False):
            lines.append("MUST include a structured Markdown comparison table (| Feature | Op 1 | Op 2 |) with at least 4 key differences.")

        if getattr(self, "include_applications", False):
            lines.append("MUST include a dedicated, separate section for 'Applications & Real-World Use Cases' explaining practical binary/grayscale image processing uses.")

        if self.include_diagram_note:
            lines.append(
                "If a relevant diagram is available in the retrieved material, "
                "reference it clearly preserving the complete textbook identifier (e.g. 'Refer to Figure 9.5'). "
                "Do NOT invent or describe a diagram that was not retrieved."
            )
        else:
            lines.append(
                "Do not claim a diagram is required if none was retrieved."
            )

        if self.marks == 5:
            lines.append(
                "For 5-mark answers: Provide a concise definition/concept (1–2 sentences), 3–4 key points, and a brief grounded example. Keep it focused and avoid unnecessary filler."
            )
        elif self.marks in {6, 7}:
            lines.append(
                "For 6–7 mark answers: Provide a clear definition, core working principle/steps, and practical applications/examples where relevant. Explain 5–6 solid points."
            )
        elif self.marks >= 8:
            lines.append(
                "For high-mark questions (8–10 marks), provide substantial technical depth for EVERY requested requirement. "
                "Include introduction, concept principle, step-by-step working, equations (only if in context), role of key components, and conclusion. Write at least 3–4 detailed sentences or bullet points per section."
            )

        lines.append(
            "Use VTU/exam-oriented language. "
            "Use numbered points and sub-headings where appropriate. "
            "Bold or mark important technical terms. "
            "Do not use conversational filler. "
            "Do not say 'as an AI' or similar."
        )

        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Planner
# ---------------------------------------------------------------------------

class AnswerPlanner:
    """
    Produces a marks-aware VTU answer plan.
    """

    def plan(
        self,
        marks: int,
        question_type: str,
        topic: str,
        diagram_likely: bool = False,
        requirements: Optional[Any] = None,
        scheme_analysis: Optional[Any] = None,
    ) -> AnswerPlan:
        """
        Create an answer plan for the given marks and question type.

        Args:
            marks: One of {5, 6, 7, 8, 10}.
            question_type: From QuestionAnalyzer (e.g. 'architecture').
            topic: The topic/subject of the question.
            diagram_likely: Whether a diagram is expected.
            requirements: Optional QuestionRequirements with dynamic sub-requirement ordering.
            scheme_analysis: Optional SchemeAnalysis with evaluation points & mark distribution.

        Returns:
            AnswerPlan with structure and depth guidance.

        Raises:
            ValueError: If marks is not in SUPPORTED_MARKS.
        """
        if marks not in SUPPORTED_MARKS:
            raise ValueError(
                f"Unsupported marks: {marks}. "
                f"Supported: {sorted(SUPPORTED_MARKS)}"
            )

        plan = AnswerPlan(
            marks=marks,
            question_type=question_type,
            topic=topic,
            include_diagram_note=diagram_likely,
        )

        # Apply Scheme guidance if available
        if scheme_analysis and getattr(scheme_analysis, "scheme_available", False):
            plan.scheme_available = True
            raw_pts = getattr(scheme_analysis, "expected_points", [])
            cleaned_pts: list[str] = []
            try:
                from app.ai.scheme_retriever import is_valid_evaluation_point, clean_evaluation_label
                for pt in raw_pts:
                    if pt and is_valid_evaluation_point(pt):
                        cleaned_pts.append(clean_evaluation_label(pt))
            except Exception:
                cleaned_pts = [p.strip() for p in raw_pts if p and len(p.strip()) >= 3]

            plan.scheme_expected_points = cleaned_pts or list(raw_pts)
            plan.scheme_mark_distribution = dict(getattr(scheme_analysis, "mark_distribution", {}))
            if getattr(scheme_analysis, "diagram_required", False):
                plan.include_diagram_note = True

        # Apply marks-specific structure
        if marks == 5:
            self._plan_5_marks(plan, question_type)
        elif marks == 6:
            self._plan_6_marks(plan, question_type)
        elif marks == 7:
            self._plan_7_marks(plan, question_type)
        elif marks == 8:
            self._plan_8_marks(plan, question_type)
        elif marks == 10:
            self._plan_10_marks(plan, question_type)

        # Apply question-type-specific overlays
        self._apply_type_overlay(plan, question_type)

        # Inject dynamic ordered sections from multi-requirement extraction if provided
        if requirements:
            if getattr(requirements, "comparison_required", False):
                plan.include_comparison_table = True
            if getattr(requirements, "applications_required", False) or any(getattr(sr, "category", "") == "applications" for sr in getattr(requirements, "sub_requirements", [])):
                plan.include_applications = True
            if getattr(requirements, "diagram_required", False):
                plan.include_diagram_note = True

            if hasattr(requirements, "ordered_sections") and requirements.ordered_sections:
                dyn_sections = list(requirements.ordered_sections)
                if marks == 5:
                    plan.sections = dyn_sections[:4]
                elif marks in {6, 7}:
                    plan.sections = dyn_sections[:5]
                else:
                    plan.sections = dyn_sections

        return plan

    # ------------------------------------------------------------------
    # Marks-specific plans
    # ------------------------------------------------------------------

    def _plan_5_marks(self, plan: AnswerPlan, qtype: str) -> None:
        plan.depth_level = "brief"
        plan.approximate_points = 4
        plan.include_introduction = True
        plan.include_conclusion = False
        plan.sections = [
            "Concise introduction / definition (1–2 sentences)",
            "4–5 key meaningful points with concise explanation",
        ]
        if plan.include_diagram_note:
            plan.sections.append("Diagram reference if applicable")

    def _plan_6_marks(self, plan: AnswerPlan, qtype: str) -> None:
        plan.depth_level = "moderate"
        plan.approximate_points = 5
        plan.include_introduction = True
        plan.include_conclusion = False
        plan.sections = [
            "Introduction / definition",
            "5–6 key meaningful points with explanation",
        ]
        if plan.include_diagram_note:
            plan.sections.append("Diagram reference if applicable")

    def _plan_7_marks(self, plan: AnswerPlan, qtype: str) -> None:
        plan.depth_level = "moderate"
        plan.approximate_points = 6
        plan.include_introduction = True
        plan.include_conclusion = False
        plan.sections = [
            "Introduction / definition",
            "6–7 meaningful technical points",
            "Suitable example/application where relevant",
        ]
        if plan.include_diagram_note:
            plan.sections.append("Diagram reference if applicable")

    def _plan_8_marks(self, plan: AnswerPlan, qtype: str) -> None:
        plan.depth_level = "detailed"
        plan.approximate_points = 7
        plan.include_introduction = True
        plan.include_conclusion = True
        plan.sections = [
            "Detailed explanation / definition",
            "7–8 meaningful technical points / subsections",
            "Equations / process description / comparison where relevant",
            "Conclusion",
        ]
        if plan.include_diagram_note:
            plan.sections.append("Diagram reference (labeled and explained)")

    def _plan_10_marks(self, plan: AnswerPlan, qtype: str) -> None:
        plan.depth_level = "detailed"
        plan.approximate_points = 9
        plan.include_introduction = True
        plan.include_definition = True
        plan.include_conclusion = True
        plan.sections = [
            "Definition / Introduction",
            "Core concept / Principle",
            "Working / Step-by-step process",
            "Important equations (only if present in retrieved context)",
            "Role of key components / Structuring element",
            "Real-world applications / Practical examples",
            "Relevant differences / Comparison (if applicable)",
            "8–10 meaningful technical points",
            "Conclusion",
        ]
        if plan.include_diagram_note:
            plan.sections.append("Textbook diagram reference (labeled and explained from metadata)")

    # ------------------------------------------------------------------
    # Question type overlays
    # ------------------------------------------------------------------

    def _apply_type_overlay(
        self, plan: AnswerPlan, qtype: str
    ) -> None:
        """
        Adjust plan based on question type (additive overlay).
        """
        if qtype in {"differentiate", "compare", "comparison"}:
            plan.include_comparison_table = True
            if "Table" not in " ".join(plan.sections) and "Comparison" not in " ".join(plan.sections):
                plan.sections.append(
                    "Comparison table with key distinguishing points"
                )

        elif qtype == "advantages_disadvantages":
            plan.include_advantages = True
            plan.include_disadvantages = True
            plan.sections = [
                s for s in plan.sections
                if "points" not in s.lower()
            ]
            plan.sections.extend([
                "Advantages (numbered list)",
                "Disadvantages (numbered list)",
            ])

        elif qtype == "algorithm":
            plan.include_steps = True
            plan.sections.append("Algorithm steps (numbered, clear)")

        elif qtype == "working_principle":
            plan.include_working = True

        elif qtype == "applications":
            plan.include_applications = True
            plan.sections.append(
                "Real-world applications with brief context"
            )

        elif qtype == "numerical":
            plan.sections = [
                "State given information and unknowns",
                "Relevant formula / principle",
                "Step-by-step solution",
                "Final answer with units",
            ]
            plan.include_diagram_note = False  # usually not needed for numericals


# ---------------------------------------------------------------------------
# Module-level convenience function
# ---------------------------------------------------------------------------

_planner = AnswerPlanner()


def plan_answer(
    marks: int,
    question_type: str,
    topic: str,
    diagram_likely: bool = False,
    requirements: Optional[Any] = None,
    scheme_analysis: Optional[Any] = None,
) -> AnswerPlan:
    """
    Module-level convenience wrapper around AnswerPlanner.

    Args:
        marks: One of {5, 6, 7, 8, 10}.
        question_type: From QuestionAnalyzer.
        topic: Main topic/subject of the question.
        diagram_likely: Whether a diagram is expected.
        requirements: Optional QuestionRequirements for multi-requirement structure.
        scheme_analysis: Optional SchemeAnalysis with evaluation guidance.

    Returns:
        AnswerPlan with structure guidance for the Generator.
    """
    return _planner.plan(
        marks=marks,
        question_type=question_type,
        topic=topic,
        diagram_likely=diagram_likely,
        requirements=requirements,
        scheme_analysis=scheme_analysis,
    )
