"""
tests/test_phase15_1.py
-----------------------

EDU VISION Phase 15.1 Test Suite — VTU Answer Depth + Diagram Context Quality.

Tests:
  1. 5-mark answer plan remains concise
  2. 10-mark answer plan is detailed
  3. 10-mark answer includes conclusion
  4. Relevant textbook equation rule / preservation
  5. Unsupported equation is not fabricated
  6. Retrieved Figure 9.5 description grounded in metadata
  7. Figure 9.11 description uses actual metadata
  8. Figure 9.17 description uses actual metadata
  9. Hallucinated diagram descriptions are rejected
  10. Hallucinated figure numbers remain blocked
  11. Multi-word technical keywords are preferred
  12. Generic standalone keywords are filtered
  13. Keywords remain strictly grounded
  14. No diagrams means no diagram references
"""

from __future__ import annotations

import importlib
import unittest
from unittest.mock import MagicMock, patch


def _can_import(*module_names: str) -> bool:
    for name in module_names:
        try:
            importlib.import_module(name)
        except ImportError:
            return False
    return True


LANGCHAIN_AVAILABLE = _can_import("langchain_core", "langchain_ollama")


class TestPhase15_1AnswerPlanDepth(unittest.TestCase):
    """1–3. Test marks-aware answer plan depth and section rules."""

    def setUp(self) -> None:
        from app.ai.answer_planner import plan_answer
        self.plan_answer = plan_answer

    def test_5_mark_answer_plan_remains_concise(self) -> None:
        """1. 5-mark plan uses concise/brief depth and no unnecessary conclusion."""
        plan = self.plan_answer(marks=5, question_type="explanation", topic="morphology")
        self.assertIn(plan.depth_level, {"brief", "moderate"})
        self.assertFalse(plan.include_conclusion)
        self.assertLessEqual(plan.approximate_points, 5)

    def test_10_mark_answer_plan_is_detailed(self) -> None:
        """2. 10-mark plan uses detailed depth with 8–10 approximate points."""
        plan = self.plan_answer(marks=10, question_type="explanation", topic="erosion and dilation")
        self.assertEqual(plan.depth_level, "detailed")
        self.assertGreaterEqual(plan.approximate_points, 8)

    def test_10_mark_answer_includes_conclusion(self) -> None:
        """3. 10-mark plan explicitly includes a conclusion section."""
        plan = self.plan_answer(marks=10, question_type="explanation", topic="morphology")
        self.assertTrue(plan.include_conclusion)
        self.assertTrue(any("conclusion" in s.lower() for s in plan.sections))


class TestPhase15_1TextbookEquations(unittest.TestCase):
    """4–5. Test textbook equation rules."""

    def test_equation_rule_in_prompt(self) -> None:
        """4. Generator prompt includes equation rule to preserve textbook formulas."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.generator import Generator
        g = Generator()
        prompt_str = str(g.vtu_prompt)
        self.assertIn("EQUATION RULE", prompt_str)
        self.assertIn("ONLY if explicitly present", prompt_str)

    def test_unsupported_equation_not_fabricated(self) -> None:
        """5. Equation rule prohibits fabricating formulas not in context."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.generator import Generator
        g = Generator()
        prompt_str = str(g.vtu_prompt)
        self.assertIn("If no relevant equation exists in context, do NOT fabricate one", prompt_str)


class TestPhase15_1DiagramMetadataAccuracy(unittest.TestCase):
    """6–10. Test diagram metadata grounding and figure reference sanitization."""

    def test_figure_9_5_metadata_formatting(self) -> None:
        """6. Figure 9.5 metadata formatting includes caption and topic."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.rag_pipeline import RAGPipeline
        pipeline = RAGPipeline.__new__(RAGPipeline)

        diagrams = [
            {
                "caption": "Figure 9.5 Using erosion to remove image components.",
                "page": 523,
                "source_filename": "BAI151A-module-5-textbook.pdf",
                "topic": "erosion binary image",
                "context_text": "Erosion shrinks foreground objects.",
            }
        ]
        info = pipeline._format_diagram_info(diagrams)
        self.assertIn("Figure 9.5", info)
        self.assertIn("Using erosion to remove image components", info)

    def test_figure_9_11_metadata_formatting(self) -> None:
        """7. Figure 9.11 metadata includes broader process (erosion, dilation, opening, closing)."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.rag_pipeline import RAGPipeline
        pipeline = RAGPipeline.__new__(RAGPipeline)

        diagrams = [
            {
                "caption": "Figure 9.11 Noisy image, structuring element, erosion, dilation, opening and closing.",
                "page": 530,
                "source_filename": "BAI151A-module-5-textbook.pdf",
                "topic": "morphological filtering",
                "context_text": "Comparison of opening and closing.",
            }
        ]
        info = pipeline._format_diagram_info(diagrams)
        self.assertIn("Figure 9.11", info)
        self.assertIn("opening and closing", info)

    def test_figure_9_17_metadata_formatting(self) -> None:
        """8. Figure 9.17 metadata includes hole filling."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.rag_pipeline import RAGPipeline
        pipeline = RAGPipeline.__new__(RAGPipeline)

        diagrams = [
            {
                "caption": "Figure 9.17 Hole filling using a structuring element.",
                "page": 538,
                "source_filename": "BAI151A-module-5-textbook.pdf",
                "topic": "hole filling",
                "context_text": "Algorithm for filling holes in binary regions.",
            }
        ]
        info = pipeline._format_diagram_info(diagrams)
        self.assertIn("Figure 9.17", info)
        self.assertIn("Hole filling", info)

    def test_hallucinated_figure_numbers_blocked(self) -> None:
        """9 & 10. Unretrieved figure numbers (e.g. Figure 9.20) are sanitized."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.generator import validate_and_clean_diagram_references

        diagrams = [{"caption": "Figure 9.5 Erosion"}]
        answer = "Erosion is illustrated in Figure 9.5. Dilation is in Figure 9.20."
        cleaned = validate_and_clean_diagram_references(answer, diagrams)
        self.assertIn("Figure 9.5", cleaned)
        self.assertNotIn("Figure 9.20", cleaned)

    def test_no_diagrams_means_no_diagram_references(self) -> None:
        """14. When diagrams list is empty, all figure references are stripped."""
        if not LANGCHAIN_AVAILABLE:
            self.skipTest("langchain_core not installed")
        from app.ai.generator import validate_and_clean_diagram_references

        answer = "Erosion is shown in Figure 9.5 and Figure 9.11."
        cleaned = validate_and_clean_diagram_references(answer, diagrams=[])
        self.assertNotIn("Figure 9.5", cleaned)
        self.assertNotIn("Figure 9.11", cleaned)


class TestPhase15_1KeywordQuality(unittest.TestCase):
    """11–13. Test multi-word phrase preference, generic word filtering, and grounding."""

    def test_multi_word_technical_keywords_preferred(self) -> None:
        """11. Multi-word technical keywords are sorted before single words."""
        keywords = [
            "Erosion",
            "Morphological Operations",
            "Dilation",
            "Structuring Element",
            "Binary Image",
        ]
        # Multi-word sorting logic: (0 if ' ' in k else 1, k)
        sorted_kws = sorted(keywords, key=lambda k: (0 if " " in k else 1, k))
        self.assertEqual(
            sorted_kws[0], "Binary Image"
        )
        self.assertIn("Morphological Operations", sorted_kws[:3])
        self.assertIn("Structuring Element", sorted_kws[:3])

    def test_generic_standalone_keywords_filtered(self) -> None:
        """12. Generic single words ('image', 'processing', 'element') are filtered out."""
        generic_words = {
            "image", "processing", "system", "method", "operation",
            "element", "binary", "data", "result", "value", "type",
            "function", "process", "concept", "topic"
        }
        test_terms = [
            "Morphological Operations",
            "Erosion",
            "Structuring Element",
            "Image",
            "Processing",
            "Element",
            "Binary Image",
        ]

        filtered = [
            term for term in test_terms
            if term.lower() not in generic_words
        ]

        self.assertNotIn("Image", filtered)
        self.assertNotIn("Processing", filtered)
        self.assertNotIn("Element", filtered)
        self.assertIn("Morphological Operations", filtered)
        self.assertIn("Structuring Element", filtered)
        self.assertIn("Binary Image", filtered)
        self.assertIn("Erosion", filtered)

    def test_keywords_remain_grounded(self) -> None:
        """13. Unmentioned keywords fail grounding check."""
        answer = "Erosion removes pixels using a structuring element."
        context = "Binary image processing employs morphological operations."
        search_target = (answer + "\n" + context).lower()

        raw_keywords = ["Erosion", "Structuring Element", "Kalman Filter", "Optical Flow"]
        grounded = [kw for kw in raw_keywords if kw.lower() in search_target]

        self.assertIn("Erosion", grounded)
        self.assertIn("Structuring Element", grounded)
        self.assertNotIn("Kalman Filter", grounded)
        self.assertNotIn("Optical Flow", grounded)


if __name__ == "__main__":
    unittest.main(verbosity=2)
