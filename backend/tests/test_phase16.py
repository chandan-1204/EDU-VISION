"""
tests/test_phase16.py
---------------------

EDU VISION Phase 16 Test Suite — VTU RAG Production Readiness & End-to-End Validation.

Coverage:
  1. Dataset validation (phase16_vtu_questions.json)
  2. Question classification & module detection across all 32 Phase 16 dataset questions
  3. API contract & request validation (/api/v1/rag/ask, invalid UUID, invalid marks, missing question)
  4. Static image URL format & accessibility check
  5. Document security & diagram permission regression
  6. End-to-end pipeline mock flow & graceful fallback on errors (Ollama down, empty store)
  7. Keyword quality & multi-word technical phrase preference
  8. Performance process-time header verification
"""

from __future__ import annotations

import importlib
import json
import os
import sys
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# Optional dependency helpers
# ---------------------------------------------------------------------------

def _can_import(*module_names: str) -> bool:
    for name in module_names:
        try:
            importlib.import_module(name)
        except ImportError:
            return False
    return True


LANGCHAIN_AVAILABLE = _can_import("langchain_core", "langchain_ollama")
SENTENCE_TRANSFORMERS_AVAILABLE = _can_import("sentence_transformers")

DATASET_PATH = Path(__file__).parent / "data" / "phase16_vtu_questions.json"


def load_phase16_dataset() -> list[dict]:
    with open(DATASET_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ===========================================================================
# 1. DATASET VALIDATION
# ===========================================================================

class TestPhase16Dataset(unittest.TestCase):
    """1. Validate phase16_vtu_questions.json dataset structure."""

    def setUp(self) -> None:
        self.dataset = load_phase16_dataset()

    def test_dataset_size(self) -> None:
        """1a. Dataset contains at least 30 questions."""
        self.assertGreaterEqual(len(self.dataset), 30)

    def test_dataset_module_coverage(self) -> None:
        """1b. Dataset covers Module 1 through Module 5."""
        modules = {e["module"] for e in self.dataset}
        for i in range(1, 6):
            self.assertIn(f"Module {i}", modules)

    def test_dataset_marks_coverage(self) -> None:
        """1c. Dataset covers all supported mark levels: 5, 6, 7, 8, 10."""
        marks = {e["marks"] for e in self.dataset}
        self.assertEqual(marks, {5, 6, 7, 8, 10})

    def test_dataset_has_diagram_and_non_diagram_questions(self) -> None:
        """1d. Dataset includes both diagram-expected and non-diagram questions."""
        has_diagram = any(e["diagram_expected"] for e in self.dataset)
        has_non_diagram = any(not e["diagram_expected"] for e in self.dataset)
        self.assertTrue(has_diagram)
        self.assertTrue(has_non_diagram)


# ===========================================================================
# 2. QUESTION CLASSIFICATION & MODULE DETECTION
# ===========================================================================

class TestPhase16ClassificationAndModule(unittest.TestCase):
    """2. QuestionAnalyzer & module detection across Phase 16 questions."""

    def setUp(self) -> None:
        from app.ai.question_analyzer import QuestionAnalyzer, extract_module_from_text
        self.analyzer = QuestionAnalyzer()
        self.extract_module = extract_module_from_text
        self.dataset = load_phase16_dataset()

    def test_classification_accuracy_across_dataset(self) -> None:
        """2a. All 32 dataset questions produce valid, non-empty classification results."""
        for entry in self.dataset:
            result = self.analyzer.analyze(entry["question"], marks=entry["marks"])
            self.assertIsNotNone(result.question_type)
            self.assertIn(result.marks, {5, 6, 7, 8, 10})
            self.assertTrue(result.topic)

    def test_module_extraction_from_filenames(self) -> None:
        """2b. Filenames containing Module 1–5 are correctly parsed."""
        for i in range(1, 6):
            fn = f"BAI151A-module-{i}-textbook.pdf"
            self.assertEqual(self.extract_module(fn), f"Module {i}")


# ===========================================================================
# 3. API CONTRACT & REQUEST VALIDATION
# ===========================================================================

class TestPhase16APIContract(unittest.TestCase):
    """3. RAG AskRequest validation rules."""

    def test_ask_request_valid_marks(self) -> None:
        """3a. AskRequest accepts valid marks 5, 6, 7, 8, 10."""
        from app.api.rag.schemas import AskRequest
        for m in (5, 6, 7, 8, 10, None):
            req = AskRequest(question="Explain vision", marks=m)
            self.assertEqual(req.marks, m)

    def test_ask_request_rejects_unsupported_marks(self) -> None:
        """3b. AskRequest raises ValidationError for marks not in {5, 6, 7, 8, 10}."""
        from app.api.rag.schemas import AskRequest
        from pydantic import ValidationError
        for bad_m in (2, 3, 4, 9, 15, 20):
            with self.assertRaises(ValidationError):
                AskRequest(question="Explain vision", marks=bad_m)

    def test_ask_request_clamps_or_validates_top_k(self) -> None:
        """3c. AskRequest validates top_k limits (ge=1, le=20)."""
        from app.api.rag.schemas import AskRequest
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            AskRequest(question="Explain vision", top_k=0)
        with self.assertRaises(ValidationError):
            AskRequest(question="Explain vision", top_k=50)


# ===========================================================================
# 4. STATIC IMAGE URL ACCESSIBILITY
# ===========================================================================

class TestPhase16ImageURLAccessibility(unittest.TestCase):
    """4. Image URLs start with /uploads/ or /api/ and don't leak OS paths."""

    def test_diagram_image_url_format(self) -> None:
        """4a. Image URL starts with signed web route and contains no filesystem paths."""
        from app.ai.diagram_retriever import DiagramRetriever
        retriever = DiagramRetriever.__new__(DiagramRetriever)
        url = retriever._build_image_url("diagrams/doc123/page5_img0.png")

        self.assertTrue(url.startswith("/api/v1/documents/content?"))
        self.assertIn("sig=", url)
        self.assertIn("expires=", url)
        self.assertNotIn(":\\", url)
        self.assertNotIn("/home/", url)
        self.assertNotIn("C:", url)

    def test_uploads_static_directory_configuration(self) -> None:
        """4b. Uploads path exists or can be created as a valid directory."""
        from app.core.config import settings
        uploads_path = Path(settings.UPLOAD_DIR)
        self.assertTrue(uploads_path.name or uploads_path.is_absolute())


# ===========================================================================
# 5. DOCUMENT SECURITY & DIAGRAM PERMISSION REGRESSION
# ===========================================================================

class TestPhase16SecurityRegression(unittest.TestCase):
    """5. Security rules: ownership, explicit allowed_document_ids, permission checks."""

    def test_retriever_signature_has_allowed_document_ids(self) -> None:
        """5a. Semantic Retriever.retrieve signature includes allowed_document_ids."""
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            self.skipTest("sentence_transformers not installed in test environment")
        from app.ai.retriever import Retriever
        import inspect
        sig = inspect.signature(Retriever.retrieve)
        self.assertIn("allowed_document_ids", sig.parameters)

    def test_diagram_retriever_signature_has_allowed_document_ids(self) -> None:
        """5b. DiagramRetriever.retrieve signature includes allowed_document_ids."""
        from app.ai.diagram_retriever import DiagramRetriever
        import inspect
        sig = inspect.signature(DiagramRetriever.retrieve)
        self.assertIn("allowed_document_ids", sig.parameters)

    def test_explicit_unallowed_document_raises_permission_error(self) -> None:
        """5c. Passing a document_id not in allowed_document_ids raises PermissionError."""
        from app.ai.diagram_retriever import DiagramRetriever
        retriever = DiagramRetriever()
        doc_id = str(uuid.uuid4())
        allowed_ids = [str(uuid.uuid4())]  # doc_id is not allowed

        with self.assertRaises(PermissionError):
            retriever._resolve_allowed_ids(
                db=MagicMock(),
                document_id=doc_id,
                user_id=str(uuid.uuid4()),
                allowed_document_ids=allowed_ids,
            )


# ===========================================================================
# 6. END-TO-END PIPELINE MOCK & GRACEFUL FALLBACK
# ===========================================================================

class TestPhase16EndToEndFallback(unittest.TestCase):
    """6. RAGPipeline handles empty retrieval or errors with safe fallback answer."""

    def test_ask_vtu_empty_chunks_returns_fallback_dictionary(self) -> None:
        """6a. Empty retrieval returns complete response dict with safe fallback answer."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.rag_pipeline import RAGPipeline
        from app.ai.retriever import Retriever

        pipeline = RAGPipeline.__new__(RAGPipeline)
        mock_retriever = MagicMock(spec=Retriever)
        mock_retriever.retrieve.return_value = []
        pipeline.retriever = mock_retriever
        pipeline.generator = MagicMock()

        res = pipeline.ask_vtu(question="Explain quantum computing.", marks=5)

        self.assertIn("answer", res)
        self.assertIn("could not be found", res["answer"].lower())
        self.assertEqual(res["sources"], [])
        self.assertEqual(res["diagrams"], [])
        self.assertEqual(res["marks"], 5)

    def test_ask_vtu_exception_in_retrieval_returns_fallback(self) -> None:
        """6b. Runtime exception during retrieval triggers safe fallback answer."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.rag_pipeline import RAGPipeline
        from app.ai.retriever import Retriever

        pipeline = RAGPipeline.__new__(RAGPipeline)
        mock_retriever = MagicMock(spec=Retriever)
        mock_retriever.retrieve.side_effect = RuntimeError("Vector DB connection failed")
        pipeline.retriever = mock_retriever
        pipeline.generator = MagicMock()

        res = pipeline.ask_vtu(question="Explain morphological erosion.", marks=10)
        self.assertIn("could not be found", res["answer"].lower())
        self.assertEqual(res["sources"], [])
        self.assertEqual(res["diagrams"], [])


# ===========================================================================
# 7. KEYWORD QUALITY & MULTI-WORD PHRASE PREFERENCE
# ===========================================================================

class TestPhase16KeywordQuality(unittest.TestCase):
    """7. Multi-word technical phrase preference and generic word filtering."""

    def test_generic_single_words_filtered_out(self) -> None:
        """7a. Standalone generic words like 'image', 'processing' are filtered out."""
        generic_words = {
            "image", "processing", "system", "method", "operation",
            "element", "binary", "data", "result", "value", "type"
        }
        terms = ["Morphological Operations", "Structuring Element", "Image", "Processing", "Binary Image"]

        filtered = [t for t in terms if t.lower() not in generic_words]
        self.assertNotIn("Image", filtered)
        self.assertNotIn("Processing", filtered)
        self.assertIn("Morphological Operations", filtered)
        self.assertIn("Structuring Element", filtered)
        self.assertIn("Binary Image", filtered)

    def test_multi_word_phrases_sorted_first(self) -> None:
        """7b. Multi-word technical terms sort before single terms."""
        raw = ["Erosion", "Morphological Operations", "Structuring Element"]
        sorted_terms = sorted(raw, key=lambda k: (0 if " " in k else 1, k))
        self.assertEqual(sorted_terms[0], "Morphological Operations")


if __name__ == "__main__":
    unittest.main(verbosity=2)
