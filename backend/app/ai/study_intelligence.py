"""
app/ai/study_intelligence.py
----------------------------

Phase 19 — Student Study Intelligence Module.
Phase 20 — Extended with Previous VTU Question Paper Intelligence fields.

Provides deterministic, context-grounded exam study intelligence after answer generation.

Functions:
    generate_study_intelligence(): Core entry point to build grounded study intelligence dictionary.
"""

import re
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Master catalog of VTU Computer Vision technical topics across Modules 1-5
KNOWN_VTU_TOPICS = [
    # Module 1
    "Pinhole Camera", "Perspective Projection", "Spatial Resolution", "Gray-Level Resolution",
    "Sampling and Quantization", "Pixel Depth", "RGB Color Model", "Image Interpolation",
    # Module 2
    "Histogram Equalization", "Spatial Filtering", "Mean Filter", "Median Filter",
    "Gaussian Filter", "Sobel Operator", "Prewitt Operator", "Laplacian Operator",
    "Unsharp Masking", "High-Boost Filtering",
    # Module 3
    "Canny Edge Detector", "Otsu Thresholding", "Non-Maximum Suppression",
    "Hysteresis Thresholding", "Active Contour Models", "Watershed Segmentation",
    "Region Growing", "Region Splitting", "Hough Transform",
    # Module 4
    "SIFT Feature Detector", "SURF", "ORB", "Harris Corner Detector",
    "Histogram of Oriented Gradients", "Boundary Descriptors", "Fourier Descriptors",
    # Module 5
    "Erosion", "Dilation", "Structuring Element", "Opening", "Closing",
    "Hole Filling", "Boundary Extraction", "Connected Components",
    "Hit-or-Miss Transform", "Convex Hull", "Skeletonization", "Thinning", "Thickening",
    "Morphological Operations", "Binary Image Processing", "Grayscale Morphology"
]


def generate_study_intelligence(
    question: str,
    question_type: str,
    marks: int,
    module: Optional[str] = None,
    topic: Optional[str] = None,
    retrieved_context: str = "",
    important_keywords: Optional[List[str]] = None,
    requirement_coverage: float = 1.0,
    requirements: Optional[Any] = None,
    validation: Optional[Any] = None,
    generated_answer: str = "",
    previous_question_analysis: Optional[Any] = None,
    scheme_analysis: Optional[Any] = None,
    exam_prediction: Optional[Any] = None,
    study_plan: Optional[Any] = None,
    duration_days: Optional[int] = None,
    weak_topics: Optional[List[str]] = None,
    target_marks: Optional[int] = None,
    exam_readiness: Optional[Any] = None,
    performance_summary: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Generate deterministic, textbook-grounded study intelligence metadata.

    Args:
        question: Original student question.
        question_type: Classified question type (definition, explanation, comparison, working_principle, etc.).
        marks: Requested marks level (5, 6, 7, 8, 10).
        module: VTU Module string (e.g. "Module 5").
        topic: Primary question topic.
        retrieved_context: Authorized retrieved textbook context text.
        important_keywords: List of grounded technical keywords.
        requirement_coverage: Completeness score (0.0 to 1.0).
        requirements: Optional QuestionRequirements object.
        validation: Optional AnswerValidationResult object.
        generated_answer: Final generated answer text.
        previous_question_analysis: Optional PreviousQuestionAnalysis from Phase 20 retriever.
        scheme_analysis: Optional SchemeAnalysis from Phase 21 retriever.
        exam_readiness: Optional ExamReadinessResult from Phase 26 engine.

    Returns:
        Dict matching Phase 19+20+21+22+23+26 study intelligence schema.
    """
    ctx_lower = (retrieved_context or "").lower()
    ans_lower = (generated_answer or "").lower()
    q_lower = (question or "").lower()

    # Empty context fallback
    if not ctx_lower.strip():
        logger.info("StudyIntelligence: Empty retrieved context. Returning safe fallback.")
        fallback = {
            "covered_topics": [],
            "related_topics": [],
            "revision_topics": [],
            "recommended_questions": [],
            "exam_focus": _build_exam_focus(marks, question_type),
            "difficulty": _determine_difficulty(question, question_type, marks, requirements),
            "recommended_mark_level": _recommend_mark_level(question, question_type, marks, requirements),
            "requirement_coverage": round(requirement_coverage, 2),
            "missing_requirements": getattr(validation, "missing_requirements", []) if validation else [],
            "quality_score": getattr(validation, "overall_score", 0.0) if validation else 0.0,
        }
        fallback.update(_build_previous_question_fields(previous_question_analysis))
        fallback.update(_build_scheme_fields(scheme_analysis))
        fallback.update(_build_exam_readiness_fields(exam_readiness, performance_summary, previous_question_analysis, scheme_analysis, exam_prediction))
        return fallback

    # 1. Extract Covered Topics (must be present in answer or requirements and grounded in context)
    covered_topics: List[str] = []
    
    # Add from requirements sub_requirements
    if requirements and hasattr(requirements, "sub_requirements"):
        for sr in requirements.sub_requirements:
            sr_name = sr.name
            if sr_name not in covered_topics and any(w.lower() in ctx_lower for w in sr.keywords if len(w) > 2):
                covered_topics.append(sr_name)

    # Add from important keywords
    if important_keywords:
        for kw in important_keywords:
            if kw not in covered_topics and (kw.lower() in ctx_lower or kw.lower() in ans_lower):
                if len(kw) > 3 and kw.lower() not in {"image", "processing", "system", "method", "operation"}:
                    covered_topics.append(kw)

    # Add from known topics matched in answer and context
    for t_known in KNOWN_VTU_TOPICS:
        if t_known.lower() in ctx_lower and (t_known.lower() in ans_lower or t_known.lower() in q_lower):
            if t_known not in covered_topics:
                covered_topics.append(t_known)

    covered_topics = list(dict.fromkeys(covered_topics))[:6]
    if not covered_topics and topic and topic.lower() in ctx_lower:
        covered_topics = [topic.title()]

    # 2. Extract Related Topics (present in retrieved context but NOT in covered_topics)
    covered_set = {t.lower() for t in covered_topics}
    related_topics: List[str] = []

    for t_known in KNOWN_VTU_TOPICS:
        if t_known.lower() in ctx_lower and t_known.lower() not in covered_set:
            related_topics.append(t_known)
            if len(related_topics) >= 5:
                break

    # 3. Extract Revision Topics (missing requirements or key concepts needing review, strictly grounded)
    revision_topics: List[str] = []

    if validation and getattr(validation, "missing_requirements", None):
        for mr in validation.missing_requirements:
            if mr not in revision_topics and any(w.lower() in ctx_lower for w in mr.split() if len(w) > 3):
                revision_topics.append(mr)

    # Add key covered topics for reinforcement (already grounded in context)
    for ct in covered_topics:
        if ct not in revision_topics and len(revision_topics) < 4:
            revision_topics.append(ct)

    revision_topics = list(dict.fromkeys(revision_topics))[:4]

    # 4. Generate Grounded Recommended Questions
    recommended_questions: List[str] = []
    
    # Grounded question candidate generation based strictly on context matches
    candidates = [
        ("opening", "closing", "Explain morphological opening and closing with suitable diagrams."),
        ("erosion", "dilation", "Differentiate between erosion and dilation in binary image processing."),
        ("hole filling", None, "Explain hole filling using morphological operations."),
        ("boundary extraction", None, "Describe boundary extraction using morphological erosion."),
        ("structuring element", None, "Explain the role of the structuring element in morphological operations."),
        ("canny", "sobel", "Compare Canny edge detector with Sobel operator."),
        ("otsu", None, "Explain the working of Otsu thresholding method."),
        ("active contour", "snakes", "Explain the concept of active contour models (snakes)."),
        ("hough transform", None, "Explain line detection using Hough transform."),
        ("spatial resolution", "gray-level", "Differentiate between spatial resolution and gray-level resolution."),
        ("histogram equalization", None, "Explain the process of histogram equalization with an example."),
    ]

    for kw1, kw2, q_template in candidates:
        kw1_present = kw1 in ctx_lower
        kw2_present = (kw2 is None) or (kw2 in ctx_lower)
        if kw1_present and kw2_present:
            if q_template not in recommended_questions:
                recommended_questions.append(q_template)
                if len(recommended_questions) >= 3:
                    break

    # Dynamic fallback template ONLY for topics present in context
    if len(recommended_questions) < 3 and covered_topics:
        for top_topic in covered_topics:
            if top_topic.lower() in ctx_lower:
                f_q = f"Explain the key principles of {top_topic} with relevant examples."
                if f_q not in recommended_questions:
                    recommended_questions.append(f_q)
                    if len(recommended_questions) >= 3:
                        break

    # 5. Exam Focus Points
    exam_focus = _build_exam_focus(marks, question_type)

    # 6. Difficulty Determination
    difficulty = _determine_difficulty(question, question_type, marks, requirements)

    # 7. Recommended Mark Level (MUST be <= requested marks)
    rec_mark_level = _recommend_mark_level(question, question_type, marks, requirements)

    missing_reqs = getattr(validation, "missing_requirements", []) if validation else []
    quality_score = getattr(validation, "overall_score", 1.0) if validation else 1.0

    answer_quality_dict = (
        validation.to_quality_dict()
        if validation and hasattr(validation, "to_quality_dict")
        else {
            "overall_score": quality_score,
            "requirement_coverage": round(requirement_coverage, 2),
            "scheme_coverage": round(getattr(validation, "scheme_coverage", 0.0) if validation else 0.0, 2),
            "grounding_score": round(getattr(validation, "grounding_score", 1.0) if validation else 1.0, 2),
            "structure_score": round(getattr(validation, "structure_score", 1.0) if validation else 1.0, 2),
            "diagram_score": round(getattr(validation, "diagram_score", 1.0) if validation else 1.0, 2),
            "equation_score": round(getattr(validation, "equation_score", 1.0) if validation else 1.0, 2),
            "depth_score": round(getattr(validation, "depth_score", 1.0) if validation else 1.0, 2),
            "mark_coverage": getattr(validation, "mark_coverage", {}) if validation else {},
        }
    )

    result = {
        "covered_topics": covered_topics,
        "related_topics": related_topics,
        "revision_topics": revision_topics,
        "recommended_questions": recommended_questions,
        "exam_focus": exam_focus,
        "difficulty": difficulty,
        "recommended_mark_level": rec_mark_level,
        "requirement_coverage": round(requirement_coverage, 2),
        "missing_requirements": missing_reqs,
        "quality_score": quality_score,
        "answer_quality": answer_quality_dict,
    }
    # Phase 20: merge previous question paper intelligence fields
    result.update(_build_previous_question_fields(previous_question_analysis))
    # Phase 21: merge scheme of evaluation intelligence fields
    result.update(_build_scheme_fields(scheme_analysis))
    # Phase 22: merge exam prediction & priority intelligence fields
    result.update(
        _build_exam_prediction_fields(
            question=question,
            topic=topic,
            module=module,
            marks=marks,
            question_type=question_type,
            retrieved_context=retrieved_context,
            previous_question_analysis=previous_question_analysis,
            scheme_analysis=scheme_analysis,
            exam_prediction=exam_prediction,
            covered_topics=covered_topics,
        )
    )
    # Phase 23: merge personalized study planner fields
    result.update(
        _build_study_plan_fields(
            question=question,
            module=module,
            marks=marks,
            question_type=question_type,
            retrieved_context=retrieved_context,
            previous_question_analysis=previous_question_analysis,
            scheme_analysis=scheme_analysis,
            exam_prediction=exam_prediction,
            study_plan=study_plan,
            duration_days=duration_days,
            weak_topics=weak_topics,
            target_marks=target_marks,
            covered_topics=covered_topics,
            revision_topics=revision_topics,
            priority_topics=result.get("priority_topics", []),
            high_priority_questions=result.get("high_priority_questions", []),
            requirements=requirements,
        )
    )
    # Phase 26: merge exam readiness intelligence fields
    result.update(
        _build_exam_readiness_fields(
            exam_readiness=exam_readiness,
            performance_summary=performance_summary,
            previous_question_analysis=previous_question_analysis,
            scheme_analysis=scheme_analysis,
            exam_prediction=exam_prediction,
        )
    )
    return result


def _safe_dict_extract(obj: Any) -> Optional[Dict[str, Any]]:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj
    # If to_dict exists and is a genuine method
    if hasattr(obj, "to_dict") and callable(getattr(obj, "to_dict")) and not str(type(obj)).endswith("MagicMock'>"):
        try:
            res = obj.to_dict()
            if isinstance(res, dict):
                return res
        except Exception:
            pass
    # Extract attributes safely without triggering MagicMock auto-creation
    extracted = {}
    for attr in [
        "question_count", "total_questions_analyzed", "repeated_questions",
        "similar_questions", "similar_previous_questions", "scheme_available",
        "scheme_coverage", "expected_points", "mark_distribution", "ranked_questions",
        "priority_score", "priority_class", "is_scheme_document", "scheme_chunks",
    ]:
        if hasattr(obj, attr):
            v = getattr(obj, attr)
            if not str(type(v)).endswith("MagicMock'>"):
                extracted[attr] = v
    return extracted if extracted else None


def _build_exam_readiness_fields(
    exam_readiness: Optional[Any] = None,
    performance_summary: Optional[Any] = None,
    previous_question_analysis: Optional[Any] = None,
    scheme_analysis: Optional[Any] = None,
    exam_prediction: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Build Phase 26 VTU Exam Readiness Intelligence fields.

    Returns:
        Dict with exam_readiness dictionary.
    """
    if exam_readiness is not None:
        if isinstance(exam_readiness, dict):
            return {"exam_readiness": exam_readiness}
        elif hasattr(exam_readiness, "to_dict"):
            return {"exam_readiness": exam_readiness.to_dict()}

    from app.ai.exam_readiness import ExamReadinessEngine
    engine = ExamReadinessEngine()
    res = engine.calculate_readiness(
        performance_summary=performance_summary if isinstance(performance_summary, dict) else _safe_dict_extract(performance_summary),
        previous_analysis=_safe_dict_extract(previous_question_analysis),
        scheme_analysis=_safe_dict_extract(scheme_analysis),
        exam_prediction=_safe_dict_extract(exam_prediction),
    )
    return {"exam_readiness": res}


def _build_scheme_fields(scheme_analysis: Optional[Any]) -> Dict[str, Any]:
    """
    Build Phase 21 Scheme of Evaluation Intelligence fields.

    If no scheme analysis is available or scheme_available is False, returns safe empty defaults.
    Rejects malformed OCR garbage points and only includes clean, grounded points.

    Returns:
        Dict with scheme_available, scheme_coverage, scheme_expected_points, scheme_mark_distribution.
    """
    if scheme_analysis is None or not getattr(scheme_analysis, "scheme_available", False):
        return {
            "scheme_available": False,
            "scheme_coverage": 0.0,
            "scheme_expected_points": [],
            "scheme_mark_distribution": {},
        }

    raw_points = getattr(scheme_analysis, "expected_points", [])
    raw_dist = getattr(scheme_analysis, "mark_distribution", {})

    try:
        from app.ai.scheme_retriever import is_valid_evaluation_point, clean_evaluation_label
        valid_points = [
            clean_evaluation_label(pt)
            for pt in raw_points
            if pt and is_valid_evaluation_point(clean_evaluation_label(pt))
        ]
        valid_dist = {
            clean_evaluation_label(k): v
            for k, v in raw_dist.items()
            if k and is_valid_evaluation_point(clean_evaluation_label(k))
        }
    except Exception:
        valid_points = [pt for pt in raw_points if pt and len(pt.strip()) >= 3]
        valid_dist = raw_dist

    scheme_available = bool(valid_points or valid_dist)

    return {
        "scheme_available": scheme_available,
        "scheme_coverage": getattr(scheme_analysis, "scheme_coverage", 0.0),
        "scheme_expected_points": valid_points,
        "scheme_mark_distribution": valid_dist,
    }


def _build_exam_focus(marks: int, question_type: str) -> List[str]:
    """Build concise exam focus guidelines based on marks level and question type."""
    focus = []

    if marks <= 5:
        focus.append("Focus on precise definition and core mathematical/logical principle.")
        focus.append("Provide 3–4 concise bullet points highlighting key effects.")
        if question_type in {"definition", "explanation"}:
            focus.append("State primary input/output parameters clearly.")
    elif marks in {6, 7}:
        focus.append("Include clear definition, core principle, and step-by-step working.")
        focus.append("Highlight role of key parameters (e.g. structuring element/filter kernel).")
        if question_type == "comparison":
            focus.append("Include a Markdown comparison table with at least 4 criteria.")
        else:
            focus.append("Mention real-world applications in binary/grayscale image processing.")
    else:  # 8, 10 marks
        focus.append("Provide comprehensive coverage starting with definitions and mathematical equations.")
        focus.append("Explain step-by-step working mechanism in detail with clear sub-headings.")
        focus.append("Reference retrieved textbook diagrams accurately preserving figure numbers.")
        if question_type == "comparison":
            focus.append("Include a structured Markdown table comparing key distinguishing features.")
        focus.append("Detail practical applications and industry use cases.")

    return focus[:5]


def _determine_difficulty(
    question: str,
    question_type: str,
    marks: int,
    requirements: Optional[Any] = None,
) -> str:
    """Deterministically classify question difficulty into easy, medium, or hard."""
    sub_count = len(getattr(requirements, "sub_requirements", [])) if requirements else 1
    
    if question_type in {"comparison", "numerical", "architecture"} or sub_count >= 4 or marks == 10:
        return "hard"
    elif question_type == "definition" and sub_count <= 2 and marks <= 5:
        return "easy"
    else:
        return "medium"


def _recommend_mark_level(
    question: str,
    question_type: str,
    marks: int,
    requirements: Optional[Any] = None,
) -> int:
    """
    Recommend an optimal mark level weight based on question complexity.
    MUST NEVER exceed requested marks (recommended_mark_level <= marks).
    Prefers requested marks unless there is a strong deterministic reason to recommend lower.
    """
    if marks is None or marks <= 0:
        return 5

    sub_count = len(getattr(requirements, "sub_requirements", [])) if requirements else 1

    # Strong deterministic lower recommendations:
    # A. Simple definition asked for 8-10 marks -> recommend 5
    if question_type == "definition" and sub_count <= 2 and marks > 5:
        rec = 5
    # B. Single concept explanation without diagram asked for 10 marks -> recommend 7
    elif sub_count == 1 and "diagram" not in question.lower() and marks == 10:
        rec = 7
    else:
        rec = marks

    return min(rec, marks)


# ---------------------------------------------------------------------------
# Phase 20 — Previous Question Paper intelligence field builder
# ---------------------------------------------------------------------------

def _build_previous_question_fields(previous_question_analysis: Optional[Any]) -> Dict[str, Any]:
    """
    Build the Phase 20 previous question paper intelligence fields.

    If no analysis is available, returns safe empty defaults.
    All values are strictly derived from the analysis object — never fabricated.

    Args:
        previous_question_analysis: PreviousQuestionAnalysis object or None.

    Returns:
        Dict with previous_* keys.
    """
    if previous_question_analysis is None:
        return {
            "previous_question_count": 0,
            "similar_previous_questions": [],
            "frequently_asked_topics": [],
            "frequently_asked_marks": [],
            "previous_exam_years": [],
        }

    return {
        "previous_question_count": getattr(previous_question_analysis, "question_count", 0),
        "similar_previous_questions": getattr(previous_question_analysis, "similar_questions", []),
        "frequently_asked_topics": getattr(previous_question_analysis, "frequently_asked_topics", []),
        "frequently_asked_marks": getattr(previous_question_analysis, "frequently_asked_marks", []),
        "previous_exam_years": getattr(previous_question_analysis, "exam_years", []),
    }


# ---------------------------------------------------------------------------
# Phase 22 — VTU Exam Prediction & Question Priority intelligence field builder
# ---------------------------------------------------------------------------

def _build_exam_prediction_fields(
    question: str,
    topic: Optional[str],
    module: Optional[str],
    marks: int,
    question_type: str,
    retrieved_context: str,
    previous_question_analysis: Optional[Any],
    scheme_analysis: Optional[Any],
    exam_prediction: Optional[Any],
    covered_topics: List[str],
) -> Dict[str, Any]:
    """
    Build Phase 22 VTU Exam Prediction & Question Priority intelligence fields.

    Uses ExamPredictionEngine if exam_prediction is not provided directly.
    """
    from app.ai.exam_predictor import ExamPredictionEngine, ExamPrediction

    engine = ExamPredictionEngine()

    if exam_prediction is None:
        prediction = engine.predict(
            question=question,
            topic=topic or (covered_topics[0] if covered_topics else ""),
            module=module,
            marks=marks,
            question_type=question_type,
            previous_analysis=previous_question_analysis,
            scheme_analysis=scheme_analysis,
            retrieved_context=retrieved_context,
        )
    elif isinstance(exam_prediction, ExamPrediction):
        prediction = exam_prediction
    elif isinstance(exam_prediction, dict):
        prediction = ExamPrediction(
            priority=exam_prediction.get("priority", "Low"),
            priority_score=exam_prediction.get("priority_score", 0.0),
            confidence=exam_prediction.get("confidence", 0.0),
            evidence=exam_prediction.get("evidence", {}),
            reasons=exam_prediction.get("reasons", []),
            recommended_marks=exam_prediction.get("recommended_marks", marks),
        )
    else:
        prediction = ExamPrediction(
            priority="Low",
            priority_score=0.0,
            confidence=0.0,
            evidence={"previous_question_frequency": 0, "scheme_available": False},
            reasons=["No previous question paper evidence is available."],
            recommended_marks=marks,
        )

    topic_ranking = engine.rank_module_topics(
        module=module or "Module 5",
        retrieved_topics=covered_topics,
        previous_analysis=previous_question_analysis,
        scheme_analysis=scheme_analysis,
    )

    prep_order = engine.build_preparation_order(
        question=question,
        topic=topic or (covered_topics[0] if covered_topics else "Primary Exam Topic"),
        prediction=prediction,
        scheme_analysis=scheme_analysis,
    )

    high_p_questions = [
        {
            "rank": 1,
            "question": question,
            "priority": prediction.priority,
            "score": round(prediction.priority_score, 2),
            "recommended_marks": prediction.recommended_marks or min(marks, 10),
        }
    ]

    return {
        "exam_prediction": prediction.to_dict(),
        "priority_topics": topic_ranking.get("high_priority_topics", []),
        "high_priority_questions": high_p_questions,
        "recommended_preparation_order": prep_order,
    }


# ---------------------------------------------------------------------------
# Phase 23 — VTU Personalized Study Planner intelligence field builder
# ---------------------------------------------------------------------------

def _build_study_plan_fields(
    question: str,
    module: Optional[str],
    marks: int,
    question_type: str,
    retrieved_context: str,
    previous_question_analysis: Optional[Any],
    scheme_analysis: Optional[Any],
    exam_prediction: Optional[Any],
    study_plan: Optional[Any],
    duration_days: Optional[int],
    weak_topics: Optional[List[str]],
    target_marks: Optional[int],
    covered_topics: List[str],
    revision_topics: List[str],
    priority_topics: List[str],
    high_priority_questions: List[Dict[str, Any]],
    requirements: Optional[Any],
) -> Dict[str, Any]:
    """
    Build Phase 23 VTU Personalized Study Planner intelligence fields.
    """
    from app.ai.study_planner import StudyPlanner

    if study_plan is not None and isinstance(study_plan, dict):
        return {"study_plan": study_plan}

    planner = StudyPlanner()
    sp_dict = planner.generate_study_plan(
        duration_days=duration_days,
        question=question,
        module=module,
        marks=marks,
        question_type=question_type,
        weak_topics=weak_topics,
        target_marks=target_marks,
        covered_topics=covered_topics,
        revision_topics=revision_topics,
        priority_topics=priority_topics,
        high_priority_questions=high_priority_questions,
        exam_prediction=exam_prediction,
        previous_question_analysis=previous_question_analysis,
        scheme_analysis=scheme_analysis,
        requirements=requirements,
        retrieved_context=retrieved_context,
    )

    return {"study_plan": sp_dict}



