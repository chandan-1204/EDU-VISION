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
class SubRequirement:
    """Represents a single extracted sub-requirement from a multi-requirement question."""
    name: str
    category: str  # definition, explanation, working, comparison, advantages_disadvantages, applications, architecture, numerical, equation, diagram, example
    keywords: list[str] = field(default_factory=list)


@dataclass
class QuestionRequirements:
    """
    Structured requirements extracted from a VTU question.
    """

    question: str
    marks: int = 10
    question_type: str = "explanation"
    dominant_type: str = "explanation"
    requirements: list[str] = field(default_factory=list)
    sub_requirements: list[SubRequirement] = field(default_factory=list)
    required_sections: list[str] = field(default_factory=list)
    ordered_sections: list[str] = field(default_factory=list)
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
    Extract explicit multi-requirements and ordered section structures from a VTU question.

    Args:
        question: VTU exam question text.
        marks: Marks level for the question (5, 6, 7, 8, 10).
        question_type: Optional pre-classified question type.

    Returns:
        QuestionRequirements instance.
    """

    q_lower = question.lower()

    # ------------------------------------------------------------------
    # 1. Requirement Flags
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

    applications_required = any(
        kw in q_lower
        for kw in ["application", "applications", "uses of", "used in", "use case", "use cases"]
    )

    advantages_required = any(
        kw in q_lower
        for kw in ["advantage", "advantages", "disadvantage", "disadvantages", "merits", "demerits", "pros", "cons"]
    )

    working_required = any(
        kw in q_lower
        for kw in ["working", "how does", "how do", "mechanism", "operation of", "process of", "step-by-step", "steps"]
    )

    # ------------------------------------------------------------------
    # 2. Topic & Sub-Requirement Phrase Extraction
    # ------------------------------------------------------------------

    requirements: list[str] = []
    sub_requirements: list[SubRequirement] = []

    # Known technical term patterns
    known_patterns = [
        (r"\b(morphological operations?)\b", "explanation"),
        (r"\b(structuring elements?)\b", "concept"),
        (r"\b(binary image processing)\b", "explanation"),
        (r"\b(erosion( and dilation)?)\b", "explanation"),
        (r"\b(dilation( and erosion)?)\b", "explanation"),
        (r"\b(opening and closing)\b", "explanation"),
        (r"\b(hit[- ]or[- ]miss transform)\b", "explanation"),
        (r"\b(canny edge detector|canny edge detection)\b", "explanation"),
        (r"\b(sobel operator|prewitt operator|laplacian)\b", "explanation"),
        (r"\b(non[- ]maximum suppression)\b", "process"),
        (r"\b(hysteresis thresholding)\b", "process"),
        (r"\b(otsu'?s thresholding)\b", "explanation"),
        (r"\b(region growing|region splitting)\b", "process"),
        (r"\b(hough transform)\b", "explanation"),
        (r"\b(active contour models?|snakes)\b", "explanation"),
        (r"\b(sift|surf|orb|harris corner)\b", "explanation"),
        (r"\b(histogram of oriented gradients|hog)\b", "explanation"),
        (r"\b(pinhole camera|perspective projection)\b", "explanation"),
        (r"\b(sampling and quantization)\b", "explanation"),
        (r"\b(spatial resolution|gray[- ]level resolution)\b", "explanation"),
        (r"\b(histogram equalization)\b", "process"),
        (r"\b(mean filter|median filter)\b", "explanation"),
        (r"\b(pixel depth|rgb color (cube|model))\b", "explanation"),
        (r"\b(boundary extraction|hole filling|connected components?)\b", "explanation"),
        (r"\b(watershed segmentation)\b", "explanation"),
    ]

    # Split question into clauses by punctuation or conjunction verbs
    clauses = re.split(r"[.?!;]|\band\s+(?:describe|explain|compare|differentiate|mention|discuss|draw|compute|solve|list)\b", question, flags=re.IGNORECASE)

    for clause in clauses:
        clause_clean = clause.strip()
        if not clause_clean:
            continue

        for pat, default_cat in known_patterns:
            matches = re.finditer(pat, clause_clean, re.IGNORECASE)
            for m in matches:
                term = m.group(0).strip().title()
                for acronym in ["Rgb", "Sift", "Surf", "Hog", "Orb", "Fast", "Cnn", "Svm", "Ransac"]:
                    if acronym in term:
                        term = term.replace(acronym, acronym.upper())
                if term not in requirements:
                    requirements.append(term)
                    # Classify sub-requirement
                    cat = default_cat
                    c_lower = clause_clean.lower()
                    if "compare" in c_lower or "differentiate" in c_lower or "distinguish" in c_lower:
                        cat = "comparison"
                    elif "working" in c_lower or "how" in c_lower or "process" in c_lower:
                        cat = "working"
                    elif "application" in c_lower or "uses" in c_lower:
                        cat = "applications"
                    elif "define" in c_lower or "what is" in c_lower:
                        cat = "definition"

                    sub_requirements.append(SubRequirement(
                        name=term,
                        category=cat,
                        keywords=[w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", term)]
                    ))

    # Fallback/supplementary noun phrase extraction
    phrase_matches = re.findall(r"\b[A-Z0-9]{2,}(?:\s+[A-Za-z0-9]+)*|\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b", question)
    for p in phrase_matches:
        p_clean = p.strip()
        if len(p_clean) >= 3 and p_clean.lower() not in GENERIC_STOPWORDS and p_clean not in requirements:
            requirements.append(p_clean)
            sub_requirements.append(SubRequirement(
                name=p_clean,
                category="explanation",
                keywords=[w.lower() for w in re.findall(r"\b[a-zA-Z]{3,}\b", p_clean)]
            ))

    # Additional action-based sub-requirements
    if comparison_required and not any(sr.name == "Comparison & Differences" for sr in sub_requirements):
        comp_name = "Comparison & Differences"
        if comp_name not in requirements:
            requirements.append(comp_name)
        sub_requirements.append(SubRequirement(name=comp_name, category="comparison", keywords=["comparison", "difference", "differentiate", "distinguish", "vs", "versus", "table"]))

    if applications_required and not any(sr.name == "Applications & Real-World Use Cases" for sr in sub_requirements):
        app_name = "Applications & Real-World Use Cases"
        if app_name not in requirements:
            requirements.append(app_name)
        sub_requirements.append(SubRequirement(name=app_name, category="applications", keywords=["application", "applications", "uses", "use", "case", "cases", "used"]))

    if diagram_required and not any(sr.category == "diagram" for sr in sub_requirements):
        diag_name = "Diagram Explanation"
        if diag_name not in requirements:
            requirements.append(diag_name)
        sub_requirements.append(SubRequirement(name=diag_name, category="diagram", keywords=["diagram", "figure", "sketch", "illustration"]))

    if not requirements:
        words = re.findall(r"\b[a-zA-Z]{3,}\b", question)
        filtered = [w.capitalize() for w in words if w.lower() not in GENERIC_STOPWORDS]
        requirements = list(dict.fromkeys(filtered))[:5]
        for f in requirements:
            sub_requirements.append(SubRequirement(name=f, category="explanation", keywords=[f.lower()]))

    # Determine dominant question type
    if comparison_required:
        dominant_type = "comparison"
    elif working_required:
        dominant_type = "working_principle"
    elif numerical_required:
        dominant_type = "numerical"
    elif "architecture" in q_lower or "block diagram" in q_lower:
        dominant_type = "architecture"
    elif "define" in q_lower or "what is" in q_lower:
        dominant_type = "definition"
    else:
        dominant_type = question_type or "explanation"

    # ------------------------------------------------------------------
    # 3. Requirement Dependency & Ordered Section Generation
    # ------------------------------------------------------------------

    ordered_sections: list[str] = []

    # Priority 1: Introduction / Definition
    ordered_sections.append("Definition & Introduction")

    # Priority 2: Core Concept / Structuring Element / Principle
    topic_reqs = [sr.name for sr in sub_requirements if sr.category in {"concept", "explanation", "definition"}]
    if topic_reqs:
        ordered_sections.append(f"Core Concepts ({', '.join(topic_reqs[:3])})")

    # Priority 3: Working Mechanism / Process
    if working_required or any(sr.category in {"working", "process"} for sr in sub_requirements):
        ordered_sections.append("Step-by-Step Working Mechanism")

    # Priority 4: Comparison Table & Differences
    if comparison_required:
        ordered_sections.append("Comparison Table & Distinguishing Features")

    # Priority 5: Mathematical Formulation / Equations
    if equation_required:
        ordered_sections.append("Mathematical Formulations & Equations")

    # Priority 6: Diagram Reference & Figure Explanation
    if diagram_required:
        ordered_sections.append("Textbook Diagram Reference & Figure Explanation")

    # Priority 7: Applications & Industry Use Cases
    if applications_required or marks >= 7:
        ordered_sections.append("Applications & Real-World Use Cases")

    # Priority 8: Advantages & Limitations
    if advantages_required:
        ordered_sections.append("Advantages & Limitations")

    # Priority 9: Conclusion
    if marks >= 8 or len(sub_requirements) >= 3:
        ordered_sections.append("Conclusion")

    # Keep required_sections backward compatible with Phase 17 section names
    required_sections = []
    if comparison_required:
        required_sections.append("Comparison Table")
    if diagram_required:
        required_sections.append("Diagram Explanation")
    if applications_required:
        required_sections.append("Applications")
    if advantages_required:
        required_sections.append("Advantages & Disadvantages")
    for sec in ordered_sections:
        if sec not in required_sections:
            required_sections.append(sec)

    return QuestionRequirements(
        question=question,
        marks=marks,
        question_type=question_type or dominant_type,
        dominant_type=dominant_type,
        requirements=requirements,
        sub_requirements=sub_requirements,
        required_sections=required_sections,
        ordered_sections=ordered_sections,
        diagram_required=diagram_required,
        comparison_required=comparison_required,
        numerical_required=numerical_required,
        equation_required=equation_required,
    )
