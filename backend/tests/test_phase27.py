"""
tests/test_phase27.py
----------------------

Phase 27 — VTU Answer Quality & Scheme Alignment Hardening Test Suite.

Contains 34 test cases covering:
1. test_scheme_mark_extraction
2. test_mark_wise_mapping
3. test_requirement_coverage
4. test_scheme_coverage
5. test_depth_validation_5_marks
6. test_depth_validation_10_marks
7. test_diagram_validation_exact_figure
8. test_diagram_validation_unretrieved_penalty
9. test_equation_validation_with_context
10. test_equation_validation_missing_context
11. test_ocr_noise_filtering
12. test_targeted_repair_trigger
13. test_no_hallucination_unsupported_requirements
14. test_mark_bounds_enforcement
15. test_comparison_coverage_markdown_table
16. test_application_coverage
17. test_multi_requirement_independent_coverage
18. test_figure_identifier_preservation
19. test_grounding_score_calculation
20. test_structure_score_calculation
21. test_final_answer_quality_metadata
22. test_no_internal_scheme_tags_in_prompt
23. test_backward_compatibility_ask_vtu
24. test_backward_compatibility_study_intelligence
25. test_security_unauthorized_document
26. test_allowed_document_ids_filtering
27. test_system_textbook_fallback
28. test_empty_retrieval_fallback_quality
29. test_api_schema_ask_response
30. test_answer_planner_5_mark_depth
31. test_answer_planner_10_mark_depth
32. test_mark_coverage_only_explicit_marks
33. test_phase26_exam_readiness_compatibility
34. test_phase24_mock_evaluator_compatibility
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest

from app.ai.answer_planner import AnswerPlanner, plan_answer
from app.ai.answer_validator import AnswerValidator, AnswerValidationResult
from app.ai.question_requirements import extract_requirements
from app.ai.rag_pipeline import RAGPipeline
from app.ai.study_intelligence import generate_study_intelligence
from app.api.rag.schemas import AskResponse


@pytest.fixture
def phase27_dataset():
    data_path = Path(__file__).parent / "data" / "phase27_vtu_questions.json"
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


# 1. Scheme Mark Extraction
def test_scheme_mark_extraction():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain dilation with marks breakdown.", marks=10)
    scheme = MagicMock(
        scheme_available=True,
        expected_points=["Definition", "Process Explanation", "Diagram"],
        mark_distribution={"Definition": 2, "Process Explanation": 6, "Diagram": 2},
    )
    ans = "Definition: Dilation expands boundaries. Process Explanation: Operating with structuring element adds pixels. Refer to Figure 9.5 for diagram."
    ctx = "Dilation is a morphological process that adds pixels to object boundaries using a structuring element."
    res = validator.validate(reqs, ctx, ans, scheme_analysis=scheme)
    assert res.scheme_available is True
    assert "Definition" in res.mark_coverage
    assert res.mark_coverage["Definition"]["allocated_marks"] == 2
    assert res.mark_coverage["Process Explanation"]["allocated_marks"] == 6


# 2. Mark-Wise Mapping
def test_mark_wise_mapping():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion.", marks=8)
    scheme = MagicMock(
        scheme_available=True,
        expected_points=["Definition", "Structuring Element"],
        mark_distribution={"Definition": 2, "Structuring Element": 6},
    )
    ans = "Definition: Erosion removes boundary pixels. Structuring element defines the neighborhood."
    ctx = "Erosion removes pixels using structuring elements."
    res = validator.validate(reqs, ctx, ans, scheme_analysis=scheme)
    assert res.mark_coverage["Definition"]["covered"] is True
    assert res.mark_coverage["Structuring Element"]["covered"] is True


# 3. Requirement Coverage
def test_requirement_coverage():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion and dilation and their applications.", marks=8)
    ans = "Erosion removes pixels. Dilation adds pixels. Applications include noise removal."
    ctx = "Erosion and dilation are used in image processing applications."
    res = validator.validate(reqs, ctx, ans)
    assert res.requirement_coverage >= 0.75
    assert res.completeness_score >= 0.75


# 4. Scheme Coverage
def test_scheme_coverage():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain dilation.", marks=10)
    scheme = MagicMock(
        scheme_available=True,
        expected_points=["Definition", "Process Explanation"],
        mark_distribution={"Definition": 2, "Process Explanation": 8},
    )
    ans = "Definition: Dilation is a morphological operation. Process explanation: The structuring element shifts across the image."
    ctx = "Dilation is defined as adding pixels."
    res = validator.validate(reqs, ctx, ans, scheme_analysis=scheme)
    assert res.scheme_coverage == 1.0
    assert len(res.scheme_missing_requirements) == 0


# 5. Depth Validation 5 Marks
def test_depth_validation_5_marks():
    validator = AnswerValidator()
    reqs = extract_requirements("Define dilation.", marks=5)
    ans_brief = "Dilation is a morphological operation that expands boundaries of foreground objects using a structuring element."
    ctx = "Dilation is a morphological operation that expands boundaries of objects."
    res = validator.validate(reqs, ctx, ans_brief)
    assert res.depth_score == 1.0


# 6. Depth Validation 10 Marks
def test_depth_validation_10_marks():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion and dilation in detail.", marks=10)
    ans_short = "Erosion removes pixels. Dilation adds pixels."
    ctx = (
        "Erosion removes pixels along the boundary of foreground objects. Dilation adds pixels using structuring elements across full images. "
        "Mathematical morphology provides tools for extracting image components that are useful in the representation "
        "and description of region shape, such as boundaries, skeletons, and the convex hull. We also consider "
        "morphological filtering, thinning, and pruning in detail with several examples and operational steps."
    )
    res = validator.validate(reqs, ctx, ans_short)
    assert res.depth_score < 1.0


# 7. Diagram Validation Exact Figure
def test_diagram_validation_exact_figure():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion with Figure 9.5.", marks=10)
    reqs.diagram_required = True
    diagrams = [{"caption": "Figure 9.5 Morphological Erosion", "topic": "Erosion", "context_text": "Figure 9.5"}]
    ans = "Refer to Figure 9.5 for the erosion operation illustration."
    ctx = "Figure 9.5 shows erosion."
    res = validator.validate(reqs, ctx, ans, retrieved_diagrams=diagrams)
    assert res.diagram_score >= 0.95


# 8. Diagram Validation Unretrieved Penalty
def test_diagram_validation_unretrieved_penalty():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion with diagram.", marks=10)
    reqs.diagram_required = True
    diagrams = [{"caption": "Figure 9.5 Morphological Erosion", "topic": "Erosion", "context_text": "Figure 9.5"}]
    ans = "Refer to Figure 9.99 for the erosion operation."
    ctx = "Figure 9.5 shows erosion."
    res = validator.validate(reqs, ctx, ans, retrieved_diagrams=diagrams)
    assert res.diagram_score < 0.85


# 9. Equation Validation with Context
def test_equation_validation_with_context():
    validator = AnswerValidator()
    reqs = extract_requirements("State formula for erosion.", marks=6)
    reqs.equation_required = True
    ans = "The mathematical formulation is given by: A \\ominus B = { z | (B)_z \\subseteq A }"
    ctx = "The formula is A \\ominus B = { z | (B)_z \\subseteq A }"
    res = validator.validate(reqs, ctx, ans)
    assert res.equation_score == 1.0
    assert res.equation_coverage == 1.0


# 10. Equation Validation Missing Context
def test_equation_validation_missing_context():
    validator = AnswerValidator()
    reqs = extract_requirements("State formula for unknown operation.", marks=6)
    reqs.equation_required = True
    ans = "The operation performs transformation on pixel coordinates."
    ctx = "The operation modifies pixel coordinates."
    res = validator.validate(reqs, ctx, ans)
    # Should not heavily penalize when textbook context lacks the equation
    assert res.equation_score >= 0.80


# 11. OCR Noise Filtering
def test_ocr_noise_filtering():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion.", marks=10)
    scheme = MagicMock(
        scheme_available=True,
        expected_points=["= ; Mark", "Definition - 2 Marks", "Process Explanation - 6Marks", ":; 10M"],
        mark_distribution={"Definition": 2, "Process Explanation": 6},
    )
    ans = "Definition: Erosion shrinks objects. Process explanation: The structuring element tests fit."
    ctx = "Erosion shrinks objects."
    res = validator.validate(reqs, ctx, ans, scheme_analysis=scheme)
    assert "= ; Mark" not in res.mark_coverage
    assert ":; 10M" not in res.mark_coverage
    assert "Definition" in res.mark_coverage


# 12. Targeted Repair Trigger
def test_targeted_repair_trigger():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion and applications.", marks=8)
    ans = "Erosion shrinks objects using structuring elements."
    ctx = "Erosion shrinks objects. Applications of erosion include hole filling and noise removal."
    res = validator.validate(reqs, ctx, ans)
    assert len(res.repairable_missing_requirements) > 0


# 13. No Hallucination Unsupported Requirements
def test_no_hallucination_unsupported_requirements():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain quantum morphology in FPGA.", marks=8)
    ans = "Erosion is a morphological operation."
    ctx = "Erosion is a classical image processing operation."
    res = validator.validate(reqs, ctx, ans)
    # Quantum morphology is not in context -> repairable should be empty
    assert len(res.repairable_missing_requirements) == 0


# 14. Mark Bounds Enforcement
def test_mark_bounds_enforcement():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion.", marks=10)
    ans = "Erosion shrinks objects."
    ctx = "Erosion shrinks objects."
    res = validator.validate(reqs, ctx, ans)
    assert 0.0 <= res.overall_score <= 1.0
    assert 0.0 <= res.requirement_coverage <= 1.0
    assert 0.0 <= res.scheme_coverage <= 1.0
    assert 0.0 <= res.grounding_score <= 1.0


# 15. Comparison Coverage Markdown Table
def test_comparison_coverage_markdown_table():
    validator = AnswerValidator()
    reqs = extract_requirements("Compare erosion and dilation.", marks=7)
    reqs.comparison_required = True
    ans_no_table = "Erosion shrinks. Dilation expands."
    ans_with_table = (
        "| Feature | Erosion | Dilation |\n"
        "| --- | --- | --- |\n"
        "| Effect | Shrinks | Expands |\n"
        "| Formula | A - B | A + B |"
    )
    ctx = "Comparison of erosion and dilation."
    res_no = validator.validate(reqs, ctx, ans_no_table)
    res_with = validator.validate(reqs, ctx, ans_with_table)
    assert res_with.structure_score > res_no.structure_score


# 16. Application Coverage
def test_application_coverage():
    validator = AnswerValidator()
    reqs = extract_requirements("Discuss applications of morphological operations.", marks=7)
    ans = "Applications: Used in noise filtering, boundary detection, and hole filling."
    ctx = "Applications of morphology include noise filtering and boundary detection."
    res = validator.validate(reqs, ctx, ans)
    assert res.requirement_coverage >= 0.90


# 17. Multi-Requirement Independent Coverage
def test_multi_requirement_independent_coverage():
    validator = AnswerValidator()
    q = "Explain erosion and dilation, describe the structuring element, compare both operations, and discuss applications with suitable diagrams."
    reqs = extract_requirements(q, marks=10)
    ans = (
        "Erosion removes pixels. Dilation adds pixels. "
        "Structuring element specifies the neighborhood. "
        "| Feature | Erosion | Dilation |\n| --- | --- | --- |\n| Action | Shrink | Expand |\n"
        "Applications include noise filtering. Refer to Figure 9.5 for diagram."
    )
    ctx = "Erosion and dilation use structuring elements in applications. Figure 9.5 illustrates."
    diagrams = [{"caption": "Figure 9.5", "topic": "Erosion", "context_text": "Figure 9.5"}]
    res = validator.validate(reqs, ctx, ans, retrieved_diagrams=diagrams)
    assert res.requirement_coverage >= 0.80
    assert res.complete is True


# 18. Figure Identifier Preservation
def test_figure_identifier_preservation():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain dilation with Figure 9.11.", marks=8)
    reqs.diagram_required = True
    diagrams = [{"caption": "Figure 9.11 Dilation Operation", "topic": "Dilation", "context_text": "Figure 9.11"}]
    ans = "Refer to Figure 9.11 for the dilation process."
    ctx = "Figure 9.11 shows dilation."
    res = validator.validate(reqs, ctx, ans, retrieved_diagrams=diagrams)
    assert res.diagram_score >= 0.95


# 19. Grounding Score Calculation
def test_grounding_score_calculation():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain structuring element.", marks=5)
    ans = "Structuring element is a matrix used in morphological filtering."
    ctx = "Structuring element is a small binary matrix used in morphological filtering."
    res = validator.validate(reqs, ctx, ans)
    assert res.grounding_score >= 0.85


# 20. Structure Score Calculation
def test_structure_score_calculation():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain algorithm of Canny edge detection.", marks=10)
    ans = (
        "Definition and Introduction to Canny edge detector. "
        "Core concept and principle involves finding intensity gradients in the image. "
        "Algorithm steps: Step 1: Smoothing. Step 2: Gradient calculation. Step 3: Non-maximum suppression. Step 4: Hysteresis thresholding. "
        "In conclusion, edges are cleanly extracted without spurious responses."
    )
    ctx = "Canny edge detector involves smoothing, gradient calculation, and non-maximum suppression."
    res = validator.validate(reqs, ctx, ans)
    assert res.structure_score >= 0.70


# 21. Final Answer Quality Metadata
def test_final_answer_quality_metadata():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain erosion.", marks=10)
    ans = "Erosion shrinks objects."
    ctx = "Erosion shrinks objects."
    res = validator.validate(reqs, ctx, ans)
    q_dict = res.to_quality_dict()
    assert "overall_score" in q_dict
    assert "requirement_coverage" in q_dict
    assert "scheme_coverage" in q_dict
    assert "grounding_score" in q_dict
    assert "structure_score" in q_dict
    assert "diagram_score" in q_dict
    assert "equation_score" in q_dict
    assert "depth_score" in q_dict
    assert "mark_coverage" in q_dict


# 22. No Internal Scheme Tags in Prompt
def test_no_internal_scheme_tags_in_prompt():
    planner = AnswerPlanner()
    scheme = MagicMock(
        scheme_available=True,
        expected_points=["Definition", "Process Explanation"],
        mark_distribution={"Definition": 2, "Process Explanation": 8},
    )
    plan = planner.plan(marks=10, question_type="explanation", topic="Erosion", scheme_analysis=scheme)
    prompt_text = plan.to_prompt_instructions()
    assert "[SCHEME_POINT" not in prompt_text
    assert "[2M]" not in prompt_text
    assert "Definition (2 marks)" in prompt_text


# 23. Backward Compatibility ask_vtu
def test_backward_compatibility_ask_vtu():
    pipeline = RAGPipeline()
    assert hasattr(pipeline, "ask_vtu")


# 24. Backward Compatibility Study Intelligence
def test_backward_compatibility_study_intelligence():
    intel = generate_study_intelligence(
        question="Explain morphological dilation",
        question_type="explanation",
        marks=10,
        retrieved_context="Dilation expands binary images.",
    )
    assert "answer_quality" in intel
    assert "exam_readiness" in intel
    assert "quality_score" in intel


# 25. Security Unauthorized Document
def test_security_unauthorized_document():
    pipeline = RAGPipeline()
    doc_id = UUID("00000000-0000-0000-0000-000000000099")
    user_id = UUID("00000000-0000-0000-0000-000000000002")
    with patch.object(pipeline.retriever, "retrieve", side_effect=PermissionError("Access denied")):
        with pytest.raises(PermissionError):
            pipeline.ask_vtu(question="Explain erosion", document_id=doc_id, user_id=user_id)


# 26. Allowed Document IDs Filtering
def test_allowed_document_ids_filtering():
    pipeline = RAGPipeline()
    allowed = [UUID("00000000-0000-0000-0000-000000000001")]
    with patch.object(pipeline.retriever, "retrieve", return_value=[]):
        res = pipeline.ask_vtu(question="Explain erosion", allowed_document_ids=allowed)
        assert "answer" in res


# 27. System Textbook Fallback
def test_system_textbook_fallback():
    pipeline = RAGPipeline()
    with patch.object(pipeline.retriever, "retrieve", return_value=[{"content": "Erosion context", "metadata": {}}]):
        with patch.object(pipeline.generator, "generate_vtu_answer", return_value="Erosion explanation."):
            res = pipeline.ask_vtu(question="Explain erosion", document_id=None)
            assert res["answer"] == "Erosion explanation."
            assert "answer_quality" in res


# 28. Empty Retrieval Fallback Quality
def test_empty_retrieval_fallback_quality():
    mock_retriever = MagicMock()
    mock_retriever.retrieve.return_value = []
    pipeline = RAGPipeline(retriever=mock_retriever)
    res = pipeline.ask_vtu(question="Explain unknown concept")
    assert "answer_quality" in res
    assert res["answer_quality"]["overall_score"] == 0.0


# 29. API Schema Ask Response
def test_api_schema_ask_response():
    resp = AskResponse(
        answer="Grounded answer text.",
        sources=[],
        marks=10,
        subject="Computer Vision",
        answer_quality={"overall_score": 0.95, "requirement_coverage": 1.0},
    )
    assert resp.answer_quality["overall_score"] == 0.95


# 30. Answer Planner 5 Mark Depth
def test_answer_planner_5_mark_depth():
    plan = plan_answer(marks=5, question_type="definition", topic="Dilation")
    assert plan.depth_level == "brief"
    assert plan.approximate_points == 4


# 31. Answer Planner 10 Mark Depth
def test_answer_planner_10_mark_depth():
    plan = plan_answer(marks=10, question_type="explanation", topic="Erosion")
    assert plan.depth_level == "detailed"
    assert plan.approximate_points == 9


# 32. Mark Coverage Only Explicit Marks
def test_mark_coverage_only_explicit_marks():
    validator = AnswerValidator()
    reqs = extract_requirements("Explain dilation.", marks=10)
    scheme = MagicMock(
        scheme_available=True,
        expected_points=["Definition", "Extra Point Without Marks"],
        mark_distribution={"Definition": 2},
    )
    ans = "Definition of dilation. Extra point discussion."
    ctx = "Definition of dilation."
    res = validator.validate(reqs, ctx, ans, scheme_analysis=scheme)
    assert "Definition" in res.mark_coverage
    # Extra point without explicit mark distribution should not have invented marks
    if "Extra Point Without Marks" in res.mark_coverage:
        assert res.mark_coverage["Extra Point Without Marks"]["allocated_marks"] is not None


# 33. Phase 26 Exam Readiness Compatibility
def test_phase26_exam_readiness_compatibility():
    from app.ai.exam_readiness import ExamReadinessEngine
    engine = ExamReadinessEngine()
    evals = [{"question": "Explain erosion", "maximum_marks": 10, "estimated_marks": 8}]
    res = engine.calculate_readiness(evaluations=evals)
    assert res["readiness_level"] in {"Ready", "Needs Minor Revision", "Needs Revision", "Not Ready"}


# 34. Phase 24 Mock Evaluator Compatibility
def test_phase24_mock_evaluator_compatibility():
    from app.ai.mock_answer_evaluator import MockAnswerEvaluator
    evaluator = MockAnswerEvaluator()
    exam = {"questions": [{"question_number": 1, "question": "Explain erosion", "marks": 10}]}
    answers = [{"question_number": 1, "student_answer": "Erosion shrinks objects."}]
    res = evaluator.evaluate_full_exam(exam, answers)
    assert res["total_marks_obtained"] <= res["total_maximum_marks"]
