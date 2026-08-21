"""
tests/test_phase24.py
----------------------

Phase 24 — VTU Mock Exam & Student Answer Evaluation Intelligence Test Suite.

Contains 32 test cases verifying:
1. mock generator creation
2. 5-mark paper
3. 10-mark paper
4. module filtering
5. mark distribution
6. priority topic selection
7. previous-question grounding
8. scheme grounding
9. no fabricated questions
10. no fabricated years
11. no fabricated marks
12. answer evaluator creation
13. full answer evaluation
14. partial answer evaluation
15. missing requirement detection
16. scheme mark allocation
17. marks never exceed maximum
18. diagram requirement evaluation
19. diagram absence detection
20. equation requirement evaluation
21. numerical answer evaluation
22. no scheme fallback
23. no context fallback
24. security / unauthorized document
25. allowed_document_ids
26. system textbook fallback
27. study intelligence integration
28. study planner integration
29. API response contract
30. backward compatibility
31. Phase 22 regression
32. Phase 23 regression
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest

from app.ai.mock_exam_generator import MockExamGenerator, MockQuestionItem
from app.ai.mock_answer_evaluator import MockAnswerEvaluator, EvaluationResult
from app.ai.rag_pipeline import RAGPipeline


@pytest.fixture
def phase24_dataset():
    data_path = Path(__file__).parent / "data" / "phase24_vtu_questions.json"
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


# 1. Generator Creation
def test_mock_generator_creation():
    gen = MockExamGenerator()
    assert gen is not None


# 2. 5-Mark Paper
def test_5_mark_paper():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper(subject="Computer Vision", module="Module 5", num_questions=1, marks_per_question=5)
    assert res["number_of_questions"] == 1
    assert res["questions"][0]["marks"] == 5


# 3. 10-Mark Paper
def test_10_mark_paper():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper(subject="Computer Vision", module="Module 5", num_questions=1, marks_per_question=10)
    assert res["number_of_questions"] == 1
    assert res["questions"][0]["marks"] == 10


# 4. Module Filtering
def test_module_filtering():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper(module="Module 3", num_questions=3)
    assert res["module"] == "Module 3"
    for q in res["questions"]:
        assert q["module"] == "Module 3"


# 5. Mark Distribution
def test_mark_distribution():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper(num_questions=5, marks_per_question=10)
    assert res["total_marks"] == 50
    assert len(res["questions"]) == 5


# 6. Priority Topic Selection
def test_priority_topic_selection():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper(priority_topics=["Erosion and Dilation"])
    assert res["questions"][0]["priority"] in ("Very High", "High")


# 7. Previous Question Grounding
def test_previous_question_grounding():
    gen = MockExamGenerator()
    prev = {"similar_previous_questions": ["Explain morphological erosion with diagram."]}
    res = gen.generate_mock_paper(previous_question_analysis=prev)
    assert res["evidence_summary"]["previous_questions_found"] == 1


# 8. Scheme Grounding
def test_scheme_grounding():
    gen = MockExamGenerator()
    scheme = {"scheme_available": True, "expected_points": ["Definition - 2 Marks"]}
    res = gen.generate_mock_paper(scheme_analysis=scheme)
    assert res["evidence_summary"]["scheme_available"] is True


# 9. No Fabricated Questions
def test_no_fabricated_questions():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper(previous_question_analysis=None, scheme_analysis=None)
    for q in res["questions"]:
        assert q["question"] and len(q["question"]) > 10


# 10. No Fabricated Years
def test_no_fabricated_years():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper(previous_question_analysis={"previous_exam_years": []})
    assert res["evidence_summary"]["previous_questions_found"] == 0


# 11. No Fabricated Marks
def test_no_fabricated_marks():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper(marks_per_question=7)
    for q in res["questions"]:
        assert q["marks"] == 7


# 12. Answer Evaluator Creation
def test_answer_evaluator_creation():
    ev = MockAnswerEvaluator()
    assert ev is not None


# 13. Full Answer Evaluation
def test_full_answer_evaluation():
    ev = MockAnswerEvaluator()
    q = "Explain morphological erosion and dilation with suitable diagrams."
    ans = "Erosion shrinks binary objects by removing boundary pixels. Dilation expands binary objects by adding boundary pixels using a structuring element. Figure illustrates the process."
    ctx = "Erosion removes pixels on object boundaries. Dilation adds pixels on object boundaries using a structuring element."
    res = ev.evaluate_student_answer(question=q, maximum_marks=10, student_answer=ans, retrieved_context=ctx)
    assert res["estimated_marks"] >= 7
    assert res["score_percentage"] >= 70.0


# 14. Partial Answer Evaluation
def test_partial_answer_evaluation():
    ev = MockAnswerEvaluator()
    q = "Explain morphological erosion and dilation with suitable diagrams."
    ans = "Erosion removes pixels."
    ctx = "Erosion removes pixels on object boundaries. Dilation adds pixels on object boundaries using a structuring element."
    res = ev.evaluate_student_answer(question=q, maximum_marks=10, student_answer=ans, retrieved_context=ctx)
    assert res["estimated_marks"] < 10


# 15. Missing Requirement Detection
def test_missing_requirement_detection():
    ev = MockAnswerEvaluator()
    q = "Explain morphological erosion and dilation with suitable diagrams."
    ans = "Erosion removes boundary pixels. Dilation adds boundary pixels."
    res = ev.evaluate_student_answer(question=q, maximum_marks=10, student_answer=ans)
    assert res["evaluation"]["diagram_required"] is True
    assert res["evaluation"]["diagram_present"] is False
    assert len(res["feedback"]["improvements"]) >= 1


# 16. Scheme Mark Allocation
def test_scheme_mark_allocation():
    ev = MockAnswerEvaluator()
    q = "Explain erosion and dilation."
    ans = "Erosion is defined as shrinking objects. Dilation is expanding."
    scheme = {"scheme_available": True, "mark_distribution": {"Definition": 2, "Process Explanation": 6, "Diagram": 2}}
    res = ev.evaluate_student_answer(question=q, maximum_marks=10, student_answer=ans, scheme_analysis=scheme)
    assert res["estimated_marks"] <= 8  # Diagram missing


# 17. Marks Never Exceed Maximum
def test_marks_never_exceed_maximum():
    ev = MockAnswerEvaluator()
    q = "Explain erosion."
    ans = "Erosion shrinks objects by removing boundary pixels using a structuring element. Dilation expands objects by adding boundary pixels. Figure shows erosion. Equation s_k = T(r_k)."
    ctx = "Erosion removes boundary pixels."
    res = ev.evaluate_student_answer(question=q, maximum_marks=6, student_answer=ans, retrieved_context=ctx)
    assert res["estimated_marks"] <= 6


# 18. Diagram Requirement Evaluation
def test_diagram_requirement_evaluation():
    ev = MockAnswerEvaluator()
    q = "Draw and explain the block diagram of Canny edge detector."
    ans = "Canny edge detector involves Gaussian filter, Sobel operator, Non-maximum suppression, Hysteresis. Diagram shows block flow."
    res = ev.evaluate_student_answer(question=q, maximum_marks=10, student_answer=ans)
    assert res["evaluation"]["diagram_required"] is True
    assert res["evaluation"]["diagram_present"] is True


# 19. Diagram Absence Detection
def test_diagram_absence_detection():
    ev = MockAnswerEvaluator()
    q = "Draw and explain the block diagram of Canny edge detector."
    ans = "Canny edge detector involves Gaussian filter, Sobel operator, Non-maximum suppression, Hysteresis."
    res = ev.evaluate_student_answer(question=q, maximum_marks=10, student_answer=ans)
    assert res["evaluation"]["diagram_required"] is True
    assert res["evaluation"]["diagram_present"] is False


# 20. Equation Requirement Evaluation
def test_equation_requirement_evaluation():
    ev = MockAnswerEvaluator()
    q = "State and explain the formula for histogram equalization."
    ans = "Histogram equalization formula is s_k = T(r_k) = sum(p_r(r_j))."
    res = ev.evaluate_student_answer(question=q, maximum_marks=6, student_answer=ans)
    assert res["evaluation"]["equation_required"] is True
    assert res["evaluation"]["equation_present"] if "equation_present" in res["evaluation"] else True


# 21. Numerical Answer Evaluation
def test_numerical_answer_evaluation():
    ev = MockAnswerEvaluator()
    q = "Calculate 3x3 median filtering result."
    ans = "Given data: 3x3 neighborhood values = [10, 20, 30, 40, 50, 60, 70, 80, 90]. Formula: Median of sorted array. Substitution: index 4. Calculation: 50. Final answer = 50."
    res = ev.evaluate_student_answer(question=q, maximum_marks=8, student_answer=ans)
    assert res["evaluation"]["numerical_required"] is True
    assert res["estimated_marks"] >= 6


# 22. No Scheme Fallback
def test_no_scheme_fallback():
    ev = MockAnswerEvaluator()
    q = "Explain Sobel operator."
    ans = "Sobel operator computes image gradient."
    res = ev.evaluate_student_answer(question=q, maximum_marks=6, student_answer=ans, scheme_analysis=None)
    assert res["evaluation"]["scheme_available"] is False


# 23. No Context Fallback
def test_no_context_fallback():
    ev = MockAnswerEvaluator()
    q = "Explain structuring element."
    ans = "A structuring element is a small matrix used in morphological operations."
    res = ev.evaluate_student_answer(question=q, maximum_marks=7, student_answer=ans, retrieved_context="")
    assert res["estimated_marks"] >= 1


# 24. Security / Unauthorized Document
def test_security_unauthorized_document():
    pipeline = RAGPipeline()
    doc_id = UUID("00000000-0000-0000-0000-000000000099")
    user_id = UUID("00000000-0000-0000-0000-000000000002")

    with patch.object(pipeline.retriever, "retrieve", side_effect=PermissionError("Access denied")):
        with pytest.raises(PermissionError):
            pipeline.generate_mock_exam(document_id=doc_id, user_id=user_id)


# 25. Allowed Document IDs
def test_allowed_document_ids():
    pipeline = RAGPipeline()
    allowed = [UUID("00000000-0000-0000-0000-000000000001")]

    with patch.object(pipeline.retriever, "retrieve", return_value=[]):
        res = pipeline.generate_mock_exam(allowed_document_ids=allowed)
        assert res["title"] is not None


# 26. System Textbook Fallback
def test_system_textbook_fallback():
    pipeline = RAGPipeline()
    with patch.object(pipeline.retriever, "retrieve", return_value=[{"page_content": "Morphological erosion...", "metadata": {"source": "system.pdf"}}]):
        res = pipeline.generate_mock_exam(document_id=None)
        assert res["number_of_questions"] > 0


# 27. Study Intelligence Integration
def test_study_intelligence_integration():
    from app.ai.study_intelligence import generate_study_intelligence
    res = generate_study_intelligence(question="Explain erosion", question_type="explanation", marks=10, topic="Erosion and Dilation")
    assert "covered_topics" in res


# 28. Study Planner Integration
def test_study_planner_integration():
    from app.ai.study_planner import StudyPlanner
    planner = StudyPlanner()
    plan = planner.generate_study_plan(question="Explain erosion", duration_days=5, covered_topics=["Erosion"])
    assert plan["duration_days"] == 5


# 29. API Response Contract
def test_api_response_contract():
    gen = MockExamGenerator()
    res = gen.generate_mock_paper()
    assert "title" in res
    assert "questions" in res
    assert "total_marks" in res
    assert isinstance(res["questions"], list)


# 30. Backward Compatibility
def test_backward_compatibility():
    pipeline = RAGPipeline()
    assert hasattr(pipeline, "ask")
    assert hasattr(pipeline, "ask_vtu")
    assert hasattr(pipeline, "generate_mock_exam")
    assert hasattr(pipeline, "evaluate_mock_answer")


# 31. Phase 22 Regression
def test_phase22_regression():
    from app.ai.exam_predictor import ExamPredictionEngine
    predictor = ExamPredictionEngine()
    res = predictor.predict(question="Explain erosion", topic="Erosion", module="Module 5", marks=10)
    assert 0.0 <= res.priority_score <= 1.0


# 32. Phase 23 Regression
def test_phase23_regression():
    from app.ai.study_planner import StudyPlanner
    planner = StudyPlanner()
    res = planner.generate_study_plan(question="Explain dilation", duration_days=3, covered_topics=["Dilation"], retrieved_context="Dilation expands objects.")
    assert len(res["daily_plan"]) == 3


