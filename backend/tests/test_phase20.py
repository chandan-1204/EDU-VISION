"""
tests/test_phase20.py
---------------------

Phase 20 — VTU Previous Question Paper Intelligence Tests.

Tests:
  - Document type detection (question paper vs textbook)
  - Question info extraction (marks, module, year, question number)
  - Similarity detection between questions
  - Frequency analysis (topics, marks, years)
  - PreviousQuestionRetriever security (RBAC, private docs, public docs)
  - analyze_previous_questions() grounding (no hallucination)
  - Study intelligence previous_* fields
  - RAG pipeline backward compatibility
  - API response schema compatibility
  - Fallback when no question papers found
"""

import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.ai.previous_question_retriever import (
    PreviousQuestionAnalysis,
    PreviousQuestionRetriever,
    analyze_previous_questions,
    extract_question_info,
    is_question_paper_document,
)
from app.ai.study_intelligence import generate_study_intelligence
from app.ai.rag_pipeline import RAGPipeline


# ---------------------------------------------------------------------------
# Test: Document Type Detection
# ---------------------------------------------------------------------------

class TestPhase20DocumentDetection(unittest.TestCase):
    """Tests for is_question_paper_document() — question paper vs textbook detection."""

    def test_question_paper_detected_by_filename(self) -> None:
        """1. Files with 'question-paper' in name are detected as question papers."""
        self.assertTrue(is_question_paper_document("VTU-question-paper-2024.pdf"))
        self.assertTrue(is_question_paper_document("previous_question_module5.pdf"))
        self.assertTrue(is_question_paper_document("previous-year-cv.pdf"))
        self.assertTrue(is_question_paper_document("SEE-question-2023.pdf"))
        self.assertTrue(is_question_paper_document("exam-paper-jan2024.pdf"))
        self.assertTrue(is_question_paper_document("question_bank_cv.pdf"))

    def test_textbook_not_misclassified(self) -> None:
        """2. Textbook filenames are NOT classified as question papers."""
        self.assertFalse(is_question_paper_document("BAI151A-module-5-textbook.pdf"))
        self.assertFalse(is_question_paper_document("lecture_notes_module3.pdf"))
        self.assertFalse(is_question_paper_document("study_material_cv.pdf"))
        self.assertFalse(is_question_paper_document("syllabus_2024.pdf"))

    def test_metadata_based_detection(self) -> None:
        """3. Detection using metadata title/subject fields."""
        self.assertTrue(is_question_paper_document(
            filename="cv2024.pdf",
            metadata={"title": "VTU Question Paper 2024", "subject": "Computer Vision"}
        ))

    def test_generic_pdf_not_classified(self) -> None:
        """4. Generic filenames are not falsely detected."""
        self.assertFalse(is_question_paper_document("upload123.pdf"))
        self.assertFalse(is_question_paper_document("document.pdf"))
        self.assertFalse(is_question_paper_document("notes.pdf"))


# ---------------------------------------------------------------------------
# Test: Question Info Extraction
# ---------------------------------------------------------------------------

class TestPhase20QuestionInfoExtraction(unittest.TestCase):
    """Tests for extract_question_info() — marks, module, year extraction."""

    def test_marks_extraction(self) -> None:
        """5. Extract marks from question paper text."""
        chunk = "Explain morphological erosion and dilation. (10 Marks)"
        info = extract_question_info(chunk)
        self.assertEqual(info.marks, 10)

    def test_module_extraction(self) -> None:
        """6. Extract module number from question paper text."""
        chunk = "Module 5: Morphological Operations\n1. Explain erosion. (5 Marks)"
        info = extract_question_info(chunk)
        self.assertEqual(info.module, "Module 5")

    def test_year_extraction(self) -> None:
        """7. Extract exam year from question paper text."""
        chunk = "VTU SEE Examination January 2024\n1. Explain erosion. (10 Marks)"
        info = extract_question_info(chunk)
        self.assertEqual(info.exam_year, "2024")

    def test_no_invented_values(self) -> None:
        """8. Fields absent in text remain None — no invented values."""
        chunk = "Explain the concept of erosion in image processing."
        info = extract_question_info(chunk)
        self.assertIsNone(info.marks)
        self.assertIsNone(info.module)
        self.assertIsNone(info.exam_year)


# ---------------------------------------------------------------------------
# Test: Frequency Analysis
# ---------------------------------------------------------------------------

class TestPhase20FrequencyAnalysis(unittest.TestCase):
    """Tests for analyze_previous_questions() — frequency and similarity analysis."""

    def test_question_count(self) -> None:
        """9. Question count equals number of non-empty chunks retrieved."""
        chunks = [
            {"content": "1. Explain erosion. (10 Marks)", "metadata": {}},
            {"content": "2. Differentiate erosion and dilation. (7 Marks)", "metadata": {}},
            {"content": "3. Explain structuring element. (5 Marks)", "metadata": {}},
        ]
        analysis = analyze_previous_questions(chunks)
        self.assertEqual(analysis.question_count, 3)

    def test_frequently_asked_marks(self) -> None:
        """10. Frequently asked marks are counted from retrieved chunks."""
        chunks = [
            {"content": "Explain erosion. (10 Marks)", "metadata": {}},
            {"content": "Explain dilation. (10 Marks)", "metadata": {}},
            {"content": "Explain structuring element. (5 Marks)", "metadata": {}},
        ]
        analysis = analyze_previous_questions(chunks)
        self.assertIn(10, analysis.frequently_asked_marks)

    def test_exam_year_extraction(self) -> None:
        """11. Exam years extracted from retrieved chunks without fabrication."""
        chunks = [
            {"content": "VTU SEE January 2024. Explain erosion. (10 Marks)", "metadata": {}},
            {"content": "VTU SEE July 2023. Explain dilation. (10 Marks)", "metadata": {}},
        ]
        analysis = analyze_previous_questions(chunks)
        self.assertIn("2024", analysis.exam_years)
        self.assertIn("2023", analysis.exam_years)

    def test_no_hallucinated_questions(self) -> None:
        """12. Similar questions only come from retrieved content."""
        chunks = [
            {"content": "Explain morphological erosion and dilation. (10 Marks)", "metadata": {}},
        ]
        analysis = analyze_previous_questions(
            chunks=chunks,
            query="Explain morphological erosion and dilation.",
        )
        for sq in analysis.similar_questions:
            # All similar questions must be substrings of retrieved content
            found = any(sq[:50].lower() in chunk["content"].lower() for chunk in chunks)
            self.assertTrue(found, f"Similar question not grounded in context: {sq[:80]}")

    def test_empty_chunks_returns_safe_fallback(self) -> None:
        """13. Empty chunk list returns safe zero-valued analysis."""
        analysis = analyze_previous_questions([])
        self.assertEqual(analysis.question_count, 0)
        self.assertEqual(analysis.similar_questions, [])
        self.assertEqual(analysis.frequently_asked_topics, [])
        self.assertEqual(analysis.frequently_asked_marks, [])
        self.assertEqual(analysis.exam_years, [])

    def test_frequently_asked_topics(self) -> None:
        """14. Frequently asked topics grounded in retrieved content."""
        chunks = [
            {"content": "Explain erosion in binary image processing. (10 Marks)", "metadata": {}},
            {"content": "Describe erosion with structuring element. (5 Marks)", "metadata": {}},
        ]
        analysis = analyze_previous_questions(
            chunks=chunks,
            topic_keywords=["erosion", "structuring element"],
        )
        self.assertIn("erosion", analysis.frequently_asked_topics)

    def test_no_fabricated_years(self) -> None:
        """15. No years are reported if none appear in retrieved chunks."""
        chunks = [
            {"content": "Explain erosion and dilation in morphological processing.", "metadata": {}},
        ]
        analysis = analyze_previous_questions(chunks)
        self.assertEqual(analysis.exam_years, [])


# ---------------------------------------------------------------------------
# Test: PreviousQuestionRetriever Security
# ---------------------------------------------------------------------------

class TestPhase20Security(unittest.TestCase):
    """Security tests for PreviousQuestionRetriever."""

    @patch("app.ai.previous_question_retriever.Retriever")
    def test_private_document_permission_error_propagated(self, mock_ret_cls: MagicMock) -> None:
        """16. PermissionError is re-raised — private question papers are never exposed."""
        mock_inner = mock_ret_cls.return_value
        mock_inner.retrieve.side_effect = PermissionError("Access denied to document XYZ")

        retriever = PreviousQuestionRetriever()

        with self.assertRaises(PermissionError):
            retriever.retrieve(
                query="previous questions on erosion",
                user_id="student-123",
            )

    def test_no_question_paper_docs_returns_empty(self) -> None:
        """17. If all retrieved chunks are textbook chunks, returns empty list."""
        retriever = PreviousQuestionRetriever.__new__(PreviousQuestionRetriever)
        mock_inner = MagicMock()
        # Return textbook chunks (filename contains "textbook")
        mock_inner.retrieve.return_value = [
            {
                "content": "Erosion shrinks objects in binary images.",
                "metadata": {"source_filename": "BAI151A-module-5-textbook.pdf"},
                "score": 0.9,
            }
        ]
        retriever._retriever = mock_inner

        results = retriever.retrieve(query="previous VTU questions on erosion")
        self.assertEqual(results, [])

    def test_question_paper_docs_returned(self) -> None:
        """18. Chunks from question paper documents are returned."""
        retriever = PreviousQuestionRetriever.__new__(PreviousQuestionRetriever)
        mock_inner = MagicMock()
        mock_inner.retrieve.return_value = [
            {
                "content": "1. Explain erosion and dilation. (10 Marks)",
                "metadata": {"source_filename": "VTU-question-paper-2024.pdf"},
                "score": 0.8,
            }
        ]
        retriever._retriever = mock_inner

        results = retriever.retrieve(query="erosion and dilation")
        self.assertEqual(len(results), 1)
        self.assertIn("VTU-question-paper-2024", results[0]["metadata"]["source_filename"])


# ---------------------------------------------------------------------------
# Test: Study Intelligence Previous Fields
# ---------------------------------------------------------------------------

class TestPhase20StudyIntelligence(unittest.TestCase):
    """Tests for Phase 20 previous question intelligence fields in study_intelligence."""

    def test_previous_fields_present_in_schema(self) -> None:
        """19. All Phase 20 previous_* fields are present in study intelligence output."""
        intel = generate_study_intelligence(
            question="Explain erosion.",
            question_type="explanation",
            marks=10,
            retrieved_context="Erosion and dilation are morphological operations.",
        )
        self.assertIn("previous_question_count", intel)
        self.assertIn("similar_previous_questions", intel)
        self.assertIn("frequently_asked_topics", intel)
        self.assertIn("frequently_asked_marks", intel)
        self.assertIn("previous_exam_years", intel)

    def test_default_empty_values_when_no_analysis(self) -> None:
        """20. Without analysis, previous_* fields default to safe empty values."""
        intel = generate_study_intelligence(
            question="Explain dilation.",
            question_type="explanation",
            marks=5,
            retrieved_context="Dilation is a morphological operation.",
            previous_question_analysis=None,
        )
        self.assertEqual(intel["previous_question_count"], 0)
        self.assertEqual(intel["similar_previous_questions"], [])
        self.assertEqual(intel["frequently_asked_topics"], [])
        self.assertEqual(intel["frequently_asked_marks"], [])
        self.assertEqual(intel["previous_exam_years"], [])

    def test_previous_fields_populated_from_analysis(self) -> None:
        """21. Previous fields are populated from PreviousQuestionAnalysis."""
        analysis = PreviousQuestionAnalysis(
            question_count=3,
            similar_questions=["Explain erosion. (10 Marks)"],
            frequently_asked_topics=["erosion"],
            frequently_asked_marks=[10],
            exam_years=["2024"],
        )
        intel = generate_study_intelligence(
            question="Explain erosion.",
            question_type="explanation",
            marks=10,
            retrieved_context="Erosion shrinks binary objects.",
            previous_question_analysis=analysis,
        )
        self.assertEqual(intel["previous_question_count"], 3)
        self.assertIn("Explain erosion. (10 Marks)", intel["similar_previous_questions"])
        self.assertIn(10, intel["frequently_asked_marks"])
        self.assertIn("2024", intel["previous_exam_years"])

    def test_existing_phase19_fields_unchanged(self) -> None:
        """22. All Phase 14-19 study intelligence fields are unchanged."""
        intel = generate_study_intelligence(
            question="Explain erosion and dilation.",
            question_type="explanation",
            marks=10,
            retrieved_context="Erosion and dilation are dual morphological operations.",
        )
        # All original Phase 19 fields must still be present
        for key in [
            "covered_topics", "related_topics", "revision_topics",
            "recommended_questions", "exam_focus", "difficulty",
            "recommended_mark_level", "requirement_coverage",
            "missing_requirements", "quality_score"
        ]:
            self.assertIn(key, intel)


# ---------------------------------------------------------------------------
# Test: RAG Pipeline Integration
# ---------------------------------------------------------------------------

class TestPhase20RAGPipelineIntegration(unittest.TestCase):
    """Integration tests for Phase 20 in RAGPipeline.ask_vtu()."""

    @patch("app.ai.rag_pipeline.Retriever")
    @patch("app.ai.rag_pipeline.Generator")
    def test_ask_vtu_includes_previous_question_fields(self, mock_gen_cls, mock_ret_cls) -> None:
        """23. ask_vtu() response includes previous question intelligence fields."""
        mock_ret = mock_ret_cls.return_value
        mock_ret.retrieve.return_value = [
            {
                "content": "Erosion and dilation are morphological operations using structuring element.",
                "metadata": {"source": "textbook.pdf", "page": 5},
            }
        ]
        mock_gen = mock_gen_cls.return_value
        mock_gen.generate_vtu_answer.return_value = "**Erosion and Dilation**\n\nErosion shrinks objects."
        mock_gen.generate_vtu_answer_with_prev_questions.return_value = "**Erosion and Dilation**\n\nErosion shrinks objects."
        mock_gen.extract_keywords.return_value = ["Erosion", "Dilation"]

        pipeline = RAGPipeline(retriever=mock_ret, generator=mock_gen)
        res = pipeline.ask_vtu("Explain erosion and dilation.", marks=10)

        self.assertIn("study_intelligence", res)
        intel = res["study_intelligence"]
        self.assertIn("previous_question_count", intel)
        self.assertIn("similar_previous_questions", intel)
        self.assertIn("frequently_asked_topics", intel)
        self.assertIn("frequently_asked_marks", intel)
        self.assertIn("previous_exam_years", intel)

    @patch("app.ai.rag_pipeline.Retriever")
    @patch("app.ai.rag_pipeline.Generator")
    def test_ask_vtu_response_schema_backward_compatible(self, mock_gen_cls, mock_ret_cls) -> None:
        """24. All existing Phase 14-19 API response fields remain intact."""
        mock_ret = mock_ret_cls.return_value
        mock_ret.retrieve.return_value = [
            {
                "content": "Erosion and dilation are dual operations.",
                "metadata": {"source": "textbook.pdf", "page": 5},
            }
        ]
        mock_gen = mock_gen_cls.return_value
        mock_gen.generate_vtu_answer.return_value = "**Erosion**\n\nDefinition here."
        mock_gen.generate_vtu_answer_with_prev_questions.return_value = "**Erosion**\n\nDefinition here."
        mock_gen.extract_keywords.return_value = ["Erosion"]

        pipeline = RAGPipeline(retriever=mock_ret, generator=mock_gen)
        res = pipeline.ask_vtu("Explain erosion.", marks=5)

        for field in ["answer", "marks", "subject", "module", "topic",
                      "question_type", "important_keywords", "sources",
                      "diagrams", "document_id", "study_intelligence"]:
            self.assertIn(field, res)


# ---------------------------------------------------------------------------
# Test: Dataset
# ---------------------------------------------------------------------------

class TestPhase20Dataset(unittest.TestCase):
    """Tests for test dataset validity."""

    def test_dataset_size_and_schema(self) -> None:
        """25. Phase 20 dataset has >=25 valid entries with required fields."""
        dataset_path = Path(__file__).parent / "data" / "phase20_vtu_questions.json"
        self.assertTrue(dataset_path.exists())
        with open(dataset_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertGreaterEqual(len(data), 25)
        for item in data:
            self.assertIn("question", item)
            self.assertIn("marks", item)
            self.assertIn("module", item)
            self.assertIn("question_type", item)
            self.assertIn("expected_behavior", item)


if __name__ == "__main__":
    unittest.main()
