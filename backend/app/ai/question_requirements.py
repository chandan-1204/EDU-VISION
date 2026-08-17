"""
app/ai/question_requirements.py
--------------------------------

Phase 17 — Question Requirement Extraction Module.

Extracts explicit topic requirements, expected section structures, and flags
from user VTU exam questions using deterministic rule-based analysis.
No external LLM calls are used for requirement detection.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# Stopwords and generic verbs to filter out during topic extraction
# ---------------------------------------------------------------------------

GENERIC_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when", "at",
    "by", "for", "with", "about", "against", "between", "into", "through",
    "during", "before", "after", "above", "below", "to", "from", "up", "upon",
    "down", "in", "out", "on", "off", "over", "under", "again", "further",
    "then", "once", "here", "there", "where", "why", "how", "all", "any",
    "both", "each", "few", "more", "most", "other", "some", "such", "no",
    "nor", "not", "only", "own", "same", "so", "than", "too", "very", "can",
    "will", "just", "should", "now", "explain", "describe", "discuss", "what",
    "is", "are", "derive", "state", "draw", "suitable", "detail", "in", "role",
    "used", "using", "of", "the", "its", "their", "with", "diagram", "diagrams",
    "sketch", "sketches", "figure", "figures", "neat", "given", "calculate",
}


@dataclass
class QuestionRequirements:
    """
    Structured requirements extracted from a VTU question.
    """

    question: str
    marks: int = 10
    question_type: str = "explanation"
    requirements: list[str] = field(default_factory=list)
    required_sections: list[str] = field(default_factory=list)
    diagram_required: bool = False
    comparison_required: bool = False
    numerical_required: bool = False
    equation_required: bool = False


def extract_requirements(
    question: str,
    marks: int = 10,
    question_type: str | None = None,
) -> QuestionRequirements:
    """
    Extract explicit requirements and required sections from a VTU question.

    Args:
        question: VTU exam question text.
        marks: Marks level for the question (5, 6, 7, 8, 10).
        question_type: Optional pre-classified question type.

    Returns:
        QuestionRequirements instance.
    """

    q_lower = question.lower()

    # ------------------------------------------------------------------
    # 1. Flag detection
    # ------------------------------------------------------------------

    diagram_required = any(
        kw in q_lower
        for kw in [
            "diagram", "diagrams", "sketch", "sketches", "figure", "figures",
            "draw", "block diagram", "neat sketch", "illustration", "illustrate"
        ]
    )

    comparison_required = any(
        kw in q_lower
        for kw in [
            "differentiate", "compare", "distinguish", "difference", "versus", "vs"
        ]
    ) or (question_type == "comparison")

    numerical_required = any(
        kw in q_lower
        for kw in [
            "calculate", "compute", "solve", "find", "numerical", "pixel values",
            "given matrix", "kernel mask"
        ]
    ) or (question_type == "numerical")

    equation_required = any(
        kw in q_lower
        for kw in [
            "equation", "formula", "derive", "mathematical", "expression",
            "matrix", "kernel", "response function", "parametrization"
        ]
    )

    # ------------------------------------------------------------------
    # 2. Topic / Sub-requirement phrase extraction
    # ------------------------------------------------------------------

    requirements: list[str] = []

    # Split question into sentences or clauses
    clauses = re.split(r"[.?!;]\s*", question)
    for clause in clauses:
        clause_clean = clause.strip()
        if not clause_clean:
            continue

        # Extract technical terms and phrases
        # Check for specific known technical terms first
        known_patterns = [
            r"\b(morphological operations?)\b",
            r"\b(structuring elements?)\b",
            r"\b(binary image processing)\b",
            r"\b(erosion( and dilation)?)\b",
            r"\b(dilation( and erosion)?)\b",
            r"\b(opening and closing)\b",
            r"\b(hit[- ]or[- ]miss transform)\b",
            r"\b(canny edge detector|canny edge detection)\b",
            r"\b(sobel operator|prewitt operator|laplacian)\b",
            r"\b(non[- ]maximum suppression)\b",
            r"\b(hysteresis thresholding)\b",
            r"\b(otsu'?s thresholding)\b",
            r"\b(region growing|region splitting)\b",
            r"\b(hough transform)\b",
            r"\b(active contour models?|snakes)\b",
            r"\b(sift|surf|orb|harris corner)\b",
            r"\b(histogram of oriented gradients|hog)\b",
            r"\b(pinhole camera|perspective projection)\b",
            r"\b(sampling and quantization)\b",
            r"\b(spatial resolution|gray[- ]level resolution)\b",
            r"\b(histogram equalization)\b",
            r"\b(mean filter|median filter)\b",
            r"\b(pixel depth|rgb color (cube|model))\b",
            r"\b(boundary extraction|hole filling|connected components?)\b",
            r"\b(watershed segmentation)\b",
        ]

        for pat in known_patterns:
            matches = re.finditer(pat, clause_clean, re.IGNORECASE)
            for m in matches:
                term = m.group(0).strip().title()
                # Preserve uppercase acronyms
                for acronym in ["Rgb", "Sift", "Surf", "Hog", "Orb", "Fast", "Cnn", "Svm", "Ransac"]:
                    if acronym in term:
                        term = term.replace(acronym, acronym.upper())
                if term not in requirements:
                    requirements.append(term)

    # Fallback/supplementary extraction: extract uppercase/multi-word technical noun phrases
    phrase_matches = re.findall(r"\b[A-Z0-9]{2,}(?:\s+[A-Za-z0-9]+)*|\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b", question)
    for p in phrase_matches:
        p_clean = p.strip()
        if len(p_clean) >= 3 and p_clean.lower() not in GENERIC_STOPWORDS and p_clean not in requirements:
            requirements.append(p_clean)

    # If no requirements were extracted from patterns, fallback to words
    if not requirements:
        words = re.findall(r"\b[a-zA-Z]{3,}\b", question)
        filtered = [
            w.capitalize() for w in words
            if w.lower() not in GENERIC_STOPWORDS
        ]
        requirements = list(dict.fromkeys(filtered))[:5]

    # ------------------------------------------------------------------
    # 3. Expected Section Structure Mapping
    # ------------------------------------------------------------------

    # Default type if not supplied
    q_type = question_type or ("comparison" if comparison_required else "explanation")

    required_sections: list[str] = []

    if q_type == "definition":
        required_sections = ["Definition", "Explanation", "Key Points"]
        if marks >= 6:
            required_sections.append("Example / Application")

    elif q_type == "comparison":
        required_sections = ["Introduction", "Comparison Table", "Key Differences", "Conclusion"]

    elif q_type == "working_principle" or q_type == "process" or q_type == "algorithm":
        required_sections = ["Definition / Overview", "Working Principle", "Step-by-Step Algorithm"]
        if equation_required:
            required_sections.append("Mathematical Formula")
        if diagram_required:
            required_sections.append("Diagram Reference")
        required_sections.append("Applications")

    elif q_type == "architecture":
        required_sections = [
            "Definition / Overview", "System Architecture & Components",
            "Functional Working", "Applications", "Conclusion"
        ]
        if diagram_required:
            required_sections.insert(2, "Architecture Diagram Reference")

    elif q_type == "numerical":
        required_sections = ["Given Data", "Formula / Operator Mask", "Step-by-Step Calculation", "Final Result"]

    elif q_type == "advantages_disadvantages":
        required_sections = ["Introduction", "Advantages", "Disadvantages / Limitations", "Applications"]

    elif q_type == "applications":
        required_sections = ["Definition / Overview", "Key Applications", "Industry Use Cases", "Conclusion"]

    else:  # General explanation
        required_sections = ["Definition and Introduction", "Core Concepts & Working"]
        if equation_required:
            required_sections.append("Mathematical Formulation")
        if diagram_required:
            required_sections.append("Diagram / Figure Explanation")
        if marks >= 8:
            required_sections.append("Applications and Significance")
        if marks >= 10:
            required_sections.append("Conclusion")

    return QuestionRequirements(
        question=question,
        marks=marks,
        question_type=q_type,
        requirements=requirements,
        required_sections=required_sections,
        diagram_required=diagram_required,
        comparison_required=comparison_required,
        numerical_required=numerical_required,
        equation_required=equation_required,
    )
