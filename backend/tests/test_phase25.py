"""
tests/test_phase25.py
----------------------

Phase 25 — Student Performance Tracking & Adaptive Learning Intelligence Test Suite.

Contains 34 test cases verifying:
1. tracker creation
2. empty performance history
3. single attempt tracking
4. multiple attempts tracking
5. improving trend detection
6. declining trend detection
7. stable trend detection
8. weak topic detection
9. strong topic detection
10. moderate topic detection
11. repeated missing requirements
12. diagram weakness detection
13. equation weakness detection
14. adaptive engine creation
15. adaptive recommendations low mastery
16. adaptive recommendations moderate mastery
17. adaptive recommendations high mastery
18. weak topic priority boost
19. strong topic deprioritization
20. diagram deficiency action recommendations
21. equation deficiency action recommendations
22. study planner integration
23. mock exam generator integration
24. rag pipeline track performance
25. rag pipeline adaptive recommendations
26. rag pipeline adaptive mock exam
27. rag pipeline adaptive study plan
28. no fabricated topics or questions
29. security unauthorized document
30. allowed document ids
31. system textbook fallback
32. backward compatibility
33. phase24 regression
34. phase23 regression
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest

from app.ai.performance_tracker import StudentPerformanceTracker, TopicPerformanceItem, PerformanceSummary
from app.ai.adaptive_learning import AdaptiveLearningEngine, AdaptiveRecommendations
from app.ai.rag_pipeline import RAGPipeline


@pytest.fixture
def phase25_dataset():
    data_path = Path(__file__).parent / "data" / "phase25_vtu_questions.json"
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


# 1. Tracker Creation
def test_tracker_creation():
    tracker = StudentPerformanceTracker()
    assert tracker is not None


# 2. Empty Performance History
def test_empty_performance_history():
    tracker = StudentPerformanceTracker()
    summary = tracker.track_performance([])
    assert summary["total_attempts"] == 0
    assert summary["average_percentage"] == 0.0
    assert summary["improvement_trend"] == "insufficient_data"


# 3. Single Attempt Tracking
def test_single_attempt_tracking():
    tracker = StudentPerformanceTracker()
    evals = [
        {
            "question": "Explain morphological erosion.",
            "maximum_marks": 10,
            "estimated_marks": 4,
            "evaluation": {"diagram_required": True, "diagram_present": False, "missing_points": ["Diagram"]}
        }
    ]
    summary = tracker.track_performance(evals)
    assert summary["total_attempts"] == 1
    assert summary["total_marks_obtained"] == 4
    assert summary["average_percentage"] == 40.0
    assert "Erosion" in summary["weak_topics"]


# 4. Multiple Attempts Tracking
def test_multiple_attempts_tracking():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 8},
        {"question": "Explain dilation.", "maximum_marks": 10, "estimated_marks": 7},
        {"question": "Explain structuring element.", "maximum_marks": 10, "estimated_marks": 9},
    ]
    summary = tracker.track_performance(evals)
    assert summary["total_attempts"] == 3
    assert summary["total_marks_obtained"] == 24
    assert summary["total_maximum_marks"] == 30
    assert summary["average_percentage"] == 80.0


# 5. Improving Trend Detection
def test_improving_trend_detection():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 3},
        {"question": "Explain dilation.", "maximum_marks": 10, "estimated_marks": 5},
        {"question": "Explain structuring element.", "maximum_marks": 10, "estimated_marks": 8},
        {"question": "Explain hole filling.", "maximum_marks": 10, "estimated_marks": 9},
    ]
    summary = tracker.track_performance(evals)
    assert summary["improvement_trend"] == "improving"


# 6. Declining Trend Detection
def test_declining_trend_detection():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 9},
        {"question": "Explain dilation.", "maximum_marks": 10, "estimated_marks": 8},
        {"question": "Explain structuring element.", "maximum_marks": 10, "estimated_marks": 4},
        {"question": "Explain hole filling.", "maximum_marks": 10, "estimated_marks": 2},
    ]
    summary = tracker.track_performance(evals)
    assert summary["improvement_trend"] == "declining"


# 7. Stable Trend Detection
def test_stable_trend_detection():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 7},
        {"question": "Explain dilation.", "maximum_marks": 10, "estimated_marks": 7},
        {"question": "Explain structuring element.", "maximum_marks": 10, "estimated_marks": 7},
    ]
    summary = tracker.track_performance(evals)
    assert summary["improvement_trend"] == "stable"


# 8. Weak Topic Detection
def test_weak_topic_detection():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain morphological erosion.", "maximum_marks": 10, "estimated_marks": 3},
        {"question": "Explain morphological erosion with example.", "maximum_marks": 10, "estimated_marks": 4},
    ]
    summary = tracker.track_performance(evals)
    assert "Erosion" in summary["weak_topics"]


# 9. Strong Topic Detection
def test_strong_topic_detection():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain Canny edge detector.", "maximum_marks": 10, "estimated_marks": 9},
        {"question": "Draw block diagram of Canny edge detector.", "maximum_marks": 10, "estimated_marks": 10},
    ]
    summary = tracker.track_performance(evals)
    assert "Canny Edge Detector" in summary["strong_topics"]


# 10. Moderate Topic Detection
def test_moderate_topic_detection():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain structuring element.", "maximum_marks": 10, "estimated_marks": 6},
    ]
    summary = tracker.track_performance(evals)
    assert "Structuring Element" in summary["moderate_topics"]


# 11. Repeated Missing Requirements
def test_repeated_missing_requirements():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 6, "evaluation": {"missing_points": ["Structuring element definition"]}},
        {"question": "Explain dilation.", "maximum_marks": 10, "estimated_marks": 6, "evaluation": {"missing_points": ["Structuring element definition"]}},
    ]
    summary = tracker.track_performance(evals)
    assert "Structuring element definition" in summary["repeated_missing_requirements"]


# 12. Diagram Weakness Detection
def test_diagram_weakness_detection():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "Explain erosion with diagram.", "maximum_marks": 10, "estimated_marks": 5, "evaluation": {"diagram_required": True, "diagram_present": False}},
        {"question": "Explain dilation with diagram.", "maximum_marks": 10, "estimated_marks": 5, "evaluation": {"diagram_required": True, "diagram_present": False}},
    ]
    summary = tracker.track_performance(evals)
    assert summary["diagram_performance"]["weakness_detected"] is True


# 13. Equation Weakness Detection
def test_equation_weakness_detection():
    tracker = StudentPerformanceTracker()
    evals = [
        {"question": "State formula for histogram equalization.", "maximum_marks": 6, "estimated_marks": 2, "evaluation": {"equation_required": True, "equation_present": False}},
        {"question": "Calculate histogram equalization transformation.", "maximum_marks": 6, "estimated_marks": 2, "evaluation": {"equation_required": True, "equation_present": False}},
    ]
    summary = tracker.track_performance(evals)
    assert summary["equation_performance"]["weakness_detected"] is True


# 14. Adaptive Engine Creation
def test_adaptive_engine_creation():
    engine = AdaptiveLearningEngine()
    assert engine is not None


# 15. Adaptive Recommendations Low Mastery
def test_adaptive_recommendations_low_mastery():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": ["Erosion"],
        "moderate_topics": [],
        "strong_topics": [],
        "average_percentage": 40.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {"weakness_detected": False},
        "equation_performance": {"weakness_detected": False},
    }
    recs = engine.generate_recommendations(summary)
    assert recs["recommended_mark_levels"] == [5, 6]
    assert "Erosion" in recs["priority_topics"]


# 16. Adaptive Recommendations Moderate Mastery
def test_adaptive_recommendations_moderate_mastery():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": [],
        "moderate_topics": ["Structuring Element"],
        "strong_topics": [],
        "average_percentage": 65.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {"weakness_detected": False},
        "equation_performance": {"weakness_detected": False},
    }
    recs = engine.generate_recommendations(summary)
    assert recs["recommended_mark_levels"] == [6, 7, 8]


# 17. Adaptive Recommendations High Mastery
def test_adaptive_recommendations_high_mastery():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": [],
        "moderate_topics": [],
        "strong_topics": ["Canny Edge Detector"],
        "average_percentage": 88.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {"weakness_detected": False},
        "equation_performance": {"weakness_detected": False},
    }
    recs = engine.generate_recommendations(summary)
    assert recs["recommended_mark_levels"] == [8, 10]


# 18. Weak Topic Priority Boost
def test_weak_topic_priority_boost():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": ["Erosion"],
        "moderate_topics": ["Structuring Element"],
        "strong_topics": ["Canny Edge Detector"],
        "average_percentage": 60.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {},
        "equation_performance": {},
    }
    recs = engine.generate_recommendations(summary)
    # Weak topic must be first
    assert recs["priority_topics"][0] == "Erosion"


# 19. Strong Topic Deprioritization
def test_strong_topic_deprioritization():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": ["Erosion"],
        "moderate_topics": [],
        "strong_topics": ["Canny Edge Detector"],
        "average_percentage": 60.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {},
        "equation_performance": {},
    }
    recs = engine.generate_recommendations(summary)
    assert "Canny Edge Detector" not in recs["priority_topics"] or recs["priority_topics"][-1] == "Canny Edge Detector"


# 20. Diagram Deficiency Action Recommendations
def test_diagram_deficiency_action_recommendations():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": ["Erosion"],
        "moderate_topics": [],
        "strong_topics": [],
        "average_percentage": 45.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {"weakness_detected": True},
        "equation_performance": {"weakness_detected": False},
    }
    recs = engine.generate_recommendations(summary)
    assert any("diagram" in str(item).lower() for item in recs["focus_areas"] + recs["improvement_actions"])


# 21. Equation Deficiency Action Recommendations
def test_equation_deficiency_action_recommendations():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": ["Histogram Equalization"],
        "moderate_topics": [],
        "strong_topics": [],
        "average_percentage": 45.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {"weakness_detected": False},
        "equation_performance": {"weakness_detected": True},
    }
    recs = engine.generate_recommendations(summary)
    assert any("equation" in str(item).lower() or "formula" in str(item).lower() for item in recs["focus_areas"] + recs["improvement_actions"])


# 22. Study Planner Integration
def test_study_planner_integration():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": ["Erosion"],
        "moderate_topics": ["Dilation"],
        "strong_topics": [],
        "average_percentage": 45.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {},
        "equation_performance": {},
    }
    params = engine.build_adaptive_study_plan_params(summary, question="Give me a 5-day study plan", duration_days=5)
    assert params["weak_topics"] == ["Erosion"]
    assert "Erosion" in params["priority_topics"]


# 23. Mock Exam Generator Integration
def test_mock_exam_generator_integration():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": ["Erosion"],
        "moderate_topics": [],
        "strong_topics": [],
        "average_percentage": 40.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {},
        "equation_performance": {},
    }
    params = engine.build_adaptive_mock_exam_params(summary, subject="Computer Vision", module="Module 5")
    assert params["difficulty"] == "easy"
    assert params["marks_per_question"] == 6


# 24. RAG Pipeline Track Performance
def test_rag_pipeline_track_performance():
    pipeline = RAGPipeline()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 5},
        {"question": "Explain dilation.", "maximum_marks": 10, "estimated_marks": 8},
    ]
    res = pipeline.track_student_performance(evaluations=evals)
    assert res["total_attempts"] == 2
    assert res["average_percentage"] == 65.0


# 25. RAG Pipeline Adaptive Recommendations
def test_rag_pipeline_adaptive_recommendations():
    pipeline = RAGPipeline()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 3},
    ]
    res = pipeline.get_adaptive_recommendations(evaluations=evals, subject="Computer Vision", module="Module 5")
    assert "priority_topics" in res
    assert "Erosion" in res["priority_topics"]


# 26. RAG Pipeline Adaptive Mock Exam
def test_rag_pipeline_adaptive_mock_exam():
    pipeline = RAGPipeline()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 3},
    ]
    with patch.object(pipeline.retriever, "retrieve", return_value=[]):
        res = pipeline.generate_adaptive_mock_exam(evaluations=evals, subject="Computer Vision", module="Module 5")
        assert "questions" in res
        assert len(res["questions"]) > 0


# 27. RAG Pipeline Adaptive Study Plan
def test_rag_pipeline_adaptive_study_plan():
    pipeline = RAGPipeline()
    evals = [
        {"question": "Explain erosion.", "maximum_marks": 10, "estimated_marks": 3},
    ]
    with patch.object(pipeline.retriever, "retrieve", return_value=[{"page_content": "Morphological operations include erosion and dilation.", "metadata": {}}]):
        res = pipeline.generate_adaptive_study_plan(evaluations=evals, question="Give me a 5-day study plan", duration_days=5)
        assert res["duration_days"] == 5
        assert len(res["daily_plan"]) > 0


# 28. No Fabricated Topics or Questions
def test_no_fabricated_topics_or_questions():
    engine = AdaptiveLearningEngine()
    summary = {
        "weak_topics": ["Erosion and Dilation"],
        "moderate_topics": [],
        "strong_topics": [],
        "average_percentage": 45.0,
        "repeated_missing_requirements": [],
        "diagram_performance": {},
        "equation_performance": {},
    }
    recs = engine.generate_recommendations(summary)
    for q in recs["recommended_questions"]:
        assert len(q) > 10
        assert any(w in q.lower() for w in ["erosion", "dilation", "canny", "sobel", "filter", "histogram", "otsu", "sift"])


# 29. Security Unauthorized Document
def test_security_unauthorized_document():
    pipeline = RAGPipeline()
    doc_id = UUID("00000000-0000-0000-0000-000000000099")
    user_id = UUID("00000000-0000-0000-0000-000000000002")

    with patch.object(pipeline.retriever, "retrieve", side_effect=PermissionError("Access denied")):
        with pytest.raises(PermissionError):
            pipeline.generate_adaptive_mock_exam(evaluations=[], document_id=doc_id, user_id=user_id)


# 30. Allowed Document IDs
def test_allowed_document_ids():
    pipeline = RAGPipeline()
    allowed = [UUID("00000000-0000-0000-0000-000000000001")]

    with patch.object(pipeline.retriever, "retrieve", return_value=[]):
        res = pipeline.generate_adaptive_mock_exam(evaluations=[], allowed_document_ids=allowed)
        assert res["title"] is not None


# 31. System Textbook Fallback
def test_system_textbook_fallback():
    pipeline = RAGPipeline()
    with patch.object(pipeline.retriever, "retrieve", return_value=[{"page_content": "Morphological erosion...", "metadata": {"source": "system.pdf"}}]):
        res = pipeline.generate_adaptive_mock_exam(evaluations=[], document_id=None)
        assert res["number_of_questions"] > 0


# 32. Backward Compatibility
def test_backward_compatibility():
    pipeline = RAGPipeline()
    assert hasattr(pipeline, "ask")
    assert hasattr(pipeline, "ask_vtu")
    assert hasattr(pipeline, "generate_mock_exam")
    assert hasattr(pipeline, "evaluate_mock_answer")
    assert hasattr(pipeline, "track_student_performance")
    assert hasattr(pipeline, "get_adaptive_recommendations")
    assert hasattr(pipeline, "generate_adaptive_mock_exam")
    assert hasattr(pipeline, "generate_adaptive_study_plan")


# 33. Phase 24 Regression
def test_phase24_regression():
    from app.ai.mock_answer_evaluator import MockAnswerEvaluator
    ev = MockAnswerEvaluator()
    res = ev.evaluate_student_answer(
        question="Explain morphological erosion.",
        maximum_marks=10,
        student_answer="Erosion shrinks binary objects by removing boundary pixels using a structuring element.",
        retrieved_context="Erosion removes boundary pixels.",
    )
    assert 0 <= res["estimated_marks"] <= 10


# 34. Phase 23 Regression
def test_phase23_regression():
    from app.ai.study_planner import StudyPlanner
    planner = StudyPlanner()
    res = planner.generate_study_plan(question="Explain dilation", duration_days=3, covered_topics=["Dilation"], retrieved_context="Dilation expands objects.")
    assert len(res["daily_plan"]) == 3
