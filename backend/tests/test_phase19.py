"""
tests/test_phase19.py
---------------------

Phase 19 — Student Study Intelligence Unit & Integration Tests.
"""

import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.ai.study_intelligence import generate_study_intelligence
from app.ai.rag_pipeline import RAGPipeline


class TestPhase19StudyIntelligenceUnit(unittest.TestCase):
    """Unit tests for app/ai/study_intelligence.py."""

    def test_dataset_size_and_schema(self) -> None:
        """1. Verify phase19_vtu_questions.json exists and has ~30 valid items."""
        dataset_path = Path(__file__).parent / "data" / "phase19_vtu_questions.json"
        self.assertTrue(dataset_path.exists())
        with open(dataset_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertGreaterEqual(len(data), 25)
        for item in data:
            self.assertIn("question", item)
            self.assertIn("marks", item)
            self.assertIn("module", item)
            self.assertIn("question_type", item)

    def test_study_intelligence_object_creation(self) -> None:
        """2. Verify output schema contains all required Phase 19 fields."""
        q = "Explain erosion and dilation with suitable diagrams."
        ctx = "Erosion shrinks objects while dilation expands objects using structuring element. Opening and closing are related."
        
        intel = generate_study_intelligence(
            question=q,
            question_type="explanation",
            marks=10,
            retrieved_context=ctx,
            important_keywords=["Erosion", "Dilation", "Structuring Element"],
            requirement_coverage=1.0,
        )

        required_keys = [
            "covered_topics",
            "related_topics",
            "revision_topics",
            "recommended_questions",
            "exam_focus",
            "difficulty",
            "recommended_mark_level",
            "requirement_coverage",
            "missing_requirements",
            "quality_score",
        ]
        for key in required_keys:
            self.assertIn(key, intel)

        self.assertIsInstance(intel["covered_topics"], list)
        self.assertIsInstance(intel["related_topics"], list)
        self.assertIsInstance(intel["revision_topics"], list)
        self.assertIsInstance(intel["recommended_questions"], list)
        self.assertIsInstance(intel["exam_focus"], list)
        self.assertIn(intel["difficulty"], {"easy", "medium", "hard"})
        self.assertIn(intel["recommended_mark_level"], {5, 6, 7, 8, 10})

    def test_covered_topic_extraction(self) -> None:
        """3. Covered topics extracted from grounded keywords/context."""
        intel = generate_study_intelligence(
            question="Explain erosion and dilation.",
            question_type="explanation",
            marks=10,
            retrieved_context="Erosion and dilation are dual operations in binary image processing.",
            important_keywords=["Erosion", "Dilation", "Binary Image Processing"],
        )
        self.assertTrue(any("Erosion" in t for t in intel["covered_topics"]))
        self.assertTrue(any("Dilation" in t for t in intel["covered_topics"]))

    def test_related_topic_grounding(self) -> None:
        """4. Related topics must appear in retrieved context but not covered topics."""
        ctx = "Erosion shrinks objects. Opening and closing are morphological operations. Hole filling uses dilation."
        intel = generate_study_intelligence(
            question="What is erosion?",
            question_type="definition",
            marks=5,
            retrieved_context=ctx,
            important_keywords=["Erosion"],
        )
        # Opening, Closing, or Hole Filling should be in related_topics because they appear in context
        rel = intel["related_topics"]
        self.assertTrue(any(t in rel for t in ["Opening", "Closing", "Hole Filling"]))
        # Covered topic "Erosion" must NOT be in related topics
        self.assertNotIn("Erosion", rel)

    def test_no_hallucinated_topics_or_questions(self) -> None:
        """5. Related topics and questions must be strictly grounded in context."""
        ctx = "This text discusses SIFT feature detector and SURF descriptor in computer vision."
        intel = generate_study_intelligence(
            question="Explain SIFT detector.",
            question_type="architecture",
            marks=10,
            retrieved_context=ctx,
            important_keywords=["SIFT Feature Detector"],
        )
        # Context has SIFT and SURF, but NO morphology (Erosion, Dilation, Opening)
        for rel in intel["related_topics"]:
            self.assertNotIn("Erosion", rel)
            self.assertNotIn("Opening", rel)
        for rec in intel["recommended_questions"]:
            self.assertNotIn("erosion", rec.lower())

    def test_difficulty_classification(self) -> None:
        """6. Verify deterministic difficulty rules for easy, medium, hard."""
        # Easy: 5 marks, definition
        easy_intel = generate_study_intelligence(
            question="What is pinhole camera?",
            question_type="definition",
            marks=5,
            retrieved_context="Pinhole camera model.",
        )
        self.assertEqual(easy_intel["difficulty"], "easy")

        # Hard: comparison or 10 marks
        hard_intel = generate_study_intelligence(
            question="Differentiate between erosion and dilation.",
            question_type="comparison",
            marks=8,
            retrieved_context="Erosion and dilation comparison.",
        )
        self.assertEqual(hard_intel["difficulty"], "hard")

    def test_recommended_mark_level_capping(self) -> None:
        """7. Verify recommended mark level never exceeds user's requested marks."""
        # 7-mark question -> recommended_mark_level MUST be <= 7
        intel_7 = generate_study_intelligence(
            question="Differentiate between erosion and dilation.",
            question_type="comparison",
            marks=7,
            retrieved_context="Erosion and dilation comparison.",
        )
        self.assertLessEqual(intel_7["recommended_mark_level"], 7)

        # 5-mark question -> recommended_mark_level MUST be <= 5
        intel_5 = generate_study_intelligence(
            question="Explain erosion and dilation with suitable diagrams.",
            question_type="explanation",
            marks=5,
            retrieved_context="Erosion and dilation diagrams.",
        )
        self.assertLessEqual(intel_5["recommended_mark_level"], 5)

        # 10-mark question -> may recommend 10
        intel_10 = generate_study_intelligence(
            question="Explain erosion and dilation with suitable diagrams.",
            question_type="explanation",
            marks=10,
            retrieved_context="Erosion and dilation diagrams.",
        )
        self.assertEqual(intel_10["recommended_mark_level"], 10)

    def test_catalog_topic_absent_from_context_is_excluded(self) -> None:
        """8. Catalog topic absent from context is excluded from all study intelligence fields."""
        # Context discusses ONLY Morphological Erosion
        ctx = "Morphological erosion shrinks binary objects using a structuring element."
        intel = generate_study_intelligence(
            question="What is erosion?",
            question_type="definition",
            marks=5,
            retrieved_context=ctx,
        )
        # SIFT, SURF, Otsu, Canny are absent from context
        for topic_list in [intel["covered_topics"], intel["related_topics"], intel["revision_topics"]]:
            self.assertNotIn("SIFT Feature Detector", topic_list)
            self.assertNotIn("Otsu Thresholding", topic_list)
            self.assertNotIn("Canny Edge Detector", topic_list)

    def test_catalog_topic_present_in_context_is_allowed(self) -> None:
        """9. Catalog topic present in context is allowed in study intelligence."""
        ctx = "Morphological opening and closing are derived from erosion and dilation using a structuring element."
        intel = generate_study_intelligence(
            question="What is opening?",
            question_type="definition",
            marks=5,
            retrieved_context=ctx,
            important_keywords=["Opening", "Closing"],
        )
        # Opening and Closing are present in context
        all_topics = intel["covered_topics"] + intel["related_topics"]
        self.assertTrue(any(t in all_topics for t in ["Opening", "Closing"]))

    def test_recommended_questions_grounded_in_context(self) -> None:
        """10. Recommended questions must be strictly grounded in retrieved context."""
        ctx = "This passage discusses Otsu thresholding method for image segmentation."
        intel = generate_study_intelligence(
            question="Explain Otsu thresholding.",
            question_type="working_principle",
            marks=8,
            retrieved_context=ctx,
            important_keywords=["Otsu Thresholding"],
        )
        for rec_q in intel["recommended_questions"]:
            # Rec question must refer to concepts in context (e.g. Otsu or thresholding)
            self.assertTrue("otsu" in rec_q.lower() or "thresholding" in rec_q.lower() or "principles" in rec_q.lower())
            self.assertNotIn("sift", rec_q.lower())
            self.assertNotIn("canny", rec_q.lower())

    def test_no_context_fallback(self) -> None:
        """11. Empty context returns safe unhallucinated fallback."""
        intel = generate_study_intelligence(
            question="Unknown question?",
            question_type="definition",
            marks=5,
            retrieved_context="",
        )
        self.assertEqual(intel["covered_topics"], [])
        self.assertEqual(intel["related_topics"], [])
        self.assertEqual(intel["revision_topics"], [])
        self.assertEqual(intel["recommended_questions"], [])
        self.assertGreater(len(intel["exam_focus"]), 0)


class TestPhase19RAGPipelineIntegration(unittest.TestCase):
    """Integration tests for study intelligence in RAGPipeline."""

    @patch("app.ai.rag_pipeline.Retriever")
    @patch("app.ai.rag_pipeline.Generator")
    def test_ask_vtu_populates_study_intelligence(self, mock_gen_cls, mock_ret_cls) -> None:
        """9. Verify ask_vtu populates study_intelligence in response."""
        mock_ret = mock_ret_cls.return_value
        mock_ret.retrieve.return_value = [
            {
                "content": "Erosion and dilation are dual operations in binary image processing using structuring element. Opening and closing are related.",
                "metadata": {"source": "BAI151A-module-5-textbook.pdf", "page": 10},
            }
        ]

        mock_gen = mock_gen_cls.return_value
        mock_gen.generate_vtu_answer.return_value = "**Erosion and Dilation**\n\nErosion shrinks objects."
        mock_gen.extract_keywords.return_value = ["Erosion", "Dilation", "Structuring Element"]

        pipeline = RAGPipeline(retriever=mock_ret, generator=mock_gen)
        res = pipeline.ask_vtu("Explain erosion and dilation.", marks=10)

        self.assertIn("study_intelligence", res)
        intel = res["study_intelligence"]
        self.assertIn("covered_topics", intel)
        self.assertIn("related_topics", intel)
        self.assertIn("revision_topics", intel)
        self.assertIn("recommended_questions", intel)
        self.assertIn("exam_focus", intel)
        self.assertIn("difficulty", intel)
        self.assertIn("recommended_mark_level", intel)

    @patch("app.ai.rag_pipeline.Retriever")
    def test_empty_retrieval_returns_empty_study_intelligence(self, mock_ret_cls) -> None:
        """10. Verify empty retrieval result includes safe empty study_intelligence."""
        mock_ret = mock_ret_cls.return_value
        mock_ret.retrieve.return_value = []

        pipeline = RAGPipeline(retriever=mock_ret)
        res = pipeline.ask_vtu("Non-existent topic question?", marks=5)

        self.assertIn("study_intelligence", res)
        intel = res["study_intelligence"]
        self.assertEqual(intel["covered_topics"], [])
        self.assertEqual(intel["related_topics"], [])
        self.assertEqual(intel["recommended_questions"], [])


if __name__ == "__main__":
    unittest.main()
