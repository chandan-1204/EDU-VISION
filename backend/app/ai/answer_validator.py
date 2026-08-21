"""
app/ai/answer_validator.py
---------------------------

Phase 17 — VTU Answer Completeness & Quality Validation Module.

Validates a generated answer against:
1. Extracted question requirements
2. Retrieved textbook context
3. Diagram requirements

Computes deterministic quality scores (completeness, grounding, structure, diagram, overall)
and identifies missing requirements for targeted repair.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from app.ai.question_requirements import QuestionRequirements


@dataclass
class AnswerValidationResult:
    """
    Validation evaluation results for a generated VTU answer.
    """

    complete: bool
    missing_requirements: list[str] = field(default_factory=list)
    repairable_missing_requirements: list[str] = field(default_factory=list)
    completeness_score: float = 1.0
    grounding_score: float = 1.0
    structure_score: float = 1.0
    diagram_score: float = 1.0
    overall_score: float = 1.0
    unsupported_claims: list[str] = field(default_factory=list)

    # Phase 21 — Scheme of Evaluation Validation
    scheme_available: bool = False
    scheme_coverage: float = 0.0
    scheme_missing_requirements: list[str] = field(default_factory=list)


class AnswerValidator:
    """
    Deterministic validator for generated VTU exam answers.
    """

    def validate(
        self,
        requirements: "QuestionRequirements",
        retrieved_context: str,
        generated_answer: str,
        retrieved_diagrams: list[dict] | None = None,
        scheme_analysis: Any | None = None,
    ) -> AnswerValidationResult:
        """
        Validate answer completeness, structure, grounding, and diagram integration.

        Args:
            requirements: Extracted QuestionRequirements.
            retrieved_context: Text chunks from retrieved textbook pages.
            generated_answer: LLM generated answer string.
            retrieved_diagrams: Optional list of retrieved diagram metadata dicts.

        Returns:
            AnswerValidationResult instance.
        """

        if not generated_answer or not generated_answer.strip():
            return AnswerValidationResult(
                complete=False,
                missing_requirements=list(requirements.requirements),
                repairable_missing_requirements=[
                    req for req in requirements.requirements
                    if (retrieved_context and any(w.lower() in retrieved_context.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", req)))
                ],
                completeness_score=0.0,
                grounding_score=0.0,
                structure_score=0.0,
                diagram_score=0.0,
                overall_score=0.0,
            )

        generated_answer_str = str(generated_answer) if generated_answer is not None else ""
        ans_lower = generated_answer_str.lower()
        ctx_lower = (retrieved_context or "").lower()

        # ------------------------------------------------------------------
        # 1. Requirement Completeness & Context Support Check
        # ------------------------------------------------------------------

        missing_requirements: list[str] = []
        repairable_missing_requirements: list[str] = []
        found_count = 0

        stop_words = {"and", "the", "for", "with", "from", "that", "this", "these", "those", "using", "used", "role", "detail", "real", "world"}
        for req in requirements.requirements:
            req_lower = req.lower()
            # Category-specific alias matching
            if "application" in req_lower or "use case" in req_lower:
                found = any(w in ans_lower for w in ["application", "applications", "uses", "used in", "use cases", "real-world"])
                supported_in_ctx = any(w in ctx_lower for w in ["application", "applications", "uses", "used in", "binary image processing"])
            elif "comparison" in req_lower or "difference" in req_lower:
                found = any(w in ans_lower for w in ["comparison", "differentiate", "difference", "differences", "distinguish", "vs", "versus"]) or ("|" in ans_lower)
                supported_in_ctx = any(w in ctx_lower for w in ["compare", "comparison", "difference", "differentiate", "erosion", "dilation"])
            elif "diagram" in req_lower:
                found = any(w in ans_lower for w in ["diagram", "figure", "fig.", "illustration", "sketch", "shown in"])
                supported_in_ctx = any(w in ctx_lower for w in ["diagram", "figure", "fig", "illustration"]) or bool(retrieved_diagrams)
            elif "structuring element" in req_lower:
                found = ("structuring element" in ans_lower) or ("structuring" in ans_lower and "element" in ans_lower)
                supported_in_ctx = ("structuring element" in ctx_lower) or ("structuring" in ctx_lower)
            else:
                req_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", req) if w.lower() not in stop_words]
                if not req_words:
                    req_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", req)]
                if not req_words:
                    continue
                found = all(w in ans_lower for w in req_words) or (req_lower in ans_lower) or any(w in ans_lower for w in req_words if len(w) > 4)

                req_ctx_words = [w for w in re.findall(r"\b[a-zA-Z]{4,}\b", req) if w.lower() not in stop_words]
                supported_in_ctx = any(w in ctx_lower for w in req_ctx_words) if req_ctx_words else (req_lower in ctx_lower)

            if found:
                found_count += 1
            else:
                missing_requirements.append(req)
                if supported_in_ctx:
                    repairable_missing_requirements.append(req)

        total_reqs = len(requirements.requirements)
        completeness_score = (found_count / total_reqs) if total_reqs > 0 else 1.0
        complete = (len(missing_requirements) == 0)

        # ------------------------------------------------------------------
        # 2. Structure Score & Minimum Depth Validation
        # ------------------------------------------------------------------

        sections_found = 0
        expected_sections = list(dict.fromkeys(requirements.required_sections))

        for sec in expected_sections:
            sec_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", sec) if w.lower() not in stop_words]
            if not sec_words:
                sec_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", sec)]
            if any(w in ans_lower for w in sec_words):
                sections_found += 1

        structure_score = (sections_found / len(expected_sections)) if expected_sections else 1.0

        # Special check for comparison questions: MUST contain Markdown table
        if requirements.comparison_required:
            has_table = ("|" in generated_answer_str) and ("---" in generated_answer_str)
            if not has_table:
                structure_score *= 0.7

        # Special check for numerical questions: MUST contain step-by-step numbers/formula
        if requirements.numerical_required:
            has_calculation = any(c in generated_answer_str for c in ["=", "+", "-", "*", "/", "Result"])
            if not has_calculation:
                structure_score *= 0.6

        # Minimum reasonable depth validation based on marks
        word_count = len(generated_answer_str.split())
        if requirements.marks >= 8 and word_count < 120:
            structure_score *= 0.8
        elif requirements.marks in {6, 7} and word_count < 80:
            structure_score *= 0.85

        # ------------------------------------------------------------------
        # 3. Grounding Score
        # ------------------------------------------------------------------

        heading_words = {
            "definitions", "definition", "principles", "principle", "mechanism",
            "step", "step-by-step", "working", "comparison", "table", "feature",
            "operation", "operations", "count", "textbook", "diagram", "reference",
            "figure", "applications", "application", "real-world", "use", "cases",
            "conclusion", "introduction", "summary", "overview", "note", "section"
        }
        ans_terms = [t for t in re.findall(r"\b[A-Z][a-z]+\b", generated_answer_str) if t.lower() not in heading_words]
        grounded_count = 0
        unique_terms = list(dict.fromkeys(ans_terms))

        if unique_terms:
            for term in unique_terms:
                if term.lower() in ctx_lower or term.lower() in requirements.question.lower():
                    grounded_count += 1
            grounding_score = grounded_count / len(unique_terms)
        else:
            grounding_score = 1.0

        # ------------------------------------------------------------------
        # 4. Diagram Score & Complete Figure Identifier Validation
        # ------------------------------------------------------------------

        diagrams = retrieved_diagrams or []
        diagram_score = 1.0

        if requirements.diagram_required:
            if diagrams:
                has_diag_ref = any(
                    kw in ans_lower
                    for kw in ["refer to", "page", "figure", "diagram", "illustration", "shown in"]
                )
                diagram_score = 1.0 if has_diag_ref else 0.8
            else:
                diagram_score = 0.9

        # Extract complete retrieved figure numbers (e.g. 9.5, 9.11, 9.17 as well as 5, 11, 17)
        retrieved_fig_nums: set[str] = set()
        for d in diagrams:
            caption = d.get("caption", "") or ""
            topic = d.get("topic", "") or ""
            context = d.get("context_text", "") or ""
            combined_diag = f"{caption} {topic} {context}"

            # Full chapter.figure matches (e.g. 9.5, 9.11, 9.17)
            dot_matches = re.findall(r"\b(?:Figure|Fig\.?)\s*(\d+\.\d+)\b|\b(\d+\.\d+)\b", combined_diag, re.IGNORECASE)
            for m1, m2 in dot_matches:
                fig_str = m1 or m2
                if fig_str:
                    retrieved_fig_nums.add(fig_str)
                    if "." in fig_str:
                        retrieved_fig_nums.add(fig_str.split(".")[-1])  # add fallback single digit '5' for '9.5'

            # Single leading index in topic/caption (e.g. '5 Using erosion...', '11 (a) Noisy...')
            lead_match = re.search(r"^\s*(\d+)\b", caption) or re.search(r"^\s*(\d+)\b", topic)
            if lead_match:
                num = lead_match.group(1)
                retrieved_fig_nums.add(num)
                retrieved_fig_nums.add(f"9.{num}")  # Module 5 textbook uses chapter 9 figures like 9.5, 9.11

        # Find mentioned figure numbers in answer (both 9.5 and 5)
        mentioned_figs = re.findall(r"\b(?:Figure|Fig\.?)\s*(\d+(?:\.\d+)?)\b", generated_answer_str, re.IGNORECASE)
        for fig in mentioned_figs:
            if retrieved_fig_nums and (fig not in retrieved_fig_nums):
                # Only penalize if completely unretrieved figure number
                diagram_score *= 0.7

        # ------------------------------------------------------------------
        # 5. Scheme Coverage Calculation (Phase 21)
        # ------------------------------------------------------------------

        scheme_avail = False
        scheme_cov = 0.0
        scheme_missing: list[str] = []

        if scheme_analysis and getattr(scheme_analysis, "scheme_available", False):
            scheme_avail = True
            raw_exp_pts = getattr(scheme_analysis, "expected_points", [])
            try:
                from app.ai.scheme_retriever import is_valid_evaluation_point, clean_evaluation_label
                exp_pts = [
                    clean_evaluation_label(pt)
                    for pt in raw_exp_pts
                    if pt and is_valid_evaluation_point(pt)
                ]
            except Exception:
                exp_pts = [pt for pt in raw_exp_pts if pt and len(pt.strip()) >= 3]

            if exp_pts:
                covered_pts = 0
                for pt in exp_pts:
                    pt_lower = pt.lower()
                    pt_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", pt) if w.lower() not in stop_words]
                    found_pt = (pt_lower in ans_lower) or (pt_words and all(w in ans_lower for w in pt_words)) or (pt_words and any(w in ans_lower for w in pt_words if len(w) > 4))
                    if found_pt:
                        covered_pts += 1
                    else:
                        scheme_missing.append(pt)

                scheme_cov = round(covered_pts / len(exp_pts), 2)
            else:
                scheme_cov = 1.0

            # Update scheme_analysis object as well
            setattr(scheme_analysis, "scheme_coverage", scheme_cov)

        # ------------------------------------------------------------------
        # 6. Overall Score Calculation
        # ------------------------------------------------------------------

        overall_score = (
            0.35 * completeness_score +
            0.25 * grounding_score +
            0.25 * structure_score +
            0.15 * diagram_score
        )

        return AnswerValidationResult(
            complete=complete,
            missing_requirements=missing_requirements,
            repairable_missing_requirements=repairable_missing_requirements,
            completeness_score=round(completeness_score, 2),
            grounding_score=round(grounding_score, 2),
            structure_score=round(structure_score, 2),
            diagram_score=round(diagram_score, 2),
            overall_score=round(overall_score, 2),
            unsupported_claims=[],
            scheme_available=scheme_avail,
            scheme_coverage=scheme_cov,
            scheme_missing_requirements=scheme_missing,
        )
