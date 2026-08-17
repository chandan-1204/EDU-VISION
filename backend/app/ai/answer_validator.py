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
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.ai.question_requirements import QuestionRequirements


@dataclass
class AnswerValidationResult:
    """
    Validation evaluation results for a generated VTU answer.
    """

    complete: bool
    missing_requirements: list[str] = field(default_factory=list)
    completeness_score: float = 1.0
    grounding_score: float = 1.0
    structure_score: float = 1.0
    diagram_score: float = 1.0
    overall_score: float = 1.0
    unsupported_claims: list[str] = field(default_factory=list)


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
                completeness_score=0.0,
                grounding_score=0.0,
                structure_score=0.0,
                diagram_score=0.0,
                overall_score=0.0,
            )

        ans_lower = generated_answer.lower()
        ctx_lower = (retrieved_context or "").lower()

        # ------------------------------------------------------------------
        # 1. Requirement Completeness Check
        # ------------------------------------------------------------------

        missing_requirements: list[str] = []
        found_count = 0

        for req in requirements.requirements:
            req_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", req)]
            if not req_words:
                continue

            # Check if main keywords of the requirement appear in the answer
            found = all(w in ans_lower for w in req_words)
            if not found:
                # Also check partial or phrase match
                found = (req.lower() in ans_lower) or any(w in ans_lower for w in req_words if len(w) > 4)

            if found:
                found_count += 1
            else:
                missing_requirements.append(req)

        total_reqs = len(requirements.requirements)
        completeness_score = (found_count / total_reqs) if total_reqs > 0 else 1.0
        complete = (len(missing_requirements) == 0)

        # ------------------------------------------------------------------
        # 2. Structure Score
        # ------------------------------------------------------------------

        sections_found = 0
        expected_sections = requirements.required_sections

        for sec in expected_sections:
            sec_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", sec)]
            if any(w in ans_lower for w in sec_words):
                sections_found += 1

        structure_score = (sections_found / len(expected_sections)) if expected_sections else 1.0

        # Special check for comparison questions: MUST contain Markdown table
        if requirements.comparison_required:
            has_table = ("|" in generated_answer) and ("---" in generated_answer)
            if not has_table:
                structure_score *= 0.5

        # Special check for numerical questions: MUST contain step-by-step numbers/formula
        if requirements.numerical_required:
            has_calculation = any(c in generated_answer for c in ["=", "+", "-", "*", "/", "Result"])
            if not has_calculation:
                structure_score *= 0.6

        # ------------------------------------------------------------------
        # 3. Grounding Score
        # ------------------------------------------------------------------

        # Check key technical terms in answer against context
        ans_terms = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", generated_answer)
        grounded_count = 0
        unique_terms = list(dict.fromkeys(ans_terms))

        if unique_terms:
            for term in unique_terms:
                if term.lower() in ctx_lower or term in requirements.question:
                    grounded_count += 1
            grounding_score = grounded_count / len(unique_terms)
        else:
            grounding_score = 1.0

        # ------------------------------------------------------------------
        # 4. Diagram Score
        # ------------------------------------------------------------------

        diagrams = retrieved_diagrams or []
        diagram_score = 1.0

        if requirements.diagram_required:
            if diagrams:
                # Check if diagrams are referenced in the answer
                has_diag_ref = any(
                    kw in ans_lower
                    for kw in ["refer to", "page", "figure", "diagram", "illustration", "shown in"]
                )
                diagram_score = 1.0 if has_diag_ref else 0.7
            else:
                # Diagram required but no diagram found in study material
                diagram_score = 0.8  # Not penalized heavily if textbook has no diagram

        # Check for unretrieved figure hallucination
        retrieved_fig_nums = set()
        for d in diagrams:
            cap = d.get("caption", "") or ""
            m = re.search(r"figure\s*(\d+(?:\.\d+)?)", cap, re.IGNORECASE)
            if m:
                retrieved_fig_nums.add(m.group(1))

        # Find mentioned figure numbers in answer
        mentioned_figs = re.findall(r"figure\s*(\d+(?:\.\d+)?)", generated_answer, re.IGNORECASE)
        for fig in mentioned_figs:
            if retrieved_fig_nums and fig not in retrieved_fig_nums:
                diagram_score *= 0.5  # Penalize unretrieved figure references

        # ------------------------------------------------------------------
        # 5. Overall Score Calculation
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
            completeness_score=round(completeness_score, 2),
            grounding_score=round(grounding_score, 2),
            structure_score=round(structure_score, 2),
            diagram_score=round(diagram_score, 2),
            overall_score=round(overall_score, 2),
            unsupported_claims=[],
        )
