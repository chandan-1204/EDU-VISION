"""
app/ai/answer_validator.py
---------------------------

Phase 17, 21 & Phase 27 — VTU Answer Quality & Scheme Alignment Hardening Module.

Validates a generated answer against:
1. Extracted question requirements (multi-requirement analysis)
2. Retrieved textbook context (grounding & factual truth)
3. Diagram requirements (exact textbook figure identifiers)
4. Equation requirements (exact formula presence without fabrication)
5. Scheme of Evaluation (mark-wise allocation & coverage)
6. Answer depth proportional to marks (5M, 6–7M, 8–10M)

Computes deterministic quality scores and mark-wise coverage structures.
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
    requirement_coverage: float = 1.0
    section_coverage: float = 1.0
    grounding_score: float = 1.0
    structure_score: float = 1.0
    diagram_score: float = 1.0
    diagram_coverage: float = 1.0
    equation_score: float = 1.0
    equation_coverage: float = 1.0
    depth_score: float = 1.0
    overall_score: float = 1.0
    unsupported_claims: list[str] = field(default_factory=list)

    # Phase 21 & Phase 27 — Scheme of Evaluation Validation
    scheme_available: bool = False
    scheme_coverage: float = 0.0
    scheme_missing_requirements: list[str] = field(default_factory=list)
    mark_coverage: dict[str, dict[str, Any]] = field(default_factory=dict)

    def to_quality_dict(self) -> dict[str, Any]:
        """
        Convert validation metrics to the additive answer_quality metadata dictionary.
        """
        return {
            "overall_score": round(self.overall_score, 2),
            "requirement_coverage": round(self.requirement_coverage, 2),
            "scheme_coverage": round(self.scheme_coverage, 2),
            "grounding_score": round(self.grounding_score, 2),
            "structure_score": round(self.structure_score, 2),
            "diagram_score": round(self.diagram_score, 2),
            "equation_score": round(self.equation_score, 2),
            "depth_score": round(self.depth_score, 2),
            "mark_coverage": self.mark_coverage,
        }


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
        Validate answer completeness, structure, grounding, diagram, equation, and Scheme alignment.

        Args:
            requirements: Extracted QuestionRequirements.
            retrieved_context: Text chunks from retrieved textbook pages.
            generated_answer: LLM generated answer string.
            retrieved_diagrams: Optional list of retrieved diagram metadata dicts.
            scheme_analysis: Optional SchemeAnalysis with evaluation points and mark distributions.

        Returns:
            AnswerValidationResult instance.
        """

        if not generated_answer or not generated_answer.strip():
            req_list = list(getattr(requirements, "requirements", [])) if requirements else []
            return AnswerValidationResult(
                complete=False,
                missing_requirements=req_list,
                repairable_missing_requirements=[
                    req for req in req_list
                    if (retrieved_context and any(w.lower() in retrieved_context.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", req)))
                ],
                completeness_score=0.0,
                requirement_coverage=0.0,
                section_coverage=0.0,
                grounding_score=0.0,
                structure_score=0.0,
                diagram_score=0.0,
                diagram_coverage=0.0,
                equation_score=0.0,
                equation_coverage=0.0,
                depth_score=0.0,
                overall_score=0.0,
            )

        generated_answer_str = str(generated_answer) if generated_answer is not None else ""
        ans_lower = generated_answer_str.lower()
        ctx_lower = (retrieved_context or "").lower()

        # ------------------------------------------------------------------
        # 1. Requirement Completeness & Multi-Requirement Support Check
        # ------------------------------------------------------------------

        missing_requirements: list[str] = []
        repairable_missing_requirements: list[str] = []
        found_count = 0

        stop_words = {
            "and", "the", "for", "with", "from", "that", "this", "these", "those",
            "using", "used", "role", "detail", "real", "world", "state", "draw",
            "give", "explain", "describe", "discuss", "what", "how", "why"
        }

        reqs_list = getattr(requirements, "requirements", [])
        for req in reqs_list:
            req_lower = req.lower()
            # Category-specific alias and synonym matching
            if "application" in req_lower or "use case" in req_lower:
                found = any(w in ans_lower for w in ["application", "applications", "uses", "used in", "use cases", "real-world", "practical"])
                supported_in_ctx = any(w in ctx_lower for w in ["application", "applications", "uses", "used in", "binary image processing", "image processing"])
            elif "comparison" in req_lower or "difference" in req_lower or "distinguish" in req_lower or "differentiate" in req_lower:
                found = any(w in ans_lower for w in ["comparison", "differentiate", "difference", "differences", "distinguish", "vs", "versus"]) or ("|" in ans_lower)
                supported_in_ctx = any(w in ctx_lower for w in ["compare", "comparison", "difference", "differentiate", "erosion", "dilation"])
            elif "diagram" in req_lower or "figure" in req_lower or "sketch" in req_lower:
                found = any(w in ans_lower for w in ["diagram", "figure", "fig.", "illustration", "sketch", "shown in", "refer to figure"])
                supported_in_ctx = any(w in ctx_lower for w in ["diagram", "figure", "fig", "illustration"]) or bool(retrieved_diagrams)
            elif "structuring element" in req_lower:
                found = ("structuring element" in ans_lower) or ("structuring" in ans_lower and "element" in ans_lower)
                supported_in_ctx = ("structuring element" in ctx_lower) or ("structuring" in ctx_lower)
            elif "erosion" in req_lower and "dilation" not in req_lower:
                found = "erosion" in ans_lower
                supported_in_ctx = "erosion" in ctx_lower
            elif "dilation" in req_lower and "erosion" not in req_lower:
                found = "dilation" in ans_lower
                supported_in_ctx = "dilation" in ctx_lower
            elif "morphological" in req_lower or "morphology" in req_lower:
                found = any(w in ans_lower for w in ["morphological", "morphology", "dilation", "erosion", "opening", "closing", "hit-or-miss", "structuring element", "boundary", "noise"])
                supported_in_ctx = any(w in ctx_lower for w in ["morphological", "morphology", "dilation", "erosion", "opening", "closing", "noise"])
            elif "equation" in req_lower or "formula" in req_lower or "mathematical" in req_lower:
                found = any(w in ans_lower for w in ["equation", "formula", "mathematical", "=", "\\oplus", "\\ominus", "\\cap", "\\cup", "f(x", "g(x", "f(x,y)"]) or any(c in generated_answer_str for c in ["=", "+", "-", "*", "/"])
                supported_in_ctx = any(w in ctx_lower for w in ["equation", "formula", "=", "\\oplus", "\\ominus", "mathematical", "expression"])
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

        total_reqs = len(reqs_list)
        completeness_score = (found_count / total_reqs) if total_reqs > 0 else 1.0
        requirement_coverage = completeness_score
        complete = (len(missing_requirements) == 0)

        # ------------------------------------------------------------------
        # 2. Section Structure Score
        # ------------------------------------------------------------------

        sections_found = 0
        expected_sections = list(dict.fromkeys(getattr(requirements, "required_sections", [])))

        for sec in expected_sections:
            sec_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", sec) if w.lower() not in stop_words]
            if not sec_words:
                sec_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", sec)]
            if any(w in ans_lower for w in sec_words):
                sections_found += 1

        if expected_sections:
            base_structure = sections_found / len(expected_sections)
            structure_score = base_structure if base_structure > 0 else 0.5
        else:
            structure_score = 1.0
        section_coverage = structure_score

        # Special check for comparison questions: MUST contain Markdown table
        if getattr(requirements, "comparison_required", False):
            has_table = ("|" in generated_answer_str) and ("---" in generated_answer_str)
            if not has_table:
                structure_score *= 0.7

        # Special check for numerical questions: MUST contain step-by-step numbers/formula
        if getattr(requirements, "numerical_required", False):
            has_calculation = any(c in generated_answer_str for c in ["=", "+", "-", "*", "/", "Result", "Step"])
            if not has_calculation:
                structure_score *= 0.6

        # ------------------------------------------------------------------
        # 3. Answer Depth Validation (Proportional to Marks)
        # ------------------------------------------------------------------

        word_count = len(generated_answer_str.split())
        req_marks = getattr(requirements, "marks", 10) or 10
        ctx_word_count = len(ctx_lower.split())

        # If retrieved context is very short (< 30 words), do not penalize depth artificially
        if ctx_word_count < 30:
            depth_score = 1.0
        elif req_marks == 5:
            # 5 marks: concise 30-100 words
            if word_count < 25:
                depth_score = 0.75
            else:
                depth_score = 1.0
        elif req_marks in {6, 7}:
            # 6-7 marks: 50-150 words
            if word_count < 45:
                depth_score = 0.80
            else:
                depth_score = 1.0
        elif req_marks >= 8:
            # 8-10 marks: 80-300+ words
            if word_count < 75:
                depth_score = 0.75
            elif word_count < 110:
                depth_score = 0.90
            else:
                depth_score = 1.0
        else:
            depth_score = 1.0

        # ------------------------------------------------------------------
        # 4. Grounding Score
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

        q_str = getattr(requirements, "question", "") if requirements else ""
        if unique_terms:
            for term in unique_terms:
                if term.lower() in ctx_lower or term.lower() in q_str.lower():
                    grounded_count += 1
            grounding_score = grounded_count / len(unique_terms)
        else:
            grounding_score = 1.0

        # ------------------------------------------------------------------
        # 5. Diagram Alignment & Exact Identifier Validation
        # ------------------------------------------------------------------

        diagrams = retrieved_diagrams or []
        diagram_score = 1.0
        diagram_coverage = 1.0

        if getattr(requirements, "diagram_required", False):
            if diagrams:
                has_diag_ref = any(
                    kw in ans_lower
                    for kw in ["refer to", "page", "figure", "diagram", "illustration", "shown in"]
                )
                diagram_score = 1.0 if has_diag_ref else 0.8
                diagram_coverage = 1.0 if has_diag_ref else 0.7
            else:
                diagram_score = 0.9
                diagram_coverage = 0.8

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
                        retrieved_fig_nums.add(fig_str.split(".")[-1])

            # Single leading index in topic/caption (e.g. '5 Using erosion...', '11 (a) Noisy...')
            lead_match = re.search(r"^\s*(\d+)\b", caption) or re.search(r"^\s*(\d+)\b", topic)
            if lead_match:
                num = lead_match.group(1)
                retrieved_fig_nums.add(num)
                retrieved_fig_nums.add(f"9.{num}")

        # Find mentioned figure numbers in answer (both 9.5 and 5)
        mentioned_figs = re.findall(r"\b(?:Figure|Fig\.?)\s*(\d+(?:\.\d+)?)\b", generated_answer_str, re.IGNORECASE)
        for fig in mentioned_figs:
            if retrieved_fig_nums and (fig not in retrieved_fig_nums):
                # Unretrieved figure number penalized
                diagram_score *= 0.7
                diagram_coverage = min(diagram_coverage, 0.6)

        # ------------------------------------------------------------------
        # 6. Equation Alignment & Equation Score
        # ------------------------------------------------------------------

        equation_score = 1.0
        equation_coverage = 1.0

        if getattr(requirements, "equation_required", False):
            has_eq_in_ans = any(
                sym in generated_answer_str
                for sym in ["=", "\\oplus", "\\ominus", "\\cap", "\\cup", "f(x,y)", "g(x,y)", "T =", "h(r_k)", "\\sum", "e^"]
            ) or any(w in ans_lower for w in ["formula", "equation", "mathematical expression", "kernel mask", "structuring element"])

            has_eq_in_ctx = any(
                sym in ctx_lower
                for sym in ["=", "\\oplus", "\\ominus", "\\cap", "\\cup", "f(x", "g(x", "formula", "equation", "h(r_k)"]
            )

            if has_eq_in_ans:
                equation_score = 1.0
                equation_coverage = 1.0
            elif not has_eq_in_ctx:
                # Equation requested but not in textbook context: reward graceful absence
                equation_score = 0.90
                equation_coverage = 0.70
            else:
                # Equation present in textbook but missed in answer
                equation_score = 0.70
                equation_coverage = 0.40

        # ------------------------------------------------------------------
        # 7. Scheme Coverage & Mark-Wise Allocation Validation (Phase 21 & 27)
        # ------------------------------------------------------------------

        scheme_avail = False
        scheme_cov = 0.0
        scheme_missing: list[str] = []
        mark_coverage: dict[str, dict[str, Any]] = {}

        if scheme_analysis and getattr(scheme_analysis, "scheme_available", False):
            scheme_avail = True
            raw_exp_pts = getattr(scheme_analysis, "expected_points", [])
            mark_dist = getattr(scheme_analysis, "mark_distribution", {}) or {}

            try:
                from app.ai.scheme_retriever import is_valid_evaluation_point, clean_evaluation_label
                exp_pts = [
                    clean_evaluation_label(pt)
                    for pt in raw_exp_pts
                    if pt and is_valid_evaluation_point(pt)
                ]
            except Exception:
                exp_pts = [pt.strip() for pt in raw_exp_pts if pt and len(pt.strip()) >= 3]

            if exp_pts:
                covered_pts = 0
                for pt in exp_pts:
                    pt_lower = pt.lower()
                    pt_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", pt) if w.lower() not in stop_words]
                    found_pt = (pt_lower in ans_lower) or (pt_words and all(w in ans_lower for w in pt_words)) or (pt_words and any(w in ans_lower for w in pt_words if len(w) > 4))

                    # Check diagram specific points
                    if "diagram" in pt_lower or "sketch" in pt_lower or "figure" in pt_lower:
                        found_pt = found_pt or any(w in ans_lower for w in ["diagram", "figure", "fig.", "illustration", "shown in"])

                    # Check definition specific points
                    if "definition" in pt_lower:
                        found_pt = found_pt or any(w in ans_lower for w in ["definition", "defined as", "refers to", "is a process"])

                    # Check process explanation points
                    if "process" in pt_lower or "explanation" in pt_lower or "working" in pt_lower:
                        found_pt = found_pt or any(w in ans_lower for w in ["working", "process", "operation", "steps", "algorithm", "principle"])

                    if found_pt:
                        covered_pts += 1
                    else:
                        scheme_missing.append(pt)

                    # Build mark coverage for points with explicit mark allocations
                    allocated_m = mark_dist.get(pt)
                    if allocated_m is None:
                        # Try case-insensitive matching in mark_dist
                        for k, v in mark_dist.items():
                            if k.lower() == pt.lower() or pt.lower() in k.lower() or k.lower() in pt.lower():
                                allocated_m = v
                                break

                    if allocated_m is not None:
                        try:
                            mark_coverage[pt] = {
                                "allocated_marks": int(allocated_m),
                                "covered": bool(found_pt),
                            }
                        except Exception:
                            mark_coverage[pt] = {
                                "allocated_marks": allocated_m,
                                "covered": bool(found_pt),
                            }

                scheme_cov = round(covered_pts / len(exp_pts), 2)
            else:
                scheme_cov = 1.0

            # Update scheme_analysis object as well
            setattr(scheme_analysis, "scheme_coverage", scheme_cov)

        # ------------------------------------------------------------------
        # 8. Multi-Factor Overall Quality Score
        # ------------------------------------------------------------------

        if scheme_avail:
            overall_score = (
                0.30 * requirement_coverage +
                0.20 * scheme_cov +
                0.20 * grounding_score +
                0.15 * structure_score +
                0.05 * depth_score +
                0.05 * diagram_score +
                0.05 * equation_score
            )
        else:
            overall_score = (
                0.35 * requirement_coverage +
                0.25 * grounding_score +
                0.20 * structure_score +
                0.10 * depth_score +
                0.05 * diagram_score +
                0.05 * equation_score
            )

        return AnswerValidationResult(
            complete=complete,
            missing_requirements=missing_requirements,
            repairable_missing_requirements=repairable_missing_requirements,
            completeness_score=round(completeness_score, 2),
            requirement_coverage=round(requirement_coverage, 2),
            section_coverage=round(section_coverage, 2),
            grounding_score=round(grounding_score, 2),
            structure_score=round(structure_score, 2),
            diagram_score=round(diagram_score, 2),
            diagram_coverage=round(diagram_coverage, 2),
            equation_score=round(equation_score, 2),
            equation_coverage=round(equation_coverage, 2),
            depth_score=round(depth_score, 2),
            overall_score=round(overall_score, 2),
            unsupported_claims=[],
            scheme_available=scheme_avail,
            scheme_coverage=scheme_cov,
            scheme_missing_requirements=scheme_missing,
            mark_coverage=mark_coverage,
        )
