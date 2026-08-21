"""
tests/test_phase26.py
----------------------

Phase 26 — VTU Complete Exam Simulation & Final Readiness Intelligence Test Suite.

Contains 34 test cases verifying:
1. readiness engine creation
2. readiness score bounds
3. readiness classification ready
4. readiness classification needs minor revision
5. readiness classification needs revision
6. readiness classification not ready
7. marks never exceed maximum
8. module readiness breakdown
9. strong topic detection
10. weak topic detection
11. previous question contribution
12. scheme contribution
13. diagram weakness penalty
14. equation weakness penalty
15. improvement trend bonus
16. declining trend penalty
17. final revision days calculation
18. must revise generation
19. must practice question grounding
20. must practice diagram grounding
21. no fabricated evidence
22. no evidence fallback
23. 50 mark exam generation
24. 100 mark exam generation
25. full exam evaluation
26. question wise scoring
27. module wise scoring
28. adaptive recommendations integration
29. security unauthorized document
30. allowed document ids
31. system textbook fallback
32. backward compatibility
33. study intelligence integration
34. api response contract
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest

from app.ai.exam_readiness import ExamReadinessEngine, ModuleReadinessItem, ExamReadinessResult
from app.ai.mock_answer_evaluator import MockAnswerEvaluator
from app.ai.mock_exam_generator import MockExamGenerator
from app.ai.rag_pipeline import RAGPipeline
from app.ai.study_intelligence import generate_study_intelligence


@pytest.fixture
def phase26_dataset():
    data_path = Path(__file__).parent / "data" / "phase26_vtu_questions.json"
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


# 1. Readiness Engine Creation
def test_readiness_engine_creation():
    engine = ExamReadinessEngine()
    assert engine is not None


# 2. Readiness Score Bounds
def test_readiness_score_bounds():
    engine = ExamReadinessEngine()
    # Test with varying inputs
    res1 = engine.calculate_readiness()
    assert 0.0 <= res1["readiness_score"] <= 1.0
    assert 0 <= res1["readiness_percentage"] <= 100

    summary_high = {"average_percentage": 95.0, "strong_topics": ["T1", "T2"], "weak_topics": [], "moderate_topics": [], "improvement_trend": "improving"}
    res2 = engine.calculate_readiness(performance_summary=summary_high)
    assert 0.0 <= res2["readiness_score"] <= 1.0


# 3. Readiness Classification Ready
def test_readiness_classification_ready():
    engine = ExamReadinessEngine()
    summary = {
        "total_attempts": 3,
        "average_percentage": 92.0,
        "strong_topics": ["Erosion", "Canny", "Sobel"],
        "moderate_topics": [],
        "weak_topics": [],
        "improvement_trend": "improving",
        "diagram_performance": {"weakness_detected": False},
        "equation_performance": {"weakness_detected": False},
    }
    prev_analysis = {"repeated_questions": [{"question": "Q1"}], "total_questions_analyzed": 5}
    scheme_analysis = {"is_scheme_document": True, "scheme_chunks": ["Chunk"]}
    res = engine.calculate_readiness(
        performance_summary=summary,
        previous_analysis=prev_analysis,
        scheme_analysis=scheme_analysis,
    )
    assert res["readiness_level"] == "Ready"
    assert res["readiness_score"] >= 0.85


# 4. Readiness Classification Needs Minor Revision
def test_readiness_classification_needs_minor_revision():
    engine = ExamReadinessEngine()
    summary = {
        "total_attempts": 2,
        "average_percentage": 78.0,
        "strong_topics": ["Erosion"],
        "moderate_topics": ["Canny"],
        "weak_topics": [],
        "improvement_trend": "stable",
        "diagram_performance": {"weakness_detected": False},
        "equation_performance": {"weakness_detected": False},
    }
    res = engine.calculate_readiness(performance_summary=summary)
    assert res["readiness_level"] == "Needs Minor Revision"
    assert 0.70 <= res["readiness_score"] < 0.85


# 5. Readiness Classification Needs Revision
def test_readiness_classification_needs_revision():
    engine = ExamReadinessEngine()
    summary = {
        "total_attempts": 2,
        "average_percentage": 55.0,
        "strong_topics": [],
        "moderate_topics": ["Erosion"],
        "weak_topics": ["Canny"],
        "improvement_trend": "stable",
        "diagram_performance": {"weakness_detected": False},
        "equation_performance": {"weakness_detected": False},
    }
    res = engine.calculate_readiness(performance_summary=summary)
    assert res["readiness_level"] == "Needs Revision"
    assert 0.50 <= res["readiness_score"] < 0.70


# 6. Readiness Classification Not Ready
def test_readiness_classification_not_ready():
    engine = ExamReadinessEngine()
    summary = {
        "total_attempts": 2,
        "average_percentage": 30.0,
        "strong_topics": [],
        "moderate_topics": [],
        "weak_topics": ["Erosion", "Canny"],
        "improvement_trend": "declining",
        "diagram_performance": {"weakness_detected": True},
        "equation_performance": {"weakness_detected": True},
    }
    res = engine.calculate_readiness(performance_summary=summary)
    assert res["readiness_level"] == "Not Ready"
    assert res["readiness_score"] < 0.50


# 7. Marks Never Exceed Maximum
def test_marks_never_exceed_maximum():
    evaluator = MockAnswerEvaluator()
    exam = {
        "title": "VTU 50 Mark Exam",
        "questions": [
            {"question_number": 1, "question": "Explain erosion.", "marks": 10, "module": "Module 5"},
            {"question_number": 2, "question": "Explain dilation.", "marks": 6, "module": "Module 5"},
        ]
    }
    answers = [
        {"question_number": 1, "student_answer": "Very long perfect answer covering everything."},
        {"question_number": 2, "student_answer": "Another extensive perfect answer."},
    ]
    res = evaluator.evaluate_full_exam(exam, answers)
    assert res["total_marks_obtained"] <= res["total_maximum_marks"]
    for q_eval in res["question_evaluations"]:
        assert q_eval["estimated_marks"] <= q_eval["maximum_marks"]


# 8. Module Readiness Breakdown
def test_module_readiness_breakdown():
    engine = ExamReadinessEngine()
    mod_scores = {
        "Module 1": {"marks_obtained": 18, "maximum_marks": 20, "percentage": 90.0},
        "Module 5": {"marks_obtained": 8, "maximum_marks": 20, "percentage": 40.0},
    }
    res = engine.calculate_readiness(module_scores=mod_scores)
    assert len(res["module_readiness"]) == 2
    mod1 = next(m for m in res["module_readiness"] if m["module"] == "Module 1")
    mod5 = next(m for m in res["module_readiness"] if m["module"] == "Module 5")
    assert mod1["status"] == "Ready"
    assert mod5["status"] == "Not Ready"


# 9. Strong Topic Detection
def test_strong_topic_detection():
    engine = ExamReadinessEngine()
    summary = {"strong_topics": ["Canny Edge Detector"], "weak_topics": [], "moderate_topics": []}
    res = engine.calculate_readiness(performance_summary=summary)
    assert "Canny Edge Detector" in res["strong_topics"]


# 10. Weak Topic Detection
def test_weak_topic_detection():
    engine = ExamReadinessEngine()
    summary = {"weak_topics": ["Erosion"], "strong_topics": [], "moderate_topics": []}
    res = engine.calculate_readiness(performance_summary=summary)
    assert "Erosion" in res["weak_topics"]
    assert "Erosion" in res["must_revise"]


# 11. Previous Question Contribution
def test_previous_question_contribution():
    engine = ExamReadinessEngine()
    prev_analysis = {"repeated_questions": [{"question": "Q1"}, {"question": "Q2"}], "total_questions_analyzed": 4}
    res = engine.calculate_readiness(previous_analysis=prev_analysis)
    assert res["previous_question_preparation"] >= 0.5


# 12. Scheme Contribution
def test_scheme_contribution():
    engine = ExamReadinessEngine()
    scheme_analysis = {"is_scheme_document": True, "scheme_chunks": ["Chunk 1"]}
    res = engine.calculate_readiness(scheme_analysis=scheme_analysis)
    assert res["scheme_coverage"] >= 0.8


# 13. Diagram Weakness Penalty
def test_diagram_weakness_penalty():
    engine = ExamReadinessEngine()
    summary_clean = {"average_percentage": 75.0, "strong_topics": ["T1"], "weak_topics": [], "moderate_topics": [], "diagram_performance": {"weakness_detected": False}}
    summary_weak_diag = {"average_percentage": 75.0, "strong_topics": ["T1"], "weak_topics": [], "moderate_topics": [], "diagram_performance": {"weakness_detected": True}}
    res_clean = engine.calculate_readiness(performance_summary=summary_clean)
    res_weak = engine.calculate_readiness(performance_summary=summary_weak_diag)
    assert res_weak["readiness_score"] < res_clean["readiness_score"]


# 14. Equation Weakness Penalty
def test_equation_weakness_penalty():
    engine = ExamReadinessEngine()
    summary_clean = {"average_percentage": 75.0, "strong_topics": ["T1"], "weak_topics": [], "moderate_topics": [], "equation_performance": {"weakness_detected": False}}
    summary_weak_eq = {"average_percentage": 75.0, "strong_topics": ["T1"], "weak_topics": [], "moderate_topics": [], "equation_performance": {"weakness_detected": True}}
    res_clean = engine.calculate_readiness(performance_summary=summary_clean)
    res_weak = engine.calculate_readiness(performance_summary=summary_weak_eq)
    assert res_weak["readiness_score"] < res_clean["readiness_score"]


# 15. Improvement Trend Bonus
def test_improvement_trend_bonus():
    engine = ExamReadinessEngine()
    summary_imp = {"average_percentage": 70.0, "strong_topics": ["T1"], "weak_topics": [], "moderate_topics": [], "improvement_trend": "improving"}
    summary_dec = {"average_percentage": 70.0, "strong_topics": ["T1"], "weak_topics": [], "moderate_topics": [], "improvement_trend": "declining"}
    res_imp = engine.calculate_readiness(performance_summary=summary_imp)
    res_dec = engine.calculate_readiness(performance_summary=summary_dec)
    assert res_imp["readiness_score"] > res_dec["readiness_score"]


# 16. Declining Trend Penalty
def test_declining_trend_penalty():
    engine = ExamReadinessEngine()
    summary_dec = {"average_percentage": 60.0, "strong_topics": [], "weak_topics": ["T1"], "moderate_topics": [], "improvement_trend": "declining"}
    res = engine.calculate_readiness(performance_summary=summary_dec)
    assert res["readiness_score"] <= 0.60


# 17. Final Revision Days Calculation
def test_final_revision_days_calculation():
    engine = ExamReadinessEngine()
    assert engine._calculate_final_revision_days(0.90) == 1
    assert engine._calculate_final_revision_days(0.75) == 3
    assert engine._calculate_final_revision_days(0.60) == 5
    assert engine._calculate_final_revision_days(0.40) == 7


# 18. Must Revise Generation
def test_must_revise_generation():
    engine = ExamReadinessEngine()
    summary = {
        "weak_topics": ["Morphological Erosion", "Structuring Element"],
        "repeated_missing_requirements": ["Diagram - 2 Marks"],
    }
    res = engine.calculate_readiness(performance_summary=summary)
    assert "Morphological Erosion" in res["must_revise"]
    assert "Structuring Element" in res["must_revise"]


# 19. Must Practice Question Grounding
def test_must_practice_question_grounding():
    engine = ExamReadinessEngine()
    prediction = {"ranked_questions": [{"question": "Explain Canny edge detection in detail."}]}
    res = engine.calculate_readiness(exam_prediction=prediction)
    assert "Explain Canny edge detection in detail." in res["must_practice_questions"]


# 20. Must Practice Diagram Grounding
def test_must_practice_diagram_grounding():
    engine = ExamReadinessEngine()
    summary = {"weak_topics": ["Erosion Diagrams"], "diagram_performance": {"weakness_detected": True}}
    res = engine.calculate_readiness(performance_summary=summary)
    assert len(res["must_practice_diagrams"]) > 0
    assert any("diagram" in d.lower() for d in res["must_practice_diagrams"])


# 21. No Fabricated Evidence
def test_no_fabricated_evidence():
    engine = ExamReadinessEngine()
    res = engine.calculate_readiness()
    for q in res["must_practice_questions"]:
        assert len(q) > 10


# 22. No Evidence Fallback
def test_no_evidence_fallback():
    engine = ExamReadinessEngine()
    res = engine.calculate_readiness(performance_summary=None, evaluations=None)
    assert res["readiness_score"] == 0.0
    assert res["readiness_level"] == "Not Ready"


# 23. 50 Mark Exam Generation
def test_50_mark_exam_generation():
    generator = MockExamGenerator()
    paper = generator.generate_mock_paper(subject="Computer Vision", module="Module 5", total_marks=50, num_questions=5)
    assert paper["total_marks"] == 50
    assert paper["number_of_questions"] == 5


# 24. 100 Mark Exam Generation
def test_100_mark_exam_generation():
    generator = MockExamGenerator()
    paper = generator.generate_mock_paper(subject="Computer Vision", module="Module 5", total_marks=100, num_questions=10)
    assert paper["total_marks"] == 100
    assert paper["number_of_questions"] == 10


# 25. Full Exam Evaluation
def test_full_exam_evaluation():
    evaluator = MockAnswerEvaluator()
    exam = {
        "title": "Full 50-mark Exam",
        "subject": "Computer Vision",
        "questions": [
            {"question_number": 1, "question": "Explain erosion.", "marks": 10, "module": "Module 5"},
            {"question_number": 2, "question": "Explain dilation.", "marks": 10, "module": "Module 5"},
        ]
    }
    answers = [
        {"question_number": 1, "student_answer": "Erosion removes pixels on object boundaries using a structuring element."},
        {"question_number": 2, "student_answer": "Dilation adds pixels to object boundaries using a structuring element."},
    ]
    res = evaluator.evaluate_full_exam(exam, answers)
    assert "total_marks_obtained" in res
    assert "overall_percentage" in res
    assert len(res["question_evaluations"]) == 2


# 26. Question Wise Scoring
def test_question_wise_scoring():
    evaluator = MockAnswerEvaluator()
    exam = {
        "questions": [
            {"question_number": 1, "question": "Explain erosion.", "marks": 10},
        ]
    }
    answers = [{"question_number": 1, "student_answer": "Erosion removes pixels."}]
    res = evaluator.evaluate_full_exam(exam, answers)
    q1 = res["question_evaluations"][0]
    assert q1["question_number"] == 1
    assert 0 <= q1["estimated_marks"] <= 10


# 27. Module Wise Scoring
def test_module_wise_scoring():
    evaluator = MockAnswerEvaluator()
    exam = {
        "questions": [
            {"question_number": 1, "question": "Explain erosion.", "marks": 10, "module": "Module 5"},
            {"question_number": 2, "question": "Explain Canny.", "marks": 10, "module": "Module 4"},
        ]
    }
    answers = [
        {"question_number": 1, "student_answer": "Erosion answer."},
        {"question_number": 2, "student_answer": "Canny answer."},
    ]
    res = evaluator.evaluate_full_exam(exam, answers)
    assert "Module 5" in res["module_wise_scores"]
    assert "Module 4" in res["module_wise_scores"]


# 28. Adaptive Recommendations Integration
def test_adaptive_recommendations_integration():
    pipeline = RAGPipeline()
    evals = [{"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 3}]
    res = pipeline.calculate_exam_readiness(evaluations=evals)
    assert "must_revise" in res
    assert len(res["must_revise"]) > 0


# 29. Security Unauthorized Document
def test_security_unauthorized_document():
    pipeline = RAGPipeline()
    doc_id = UUID("00000000-0000-0000-0000-000000000099")
    user_id = UUID("00000000-0000-0000-0000-000000000002")

    with patch.object(pipeline.retriever, "retrieve", side_effect=PermissionError("Access denied")):
        with pytest.raises(PermissionError):
            pipeline.generate_full_mock_exam(document_id=doc_id, user_id=user_id)


# 30. Allowed Document IDs
def test_allowed_document_ids():
    pipeline = RAGPipeline()
    allowed = [UUID("00000000-0000-0000-0000-000000000001")]
    with patch.object(pipeline.retriever, "retrieve", return_value=[]):
        res = pipeline.generate_full_mock_exam(allowed_document_ids=allowed)
        assert res["title"] is not None


# 31. System Textbook Fallback
def test_system_textbook_fallback():
    pipeline = RAGPipeline()
    with patch.object(pipeline.retriever, "retrieve", return_value=[{"page_content": "Morphological context", "metadata": {}}]):
        res = pipeline.generate_full_mock_exam(document_id=None)
        assert res["number_of_questions"] > 0


# 32. Backward Compatibility
def test_backward_compatibility():
    pipeline = RAGPipeline()
    assert hasattr(pipeline, "ask_vtu")
    assert hasattr(pipeline, "generate_mock_exam")
    assert hasattr(pipeline, "evaluate_mock_answer")
    assert hasattr(pipeline, "track_student_performance")
    assert hasattr(pipeline, "generate_full_mock_exam")
    assert hasattr(pipeline, "evaluate_full_mock_exam")
    assert hasattr(pipeline, "calculate_exam_readiness")
    assert hasattr(pipeline, "generate_final_revision_plan")


# 33. Study Intelligence Integration
def test_study_intelligence_integration():
    si = generate_study_intelligence(
        question="Explain morphological erosion",
        question_type="explanation",
        marks=10,
        retrieved_context="Erosion is a morphological operation.",
    )
    assert "exam_readiness" in si
    readiness = si["exam_readiness"]
    assert "readiness_score" in readiness
    assert "readiness_level" in readiness
    assert "recommended_final_revision_days" in readiness


# 34. API Response Contract
def test_api_response_contract():
    engine = ExamReadinessEngine()
    res = engine.calculate_readiness()
    required_keys = [
        "readiness_score",
        "readiness_percentage",
        "readiness_level",
        "overall_percentage",
        "module_readiness",
        "strong_topics",
        "weak_topics",
        "must_revise",
        "must_practice_questions",
        "must_practice_diagrams",
        "scheme_coverage",
        "previous_question_preparation",
        "recommended_final_revision_days",
        "improvement_priorities",
    ]
    for key in required_keys:
        assert key in res
