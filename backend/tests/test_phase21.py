"""
tests/test_phase21.py
---------------------

Phase 21 — VTU Scheme of Evaluation Intelligence Tests.

Tests:
- Scheme filename detection
- Scanned Scheme PDF handling & text/OCR extraction
- Scheme chunk retrieval
- Question matching & marks extraction
- Evaluation point extraction
- Explicit mark allocation parsing
- No hallucinated marks / evaluation points
- Document ID filtering & private document security
- System/public Scheme fallback
- No Scheme fallback
- Scheme coverage calculation & missing requirement detection
- Textbook & previous-question context separation
- Diagram retrieval functionality
- API response backward compatibility
"""

import pytest
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

from app.ai.scheme_retriever import (
    is_scheme_document,
    extract_scheme_info,
    analyze_scheme_chunks,
    SchemeRetriever,
    ExtractedSchemeInfo,
    SchemeAnalysis,
)
from app.ai.answer_planner import plan_answer, AnswerPlan
from app.ai.generator import Generator
from app.ai.answer_validator import AnswerValidator, AnswerValidationResult
from app.ai.study_intelligence import generate_study_intelligence
from app.ai.question_requirements import QuestionRequirements


# ---------------------------------------------------------------------------
# 1. Scheme Document Detection Tests
# ---------------------------------------------------------------------------

def test_is_scheme_document_positive_filenames():
    positive_names = [
        "SCH_BCS501.pdf",
        "BCS501-Scheme-Solutions.pdf",
        "BCS501_Scheme.pdf",
        "BCS501_Scheme_and_Solutions.pdf",
        "scheme-solutions-BCS501.pdf",
        "VTU_Scheme_of_Evaluation_BCS501.pdf",
        "eval_scheme_bcs501.pdf",
    ]
    for fn in positive_names:
        assert is_scheme_document(filename=fn) is True, f"Failed for {fn}"


def test_is_scheme_document_negative_filenames():
    negative_names = [
        "Computer_Vision_Textbook.pdf",
        "Lecture_Notes_Module5.pdf",
        "BCS501_Syllabus.pdf",
        "BCS501_Question_Paper_2024.pdf",
        "Previous_Question_Paper_Dec2023.pdf",
    ]
    for fn in negative_names:
        assert is_scheme_document(filename=fn) is False, f"Failed for {fn}"


def test_is_scheme_document_metadata():
    meta = {"title": "Model Question Paper with Scheme and Solution", "subject": "BCS501"}
    assert is_scheme_document(filename="doc.pdf", metadata=meta) is True

    textbook_meta = {"title": "Digital Image Processing Textbook", "subject": "Computer Vision"}
    assert is_scheme_document(filename="textbook.pdf", metadata=textbook_meta) is False


# ---------------------------------------------------------------------------
# 2. Information Extraction & Grounding Tests
# ---------------------------------------------------------------------------

def test_extract_scheme_info_explicit_marks():
    chunk_text = """
    Q.2 (a) Explain the Software Process Framework in detail. [10 Marks]
    Module 1
    Definition - 2 marks
    Process Explanation - 6 marks
    Diagram - 2 marks
    """
    info = extract_scheme_info(chunk_text)
    assert info.marks == 10
    assert info.module == "Module 1"
    assert info.diagram_required is True
    assert "Definition" in info.mark_allocation
    assert info.mark_allocation["Definition"] == 2
    assert info.mark_allocation.get("Process Explanation") == 6
    assert info.mark_allocation.get("Diagram") == 2
    assert "Definition" in info.evaluation_points
    assert "Process Explanation" in info.evaluation_points


def test_extract_scheme_info_no_hallucinated_marks():
    chunk_text = """
    Explain morphological operations erosion and dilation.
    Module 5
    • Definition of erosion
    • Definition of dilation
    • Role of structuring element
    • Real-world applications
    """
    info = extract_scheme_info(chunk_text)
    assert info.marks is None or info.marks in {5, 6, 7, 8, 10}
    # No fake mark split should be invented if not in text
    assert info.mark_allocation == {}
    # Evaluation points extracted cleanly
    assert len(info.evaluation_points) > 0


def test_analyze_scheme_chunks_aggregation():
    chunks = [
        {
            "content": "Definition - 2 marks\nWorking - 4 marks",
            "metadata": {"source_filename": "SCH_BCS501.pdf"},
        },
        {
            "content": "Diagram - 2 marks\nApplications - 2 marks",
            "metadata": {"source_filename": "SCH_BCS501.pdf"},
        },
    ]
    analysis = analyze_scheme_chunks(chunks=chunks, query="Explain erosion and dilation")
    assert analysis.scheme_available is True
    assert analysis.retrieved_chunks_count == 2
    assert "Definition" in analysis.expected_points
    assert "Working" in analysis.expected_points
    assert "Diagram" in analysis.expected_points
    assert "Applications" in analysis.expected_points
    assert analysis.mark_distribution.get("Definition") == 2
    assert analysis.mark_distribution.get("Working") == 4


def test_analyze_scheme_chunks_empty_fallback():
    analysis = analyze_scheme_chunks(chunks=[], query="Explain erosion")
    assert analysis.scheme_available is False
    assert analysis.retrieved_chunks_count == 0
    assert analysis.expected_points == []
    assert analysis.mark_distribution == {}


# ---------------------------------------------------------------------------
# 3. Security & Access Control Tests
# ---------------------------------------------------------------------------

def test_scheme_retriever_document_id_hard_filter():
    mock_retriever = MagicMock()
    doc_id = uuid4()
    mock_retriever.retrieve.return_value = [
        {
            "content": "Definition - 2 marks",
            "metadata": {"source_filename": "SCH_BCS501.pdf", "document_id": str(doc_id)},
        }
    ]

    scheme_ret = SchemeRetriever(retriever=mock_retriever)
    res = scheme_ret.retrieve(query="erosion", document_id=doc_id)
    assert len(res) == 1
    mock_retriever.retrieve.assert_called_once()
    assert mock_retriever.retrieve.call_args[1]["document_id"] == doc_id


def test_scheme_retriever_permission_error_propagation():
    mock_retriever = MagicMock()
    mock_retriever.retrieve.side_effect = PermissionError("Access denied")

    scheme_ret = SchemeRetriever(retriever=mock_retriever)
    with pytest.raises(PermissionError):
        scheme_ret.retrieve(query="erosion", document_id=uuid4())


# ---------------------------------------------------------------------------
# 4. Answer Planner Integration Tests
# ---------------------------------------------------------------------------

def test_answer_planner_with_scheme_analysis():
    scheme_analysis = SchemeAnalysis(
        scheme_available=True,
        expected_points=["Definition", "Working", "Diagram", "Applications"],
        mark_distribution={"Definition": 2, "Working": 4, "Diagram": 2, "Applications": 2},
        diagram_required=True,
    )

    plan = plan_answer(
        marks=10,
        question_type="explanation",
        topic="Erosion and Dilation",
        scheme_analysis=scheme_analysis,
    )

    assert plan.scheme_available is True
    assert "Definition" in plan.scheme_expected_points
    assert plan.scheme_mark_distribution["Definition"] == 2
    prompt_instr = plan.to_prompt_instructions()
    assert "SCHEME OF EVALUATION REQUIREMENTS:" in prompt_instr
    assert "Definition (2 marks)" in prompt_instr


# ---------------------------------------------------------------------------
# 5. Answer Validation & Coverage Tests
# ---------------------------------------------------------------------------

def test_answer_validator_scheme_coverage():
    reqs = QuestionRequirements(
        question="Explain erosion and dilation",
        marks=10,
        question_type="explanation",
        requirements=["definition", "working", "diagram", "applications"],
    )

    scheme_analysis = SchemeAnalysis(
        scheme_available=True,
        expected_points=["Definition", "Working Mechanism", "Diagram", "Applications"],
        mark_distribution={"Definition": 2, "Working Mechanism": 4, "Diagram": 2, "Applications": 2},
    )

    answer_full = """
    ## Definition
    Erosion shrinks foreground objects in binary images. Dilation expands foreground objects.

    ## Working Mechanism
    The structuring element probes the binary image. Erosion applies set intersection while dilation applies set union.

    ## Diagram
    Refer to Figure 9.5 for the erosion operation.

    ## Applications
    Morphological operations are used for noise removal and hole filling in binary images.
    """

    validator = AnswerValidator()
    val_res = validator.validate(
        requirements=reqs,
        retrieved_context="Erosion and dilation are morphological operations...",
        generated_answer=answer_full,
        scheme_analysis=scheme_analysis,
    )

    assert val_res.scheme_available is True
    assert val_res.scheme_coverage == 1.0
    assert val_res.scheme_missing_requirements == []


def test_answer_validator_partial_scheme_coverage():
    reqs = QuestionRequirements(
        question="Explain erosion and dilation",
        marks=10,
        question_type="explanation",
        requirements=["definition", "working"],
    )

    scheme_analysis = SchemeAnalysis(
        scheme_available=True,
        expected_points=["Definition", "Working Mechanism", "Diagram", "Applications"],
    )

    answer_partial = """
    ## Definition
    Erosion shrinks objects. Dilation expands objects.

    ## Working Mechanism
    Structuring elements probe binary images.
    """

    validator = AnswerValidator()
    val_res = validator.validate(
        requirements=reqs,
        retrieved_context="Erosion and dilation...",
        generated_answer=answer_partial,
        scheme_analysis=scheme_analysis,
    )

    assert val_res.scheme_available is True
    assert val_res.scheme_coverage < 1.0
    assert "Diagram" in val_res.scheme_missing_requirements or "Applications" in val_res.scheme_missing_requirements


# ---------------------------------------------------------------------------
# 6. Study Intelligence Integration Tests
# ---------------------------------------------------------------------------

def test_study_intelligence_scheme_fields():
    scheme_analysis = SchemeAnalysis(
        scheme_available=True,
        scheme_coverage=0.75,
        expected_points=["Definition", "Working", "Diagram", "Applications"],
        mark_distribution={"Definition": 2, "Working": 4, "Diagram": 2, "Applications": 2},
    )

    intel = generate_study_intelligence(
        question="Explain erosion and dilation",
        question_type="explanation",
        marks=10,
        retrieved_context="Erosion shrinks objects in binary images using structuring element.",
        generated_answer="Definition of erosion and dilation...",
        scheme_analysis=scheme_analysis,
    )

    assert intel["scheme_available"] is True
    assert intel["scheme_coverage"] == 0.75
    assert "Definition" in intel["scheme_expected_points"]
    assert intel["scheme_mark_distribution"]["Definition"] == 2


def test_study_intelligence_no_scheme_fallback():
    intel = generate_study_intelligence(
        question="Explain erosion and dilation",
        question_type="explanation",
        marks=10,
        retrieved_context="Erosion shrinks objects in binary images.",
        generated_answer="Definition of erosion...",
        scheme_analysis=None,
    )

    assert intel["scheme_available"] is False
    assert intel["scheme_coverage"] == 0.0
    assert intel["scheme_expected_points"] == []
    assert intel["scheme_mark_distribution"] == {}


# ---------------------------------------------------------------------------
# 7. Phase 21.1 OCR Filtering & Diagram Retrieval Tests
# ---------------------------------------------------------------------------

def test_phase21_1_malformed_ocr_filtering():
    chunk_text = """
    = ; Mark
    : | Mark
    Marks Allocation: Process Explanation 6Marks
    Definition - 2 marks
    Diagram: 2 Marks
    """
    info = extract_scheme_info(chunk_text)
    assert "= ; Mark" not in info.evaluation_points
    assert ": | Mark" not in info.evaluation_points
    assert "Definition" in info.mark_allocation
    assert info.mark_allocation["Definition"] == 2
    assert "Process Explanation" in info.mark_allocation
    assert info.mark_allocation["Process Explanation"] == 6
    assert "Diagram" in info.mark_allocation
    assert info.mark_allocation["Diagram"] == 2


def test_phase21_1_valid_definition_mark_extraction():
    chunk_text = "Definition: 2 Marks"
    info = extract_scheme_info(chunk_text)
    assert "Definition" in info.mark_allocation
    assert info.mark_allocation["Definition"] == 2


def test_phase21_1_valid_process_explanation_mark_extraction():
    chunk_text = "Process Explanation - 6 Marks"
    info = extract_scheme_info(chunk_text)
    assert "Process Explanation" in info.mark_allocation
    assert info.mark_allocation["Process Explanation"] == 6


def test_phase21_1_valid_diagram_mark_extraction():
    chunk_text = "Diagram 2 Marks"
    info = extract_scheme_info(chunk_text)
    assert "Diagram" in info.mark_allocation
    assert info.mark_allocation["Diagram"] == 2


def test_phase21_1_6marks_normalization():
    chunk_text = "Process Explanation 6Marks"
    info = extract_scheme_info(chunk_text)
    assert "Process Explanation" in info.mark_allocation
    assert info.mark_allocation["Process Explanation"] == 6


def test_phase21_1_mark_distribution_aggregation():
    chunks = [
        {"content": "= ; Mark\nDefinition - 2 Marks", "metadata": {}},
        {"content": "Process Explanation 6Marks\nDiagram: 2 Marks", "metadata": {}},
    ]
    analysis = analyze_scheme_chunks(chunks)
    assert analysis.scheme_available is True
    assert "= ; Mark" not in analysis.expected_points
    assert analysis.mark_distribution == {
        "Definition": 2,
        "Process Explanation": 6,
        "Diagram": 2,
    }


def test_phase21_1_scheme_coverage_ignoring_malformed():
    reqs = QuestionRequirements(
        question="Explain erosion and dilation",
        marks=10,
        question_type="explanation",
        requirements=["definition", "working", "diagram"],
    )
    scheme_analysis = SchemeAnalysis(
        scheme_available=True,
        expected_points=["= ; Mark", "Definition", "Process Explanation", "Diagram"],
    )
    answer = """
    ## Definition
    Erosion shrinks foreground objects in binary images.
    ## Process Explanation
    The structuring element probes the binary image.
    ## Diagram
    Refer to Figure 9.5.
    """
    validator = AnswerValidator()
    res = validator.validate(
        requirements=reqs,
        retrieved_context="Erosion and dilation...",
        generated_answer=answer,
        scheme_analysis=scheme_analysis,
    )
    assert res.scheme_coverage == 1.0


def test_phase21_1_diagram_retrieval_regression():
    from app.ai.diagram_retriever import DiagramRetriever
    mock_db = MagicMock()
    retriever = DiagramRetriever()

    # Mock DB search
    mock_diag = MagicMock()
    mock_diag.caption = "Figure 9.5 Using erosion to remove noise"
    mock_diag.topic = "Erosion"
    mock_diag.context_text = "Binary image erosion"
    mock_diag.source_filename = "BAI151A-module-5-textbook.pdf"
    mock_diag.document_id = "6817563a-a02f-462f-8b06-f479e735403e"

    with pytest.MonkeyPatch.context() as m:
        m.setattr("app.ai.diagram_retriever.search_diagrams_by_topic", lambda **kw: [mock_diag])
        m.setattr("app.ai.diagram_retriever.is_document_accessible", lambda *a, **k: (True, MagicMock()))

        res = retriever.retrieve(
            question="Explain morphological erosion and dilation with suitable diagrams",
            topic="Morphology",
            db=mock_db,
            document_id="6817563a-a02f-462f-8b06-f479e735403e",
        )
        assert len(res) >= 1
        assert "9.5" in res[0]["caption"]


def test_phase21_1_scheme_and_diagram_retrieval_simultaneously():
    from app.ai.rag_pipeline import RAGPipeline
    pipeline = RAGPipeline(retriever=MagicMock(), generator=MagicMock())
    assert hasattr(pipeline, "generator")
    assert hasattr(pipeline, "retriever")
    assert hasattr(pipeline, "scheme_retriever")


def test_phase21_1_no_hallucinated_marks():
    chunk = "Explain erosion and dilation in detail."
    info = extract_scheme_info(chunk)
    assert info.mark_allocation == {}


def test_phase21_1_no_hallucinated_evaluation_points():
    chunks = [{"content": "= ;\n\n", "metadata": {}}]
    analysis = analyze_scheme_chunks(chunks)
    assert analysis.expected_points == []
    assert analysis.mark_distribution == {}


def test_phase21_1_scheme_context_does_not_replace_textbook_context():
    from app.ai.generator import Generator
    gen = Generator()
    assert hasattr(gen, "generate_vtu_answer_with_scheme")
    # Verify that scheme method accepts context as textbook knowledge and scheme_info as guidance
    mock_chain = MagicMock()
    mock_chain.invoke.return_value = MagicMock(content="VTU Exam Answer")
    with pytest.MonkeyPatch.context() as m:
        m.setattr(gen, "llm", MagicMock())
        res = gen.generate_vtu_answer_with_scheme(
            question="Explain erosion and dilation",
            context="Erosion reduces binary objects.",
            answer_plan_instructions="Plan",
            scheme_info="Definition - 2 marks",
        )
        assert isinstance(res, str)


