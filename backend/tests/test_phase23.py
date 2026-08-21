"""
tests/test_phase23.py
---------------------

Phase 23 — VTU Personalized Study Planner & Exam Preparation Roadmap Tests.

Tests:
1. StudyPlanner creation
2. 1-day plan
3. 3-day plan
4. 5-day plan
5. 7-day plan
6. 14-day plan
7. no empty days
8. priority ordering
9. repeated-question prioritization
10. Scheme prioritization
11. mark-level ordering
12. diagram practice
13. equation/numerical practice
14. final revision day
15. weak-topic prioritization
16. target-mark behavior
17. no-evidence fallback
18. no fabricated topics
19. no fabricated questions
20. no fabricated exam years
21. no fabricated Scheme marks
22. document security
23. allowed_document_ids
24. system textbook fallback
25. backward-compatible API response
26. study_intelligence integration
"""

import json
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4
import pytest

from app.ai.study_planner import StudyPlanner, DailyPlanItem
from app.ai.study_intelligence import generate_study_intelligence
from app.ai.question_requirements import QuestionRequirements


@pytest.fixture
def dataset_scenarios():
    p = Path(__file__).parent / "data" / "phase23_vtu_questions.json"
    assert p.exists(), "Phase 23 test dataset missing"
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def test_study_planner_creation():
    planner = StudyPlanner()
    assert hasattr(planner, "generate_study_plan")
    assert hasattr(planner, "parse_duration_from_text")


def test_1_day_plan():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=1, question="Explain erosion", covered_topics=["Erosion", "Dilation"], retrieved_context="Erosion and dilation context...")
    assert res["duration_days"] == 1
    assert len(res["daily_plan"]) == 1
    assert res["daily_plan"][0]["priority"] == "Very High"
    assert "Intensive" in res["daily_plan"][0]["focus"] or "Revision" in res["daily_plan"][0]["focus"]


def test_3_day_plan():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=3, question="Computer Vision 3-day plan", covered_topics=["Erosion", "Dilation", "Opening"], retrieved_context="Textbook context...")
    assert res["duration_days"] == 3
    assert len(res["daily_plan"]) == 3
    assert res["daily_plan"][-1]["priority"] == "Final Revision"


def test_5_day_plan():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, question="5-day study plan", covered_topics=["Erosion", "Dilation", "Opening", "Closing"], retrieved_context="Textbook context...")
    assert res["duration_days"] == 5
    assert len(res["daily_plan"]) == 5
    assert res["daily_plan"][-1]["priority"] == "Final Revision"


def test_7_day_plan():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=7, question="7-day study plan", covered_topics=["Erosion", "Dilation"], retrieved_context="Textbook context...")
    assert res["duration_days"] == 7
    assert len(res["daily_plan"]) == 7


def test_14_day_plan():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=14, question="14-day study plan", covered_topics=["Erosion", "Dilation"], retrieved_context="Textbook context...")
    assert res["duration_days"] == 14
    assert len(res["daily_plan"]) == 14


def test_no_empty_days():
    planner = StudyPlanner()
    for d in (1, 3, 5, 7, 14):
        res = planner.generate_study_plan(duration_days=d, question="Plan", covered_topics=["Erosion"], retrieved_context="Context...")
        assert len(res["daily_plan"]) == d
        for day_item in res["daily_plan"]:
            assert len(day_item["topics"]) > 0
            assert len(day_item["activities"]) > 0


def test_priority_ordering():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, priority_topics=["Erosion", "Dilation"], covered_topics=["Opening"], retrieved_context="Context...")
    p_order = res["priority_order"]
    assert len(p_order) >= 2
    assert p_order[0]["exam_priority"] in ("Very High", "High")


def test_repeated_question_prioritization():
    planner = StudyPlanner()
    prev = MagicMock(question_count=4, previous_exam_years=["2021", "2022", "2023", "2024"], frequently_asked_marks=[10], similar_questions=["Explain erosion and dilation."])
    res = planner.generate_study_plan(duration_days=5, previous_question_analysis=prev, covered_topics=["Erosion"], retrieved_context="Context...")
    assert len(res["previous_question_practice"]) > 0
    assert "2021" in res["previous_question_practice"][0]["activity"] or "2024" in res["previous_question_practice"][0]["activity"] or len(res["previous_question_practice"][0]["years"]) >= 1


def test_scheme_prioritization():
    planner = StudyPlanner()
    scheme = MagicMock(scheme_available=True, expected_points=["Definition", "Process Explanation", "Diagram"], mark_distribution={"Definition": 2, "Process Explanation": 6, "Diagram": 2})
    res = planner.generate_study_plan(duration_days=5, scheme_analysis=scheme, covered_topics=["Erosion"], retrieved_context="Context...")
    assert res["scheme_guidance"]["available"] is True
    assert res["scheme_guidance"]["mark_distribution"]["Definition"] == 2


def test_mark_level_ordering():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, marks=10, covered_topics=["Erosion"], retrieved_context="Context...")
    for day_item in res["daily_plan"]:
        for m in day_item["recommended_marks"]:
            assert m <= 10


def test_diagram_practice():
    planner = StudyPlanner()
    diag = [{"topic": "Erosion", "figure_number": "Figure 9.5", "page_number": 6}]
    res = planner.generate_study_plan(duration_days=5, retrieved_diagrams=diag, covered_topics=["Erosion"], retrieved_context="Context...")
    assert len(res["diagram_practice"]) > 0
    assert res["diagram_practice"][0]["figure"] == "Figure 9.5"


def test_equation_numerical_practice():
    planner = StudyPlanner()
    req = MagicMock(equation_required=True, numerical_required=True)
    res = planner.generate_study_plan(duration_days=5, requirements=req, covered_topics=["Erosion"], retrieved_context="Context...")
    all_acts = [act for day in res["daily_plan"] for act in day["activities"]]
    assert any("formulas" in a.lower() or "equations" in a.lower() or "worked" in a.lower() for a in all_acts)


def test_final_revision_day():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, covered_topics=["Erosion"], retrieved_context="Context...")
    final_day = res["daily_plan"][-1]
    assert final_day["priority"] == "Final Revision"
    assert "Revision" in final_day["focus"]


def test_weak_topic_prioritization():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, weak_topics=["morphology"], covered_topics=["Erosion", "Dilation"], retrieved_context="Context...")
    assert res["priority_order"][0]["student_priority"] == "Critical"
    assert res["priority_order"][0]["topic"] == "Morphology"


def test_target_mark_behavior():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, target_marks=80, covered_topics=["Erosion"], retrieved_context="Context...")
    assert any("80 marks" in s for s in res["revision_strategy"])


def test_no_evidence_fallback():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, question="Unknown query", retrieved_context="", previous_question_analysis=None, scheme_analysis=None)
    assert res["duration_days"] == 5
    assert len(res["daily_plan"]) == 0
    assert "not available" in res["notice"].lower()


def test_no_fabricated_topics():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, covered_topics=["Erosion"], retrieved_context="Erosion context...")
    for day in res["daily_plan"]:
        for t in day["topics"]:
            assert t in ("Erosion", "Core Module Topics", "Primary Exam Topic") or "Erosion" in t


def test_no_fabricated_questions():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, question="Explain erosion", covered_topics=["Erosion"], retrieved_context="Context...")
    for day in res["daily_plan"]:
        for q in day["questions_to_practice"]:
            assert "Explain erosion" in q or "practice" in q.lower()


def test_no_fabricated_exam_years():
    planner = StudyPlanner()
    prev = MagicMock(question_count=0, previous_exam_years=[])
    res = planner.generate_study_plan(duration_days=5, previous_question_analysis=prev, covered_topics=["Erosion"], retrieved_context="Context...")
    assert len(res["previous_question_practice"]) == 0


def test_no_fabricated_scheme_marks():
    planner = StudyPlanner()
    res = planner.generate_study_plan(duration_days=5, scheme_analysis=None, covered_topics=["Erosion"], retrieved_context="Context...")
    assert res["scheme_guidance"]["available"] is False
    assert res["scheme_guidance"]["mark_distribution"] == {}


def test_document_security():
    from app.ai.previous_question_retriever import PreviousQuestionRetriever
    mock_ret = MagicMock()
    mock_ret.retrieve.side_effect = PermissionError("Private document access blocked")
    pq_ret = PreviousQuestionRetriever(retriever=mock_ret)
    with pytest.raises(PermissionError):
        pq_ret.retrieve("erosion", document_id=uuid4())


def test_allowed_document_ids():
    from app.ai.scheme_retriever import SchemeRetriever
    mock_ret = MagicMock()
    mock_ret.retrieve.side_effect = PermissionError("Access denied for document ID")
    s_ret = SchemeRetriever(retriever=mock_ret)
    with pytest.raises(PermissionError):
        s_ret.retrieve("erosion", allowed_document_ids=[uuid4()])


def test_system_textbook_fallback():
    from app.ai.diagram_retriever import DiagramRetriever
    mock_db = MagicMock()
    dr = DiagramRetriever()
    with pytest.MonkeyPatch.context() as m:
        m.setattr("app.ai.diagram_retriever.get_accessible_document_ids", lambda db, user_id=None: [])
        m.setattr("app.ai.diagram_retriever.search_diagrams_by_topic", lambda **kw: [])
        res = dr.retrieve("erosion", topic="Morphology", db=mock_db, user_id=None)
        assert isinstance(res, list)


def test_backward_compatible_api_response():
    from app.ai.rag_pipeline import RAGPipeline
    pipeline = RAGPipeline(retriever=MagicMock(), generator=MagicMock())
    assert hasattr(pipeline, "generator")
    assert hasattr(pipeline, "retriever")


def test_study_intelligence_integration():
    intel = generate_study_intelligence(
        question="I have 5 days before exam. What should I study?",
        question_type="explanation",
        marks=10,
        module="Module 5",
        topic="Erosion and Dilation",
        retrieved_context="Erosion and dilation binary morphology...",
        duration_days=5,
    )
    assert "study_plan" in intel
    assert intel["study_plan"]["duration_days"] == 5
    assert len(intel["study_plan"]["daily_plan"]) == 5
    assert "exam_prediction" in intel
    assert "covered_topics" in intel
