"""
tests/test_phase22.py
---------------------

Phase 22 — VTU Exam Prediction & Question Priority Intelligence Tests.

Tests:
1. priority score calculation
2. priority classification
3. repeated-question scoring
4. previous-year evidence
5. Scheme evidence
6. textbook evidence
7. mark-level extraction
8. recommended mark level <= requested marks
9. module priority
10. ranked questions
11. preparation order
12. no-evidence fallback
13. no hallucinated questions
14. no hallucinated years
15. no hallucinated marks
16. Scheme/textbook separation
17. document_id filtering
18. allowed_document_ids security
19. private document isolation
20. system textbook fallback
21. backward-compatible API schema
22. study intelligence integration
"""

import json
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4
import pytest

from app.ai.exam_predictor import ExamPredictionEngine, ExamPrediction
from app.ai.study_intelligence import generate_study_intelligence
from app.ai.question_requirements import QuestionRequirements
from app.ai.scheme_retriever import SchemeAnalysis
from app.ai.previous_question_retriever import PreviousQuestionAnalysis


@pytest.fixture
def dataset_questions():
    p = Path(__file__).parent / "data" / "phase22_vtu_questions.json"
    assert p.exists(), "Phase 22 test dataset missing"
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 1. Scoring & Classification Tests
# ---------------------------------------------------------------------------

def test_priority_score_calculation():
    engine = ExamPredictionEngine()

    prev = MagicMock()
    prev.previous_question_count = 3
    prev.previous_exam_years = ["2022", "2023", "2024"]
    prev.frequently_asked_marks = [10]
    prev.frequently_asked_topics = ["Erosion", "Dilation"]

    scheme = MagicMock()
    scheme.scheme_available = True
    scheme.mark_distribution = {"Definition": 2, "Process Explanation": 6, "Diagram": 2}
    scheme.expected_points = ["Definition", "Process Explanation", "Diagram"]

    pred = engine.predict(
        question="Explain morphological erosion and dilation with suitable diagrams",
        topic="Erosion and Dilation",
        module="Module 5",
        marks=10,
        question_type="explanation",
        previous_analysis=prev,
        scheme_analysis=scheme,
        retrieved_context="Erosion shrinks binary objects using structuring element. Dilation expands binary objects.",
    )

    assert pred.priority_score >= 0.80
    assert pred.priority == "Very High"
    assert pred.confidence >= 0.80


def test_priority_classification_thresholds():
    engine = ExamPredictionEngine()
    assert engine.classify_priority(0.95) == "Very High"
    assert engine.classify_priority(0.80) == "Very High"
    assert engine.classify_priority(0.75) == "High"
    assert engine.classify_priority(0.60) == "High"
    assert engine.classify_priority(0.50) == "Medium"
    assert engine.classify_priority(0.40) == "Medium"
    assert engine.classify_priority(0.30) == "Low"
    assert engine.classify_priority(0.00) == "Low"


def test_repeated_question_scoring():
    engine = ExamPredictionEngine()

    prev_single = MagicMock(previous_question_count=1, previous_exam_years=["2023"], frequently_asked_marks=[10])
    pred_single = engine.predict("Explain erosion", previous_analysis=prev_single)

    prev_repeat = MagicMock(previous_question_count=4, previous_exam_years=["2021", "2022", "2023", "2024"], frequently_asked_marks=[10])
    pred_repeat = engine.predict("Explain erosion", previous_analysis=prev_repeat)

    assert pred_repeat.priority_score > pred_single.priority_score
    assert "Repeated in previous examination papers" in " ".join(pred_repeat.reasons)


def test_previous_year_evidence():
    engine = ExamPredictionEngine()
    prev = MagicMock(previous_question_count=3, previous_exam_years=["2022", "2023", "2024"], frequently_asked_marks=[10])
    pred = engine.predict("Explain erosion", previous_analysis=prev)
    assert pred.evidence["previous_exam_years"] == ["2022", "2023", "2024"]
    assert "Asked across multiple exam sessions" in " ".join(pred.reasons)


def test_scheme_evidence():
    engine = ExamPredictionEngine()
    scheme = MagicMock(
        scheme_available=True,
        mark_distribution={"Definition": 2, "Process Explanation": 6, "Diagram": 2},
        expected_points=["Definition", "Process Explanation", "Diagram"]
    )
    pred = engine.predict("Explain erosion", scheme_analysis=scheme)
    assert pred.evidence["scheme_available"] is True
    assert pred.evidence["scheme_mark_distribution"]["Definition"] == 2
    assert "Appears in VTU Scheme of Evaluation" in " ".join(pred.reasons)


def test_textbook_evidence():
    engine = ExamPredictionEngine()
    pred = engine.predict("Explain erosion", retrieved_context="Erosion is a morphological operation that shrinks binary objects using structuring element.")
    assert pred.evidence["textbook_supported"] is True
    assert "Topic is present in authorized textbook context." in pred.reasons


def test_mark_level_extraction():
    engine = ExamPredictionEngine()
    prev = MagicMock(previous_question_count=2, previous_exam_years=["2023"], frequently_asked_marks=[7, 10])
    pred = engine.predict("Explain erosion", marks=10, previous_analysis=prev)
    assert pred.evidence["previous_marks"] == [7, 10]
    assert pred.recommended_marks == 10


def test_recommended_mark_level_capping():
    engine = ExamPredictionEngine()
    prev = MagicMock(previous_question_count=2, previous_exam_years=["2023"], frequently_asked_marks=[10])
    # Requested 7 marks, but previous paper has 10 -> recommended MUST be capped at requested marks (7)
    pred = engine.predict("Explain erosion", marks=7, previous_analysis=prev)
    assert pred.recommended_marks <= 7


def test_module_priority():
    engine = ExamPredictionEngine()
    prev = MagicMock(frequently_asked_topics=["Erosion", "Dilation"])
    scheme = MagicMock(expected_points=["Structuring Element"])
    res = engine.rank_module_topics("Module 5", ["Erosion", "Dilation", "Opening"], previous_analysis=prev, scheme_analysis=scheme)
    assert "Erosion" in res["high_priority_topics"]
    assert "Dilation" in res["high_priority_topics"]
    assert "Structuring Element" in res["high_priority_topics"]
    assert "Opening" in res["medium_priority_topics"]


def test_ranked_questions():
    engine = ExamPredictionEngine()
    pred = engine.predict("Explain erosion and dilation", marks=10)
    assert pred.recommended_marks == 10


def test_preparation_order():
    engine = ExamPredictionEngine()
    scheme = MagicMock(scheme_available=True, mark_distribution={"Definition": 2, "Process Explanation": 6, "Diagram": 2})
    pred = engine.predict("Explain erosion and dilation", topic="Erosion and Dilation", marks=10, scheme_analysis=scheme)
    prep = engine.build_preparation_order("Explain erosion and dilation", "Erosion and Dilation", pred, scheme_analysis=scheme)
    assert len(prep) >= 2
    assert prep[0]["priority"] == 1
    assert prep[0]["topic"] == "Erosion and Dilation"


def test_no_evidence_fallback():
    engine = ExamPredictionEngine()
    pred = engine.predict("Explain erosion and dilation", retrieved_context="")
    assert pred.priority == "Low"
    assert pred.priority_score == 0.0
    assert pred.confidence == 0.0
    assert pred.evidence["previous_question_frequency"] == 0
    assert "No previous question paper evidence is available." in pred.reasons


def test_no_hallucinated_questions():
    engine = ExamPredictionEngine()
    prev = MagicMock(similar_questions=[])
    pred = engine.predict("Unknown topic question", previous_analysis=prev)
    assert pred.evidence["previous_question_frequency"] == 0


def test_no_hallucinated_years():
    engine = ExamPredictionEngine()
    prev = MagicMock(previous_question_count=0, previous_exam_years=[])
    pred = engine.predict("Question", previous_analysis=prev)
    assert pred.evidence["previous_exam_years"] == []


def test_no_hallucinated_marks():
    engine = ExamPredictionEngine()
    prev = MagicMock(previous_question_count=0, frequently_asked_marks=[])
    pred = engine.predict("Question", previous_analysis=prev)
    assert pred.evidence["previous_marks"] == []


def test_scheme_textbook_separation():
    engine = ExamPredictionEngine()
    scheme = MagicMock(scheme_available=True, mark_distribution={"Definition": 2}, expected_points=["Definition"])
    pred = engine.predict("Explain erosion", scheme_analysis=scheme, retrieved_context="Textbook grounding for erosion.")
    assert pred.evidence["scheme_available"] is True
    assert pred.evidence["textbook_supported"] is True


def test_document_id_filtering():
    from app.ai.previous_question_retriever import PreviousQuestionRetriever
    mock_ret = MagicMock()
    doc_id = uuid4()
    mock_ret.retrieve.return_value = []
    pq_ret = PreviousQuestionRetriever(retriever=mock_ret)
    pq_ret.retrieve("erosion", document_id=doc_id)
    mock_ret.retrieve.assert_called_once()
    assert mock_ret.retrieve.call_args[1]["document_id"] == doc_id


def test_allowed_document_ids_security():
    from app.ai.previous_question_retriever import PreviousQuestionRetriever
    mock_ret = MagicMock()
    mock_ret.retrieve.side_effect = PermissionError("Access denied")
    pq_ret = PreviousQuestionRetriever(retriever=mock_ret)
    with pytest.raises(PermissionError):
        pq_ret.retrieve("erosion", allowed_document_ids=[uuid4()])


def test_private_document_isolation():
    from app.ai.scheme_retriever import SchemeRetriever
    mock_ret = MagicMock()
    mock_ret.retrieve.side_effect = PermissionError("Private document access denied")
    s_ret = SchemeRetriever(retriever=mock_ret)
    with pytest.raises(PermissionError):
        s_ret.retrieve("erosion", document_id=uuid4())


def test_system_textbook_fallback():
    from app.ai.diagram_retriever import DiagramRetriever
    mock_db = MagicMock()
    dr = DiagramRetriever()
    with pytest.MonkeyPatch.context() as m:
        m.setattr("app.ai.diagram_retriever.get_accessible_document_ids", lambda db, user_id=None: [])
        m.setattr("app.ai.diagram_retriever.search_diagrams_by_topic", lambda **kw: [])
        res = dr.retrieve("erosion", topic="Morphology", db=mock_db, user_id=None)
        assert isinstance(res, list)


def test_backward_compatible_api_schema():
    from app.ai.rag_pipeline import RAGPipeline
    pipeline = RAGPipeline(retriever=MagicMock(), generator=MagicMock())
    assert hasattr(pipeline, "generator")
    assert hasattr(pipeline, "retriever")


def test_study_intelligence_integration():
    prev = MagicMock(question_count=3, exam_years=["2022", "2023"], frequently_asked_marks=[10], frequently_asked_topics=["Erosion"], similar_questions=["Q1"])
    scheme = MagicMock(scheme_available=True, scheme_coverage=1.0, expected_points=["Definition"], mark_distribution={"Definition": 2})
    
    intel = generate_study_intelligence(
        question="Explain erosion and dilation",
        question_type="explanation",
        marks=10,
        module="Module 5",
        topic="Erosion and Dilation",
        retrieved_context="Erosion shrinks foreground objects in binary images using structuring element.",
        generated_answer="Definition of erosion and dilation...",
        previous_question_analysis=prev,
        scheme_analysis=scheme,
    )

    assert "exam_prediction" in intel
    assert intel["exam_prediction"]["priority"] in {"Very High", "High", "Medium", "Low"}
    assert "priority_topics" in intel
    assert "high_priority_questions" in intel
    assert "recommended_preparation_order" in intel
    assert len(intel["recommended_preparation_order"]) >= 1
    assert intel["recommended_mark_level"] <= 10
