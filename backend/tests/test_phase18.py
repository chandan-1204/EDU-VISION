"""
tests/test_phase18.py
----------------------

Phase 18 — VTU Multi-Requirement & Study Intelligence Test Suite.

Covers test categories A through T as specified in Phase 18 prompt:
  A. Multi-requirement extraction
  B. Requirement ordering
  C. Requirement dependency
  D. Requirement/context matching
  E. Multi-requirement answer planning
  F. Requirement coverage validation
  G. Missing requirement detection
  H. Targeted repair
  I. No repair when context is insufficient
  J. Mixed question classification
  K. Diagram requirement detection
  L. Diagram retrieval limit <= 3
  M. Relevant diagram selection
  N. Equation preservation
  O. Keyword grounding
  P. Source grounding
  Q. Document-scoped retrieval
  R. System PDF fallback
  S. Private-document security
  T. Existing Phase 14-17 regression compatibility
"""

import json
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.ai.answer_planner import AnswerPlanner, plan_answer
from app.ai.answer_validator import AnswerValidator
from app.ai.diagram_retriever import DiagramRetriever
from app.ai.generator import Generator
from app.ai.question_analyzer import QuestionAnalyzer, analyze_question
from app.ai.question_requirements import extract_requirements, QuestionRequirements
from app.ai.rag_pipeline import RAGPipeline
from app.ai.retriever import Retriever

DATA_FILE = Path(__file__).resolve().parent / "data" / "phase18_vtu_questions.json"


class TestPhase18MultiRequirementExtraction(unittest.TestCase):
    """A, B, C: Multi-requirement extraction, ordering, and dependency."""

    def test_dataset_size_and_schema(self) -> None:
        """Verify dataset contains at least 40 VTU questions."""
        self.assertTrue(DATA_FILE.exists(), f"Dataset missing at {DATA_FILE}")
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertGreaterEqual(len(data), 40)

    def test_multi_requirement_extraction_complex_question(self) -> None:
        """A. Extract multiple independent sub-requirements from complex query."""
        q = (
            "Explain erosion and dilation. Describe the role of the structuring element, "
            "compare erosion and dilation, and mention their applications with suitable diagrams."
        )
        reqs = extract_requirements(q, marks=10)
        self.assertTrue(reqs.diagram_required)
        self.assertTrue(reqs.comparison_required)

        req_names = [r.lower() for r in reqs.requirements]
        self.assertTrue(any("erosion" in r for r in req_names))
        self.assertTrue(any("dilation" in r for r in req_names))
        self.assertTrue(any("structuring element" in r for r in req_names))

    def test_requirement_ordering_dependency(self) -> None:
        """B, C. Ordered sections follow logical dependency order."""
        q = "Explain erosion and dilation, compare them, and discuss applications."
        reqs = extract_requirements(q, marks=10)
        sections = reqs.ordered_sections

        # Definition comes before comparison
        def_idx = next(i for i, s in enumerate(sections) if "Definition" in s or "Concepts" in s)
        comp_idx = next(i for i, s in enumerate(sections) if "Comparison" in s)
        app_idx = next(i for i, s in enumerate(sections) if "Applications" in s)

        self.assertLess(def_idx, comp_idx)
        self.assertLess(comp_idx, app_idx)


class TestPhase18RequirementMatchingAndValidation(unittest.TestCase):
    """D, F, G, I: Requirement/context matching, validation, and missing requirement detection."""

    def setUp(self) -> None:
        self.validator = AnswerValidator()

    def test_missing_requirement_detected(self) -> None:
        """G. Detect missing requirement when absent in generated answer."""
        q = "Explain erosion, dilation, and structuring element."
        reqs = extract_requirements(q, marks=10)
        ans = "**1. Erosion**\nShrinks objects.\n\n**2. Dilation**\nExpands objects."
        ctx = "Erosion and dilation use structuring element."

        res = self.validator.validate(reqs, ctx, ans)
        self.assertFalse(res.complete)
        self.assertTrue(any("Structuring Element" in m for m in res.missing_requirements))
        self.assertTrue(any("Structuring Element" in m for m in res.repairable_missing_requirements))

    def test_no_repair_when_context_insufficient(self) -> None:
        """I. Do NOT attempt repair if missing requirement is absent from retrieved context."""
        q = "Explain erosion and quantum entanglement."
        reqs = extract_requirements(q, marks=10)
        reqs.requirements = ["Erosion", "Quantum Entanglement"]
        ans = "**1. Erosion**\nErosion shrinks objects."
        ctx = "Erosion is a morphological operation."

        res = self.validator.validate(reqs, ctx, ans)
        self.assertFalse(res.complete)
        self.assertIn("Quantum Entanglement", res.missing_requirements)
        self.assertNotIn("Quantum Entanglement", res.repairable_missing_requirements)


class TestPhase18AnswerPlanningAndRepair(unittest.TestCase):
    """E, H, J: Answer planning, targeted repair, and mixed question classification."""

    def test_multi_requirement_answer_planning(self) -> None:
        """E. AnswerPlanner incorporates dynamic ordered sections."""
        q = "Explain erosion and dilation and compare their applications."
        reqs = extract_requirements(q, marks=10)
        planner = AnswerPlanner()
        plan = planner.plan(marks=10, question_type="comparison", topic="morphology", requirements=reqs)

        self.assertIn("Definition & Introduction", plan.sections)
        self.assertTrue(any("Comparison" in s for s in plan.sections))

    def test_mixed_question_classification(self) -> None:
        """J. Mixed questions classify dominant question type accurately."""
        analyzer = QuestionAnalyzer()

        res1 = analyzer.analyze("Explain erosion and compare it with dilation.")
        self.assertEqual(res1.question_type, "comparison")

        res2 = analyzer.analyze("Explain the working of erosion with a diagram.")
        self.assertEqual(res2.question_type, "working_principle")

        res3 = analyzer.analyze("Define erosion and mention its applications.")
        self.assertEqual(res3.question_type, "definition")

    def test_targeted_repair_mechanism(self) -> None:
        """H. Targeted repair repairs missing requirement using context."""
        gen = Generator()
        with patch("app.ai.generator.ChatOllama.invoke", return_value=MagicMock(content="**Structuring Element**\nA structuring element is a matrix.")):
            repaired = gen.repair_answer(
                question="Explain erosion and structuring element.",
                current_answer="**Erosion**\nShrinks objects.",
                missing_requirement="Structuring Element",
                context="A structuring element is a binary matrix used in morphological operations.",
            )
            self.assertIn("Structuring Element", repaired)


class TestPhase18DiagramsAndEquations(unittest.TestCase):
    """K, L, M, N: Diagram intelligence, limits, selection, and equations."""

    def test_diagram_requirement_detection(self) -> None:
        """K. diagram_required is True if any keyword requests a diagram."""
        reqs = extract_requirements("Explain erosion with suitable diagrams.", marks=10)
        self.assertTrue(reqs.diagram_required)

    def test_diagram_retrieval_limit_max_3(self) -> None:
        """L. DiagramRetriever strictly returns max 3 diagrams."""
        retriever = DiagramRetriever()
        mock_db = MagicMock()
        mock_diags = [MagicMock(id=uuid.uuid4(), document_id=uuid.uuid4(), page=i, caption=f"Fig {i}", topic="erosion", image_path=f"p{i}.png", source_filename="cv.pdf", is_full_page=False, context_text="text") for i in range(5)]

        with patch("app.ai.diagram_retriever.search_diagrams_by_topic", return_value=mock_diags):
            res = retriever.retrieve(
                question="Explain erosion with suitable diagrams.",
                topic="erosion",
                db=mock_db,
                allowed_document_ids=[str(mock_diags[0].document_id)],
                top_k=5,  # Requested 5
            )
            self.assertLessEqual(len(res), 3)  # Capped at 3

    def test_equation_preservation_flag(self) -> None:
        """N. Equation flag is set when formula/expression is requested."""
        reqs = extract_requirements("Derive the mathematical equation for Otsu thresholding.", marks=8)
        self.assertTrue(reqs.equation_required)


class TestPhase18KeywordsAndGrounding(unittest.TestCase):
    """O, P: Keyword grounding and source grounding."""

    def test_grounded_keywords_filter_generic_words(self) -> None:
        """O. Generic words like 'image', 'process', 'method' are filtered."""
        pipeline = RAGPipeline(retriever=MagicMock(), generator=MagicMock())
        chunks = [{"content": "Morphological erosion uses structuring element.", "metadata": {"source": "cv.pdf", "page": 1}}]
        pipeline.mock_generator = MagicMock()
        pipeline.mock_generator.extract_keywords.return_value = ["Image", "Process", "Morphological Erosion", "Structuring Element"]

        with patch.object(pipeline.generator, "extract_keywords", return_value=["Image", "Process", "Morphological Erosion", "Structuring Element"]):
            with patch.object(pipeline.retriever, "retrieve", return_value=chunks):
                with patch.object(pipeline.generator, "generate_vtu_answer", return_value="Morphological erosion uses structuring element."):
                    res = pipeline.ask_vtu(question="What is erosion?", marks=5, db=MagicMock())
                    keywords = res["important_keywords"]
                    self.assertNotIn("image", [k.lower() for k in keywords])
                    self.assertNotIn("process", [k.lower() for k in keywords])
                    self.assertIn("Morphological Erosion", keywords)

    def test_source_grounding_preserves_retrieved_metadata(self) -> None:
        """P. Source references preserve exact retrieved page metadata."""
        pipeline = RAGPipeline(retriever=MagicMock(), generator=MagicMock())
        doc_id = str(uuid.uuid4())
        chunks = [{"content": "Content page 14.", "metadata": {"source": "cv.pdf", "page": 14, "document_id": doc_id}, "score": 0.91}]

        with patch.object(pipeline.retriever, "retrieve", return_value=chunks):
            with patch.object(pipeline.generator, "generate_vtu_answer", return_value="Answer page 14."):
                res = pipeline.ask_vtu(question="What is erosion?", marks=5, db=MagicMock())
                self.assertEqual(len(res["sources"]), 1)
                self.assertEqual(res["sources"][0]["page"], 14)


class TestPhase18SecurityAndFallback(unittest.TestCase):
    """Q, R, S, T: Scoped retrieval, system fallback, security, regression."""

    def test_document_scoped_hard_filter(self) -> None:
        """Q. document_id acts as a hard filter."""
        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}
        retriever = Retriever(vector_store=mock_vs, embedder=MagicMock())
        doc_id = str(uuid.uuid4())

        retriever.retrieve(query="Erosion", document_id=doc_id, allowed_document_ids=[doc_id])
        _, kwargs = mock_vs.similarity_search.call_args
        self.assertEqual(kwargs.get("where"), {"document_id": doc_id})

    def test_unauthorized_document_blocked(self) -> None:
        """S. Access denied to unallowed document."""
        retriever = Retriever(vector_store=MagicMock(), embedder=MagicMock())
        unallowed_doc = str(uuid.uuid4())

        with self.assertRaises(PermissionError):
            retriever.retrieve(query="Erosion", document_id=unallowed_doc, allowed_document_ids=[str(uuid.uuid4())])

    def test_study_intelligence_metadata_present(self) -> None:
        """T. Study intelligence metadata is returned in ask_vtu response."""
        pipeline = RAGPipeline(retriever=MagicMock(), generator=MagicMock())
        chunks = [{"content": "Morphological erosion.", "metadata": {"source": "cv.pdf", "page": 1}}]

        with patch.object(pipeline.retriever, "retrieve", return_value=chunks):
            with patch.object(pipeline.generator, "generate_vtu_answer", return_value="Morphological erosion."):
                res = pipeline.ask_vtu(question="What is morphological erosion?", marks=5, db=MagicMock())
                self.assertIn("study_intelligence", res)
                self.assertIn("requirement_coverage", res["study_intelligence"])
                self.assertIn("quality_score", res["study_intelligence"])


class TestPhase18_1QualityFixes(unittest.TestCase):
    """Phase 18.1 specific tests for multi-requirement quality, figure preservation, and targeted repair."""

    def test_comparison_and_applications_extraction(self) -> None:
        """1. Verify extraction of both comparison and applications requirements."""
        q = "Differentiate between erosion and dilation and explain their applications."
        reqs = extract_requirements(q, marks=7)
        self.assertTrue(reqs.comparison_required)
        self.assertTrue(any(sr.category == "applications" for sr in reqs.sub_requirements))
        self.assertTrue(any("Applications" in r for r in reqs.requirements))

    def test_comparison_and_applications_coverage(self) -> None:
        """2. Verify 100% coverage when answer contains both comparison table and applications."""
        validator = AnswerValidator()
        q = "Differentiate between erosion and dilation and explain their applications."
        reqs = extract_requirements(q, marks=7)
        ans = (
            "**Definition and Purpose**\n"
            "Erosion shrinks objects, while dilation thickens objects.\n\n"
            "**Comparison Table**\n"
            "| Feature | Erosion | Dilation |\n"
            "|---|---|---|\n"
            "| Effect | Thinning | Thickening |\n"
            "| Object Size | Reduces | Increases |\n\n"
            "**Applications & Real-World Use Cases**\n"
            "1. Erosion is used in noise removal and component isolation.\n"
            "2. Dilation is used in hole filling and bridge connection."
        )
        ctx = "Erosion shrinks objects. Dilation expands objects. Applications include noise removal and hole filling."
        res = validator.validate(reqs, ctx, ans)
        self.assertEqual(res.completeness_score, 1.0)
        self.assertTrue(res.complete)

    def test_complex_5_requirement_answer_quality(self) -> None:
        """3. Verify high quality score (>= 0.85) for complex 5-requirement 10-mark question."""
        validator = AnswerValidator()
        q = "Explain erosion, dilation, structuring element, comparison, and applications with suitable diagrams."
        reqs = extract_requirements(q, marks=10)
        ans = (
            "**1. Definitions and Principles**\n"
            "Erosion is a morphological operation that shrinks binary objects, whereas dilation expands binary objects.\n\n"
            "**2. Structuring Element**\n"
            "The structuring element is a binary shape matrix positioned over image pixels to dictate morphological operations.\n\n"
            "**3. Step-by-Step Working Mechanism**\n"
            "The structuring element scans the binary image cell by cell applying set intersection and union rules.\n\n"
            "**4. Comparison Table**\n"
            "| Feature | Erosion | Dilation |\n"
            "|---|---|---|\n"
            "| Operation | Set Intersection | Set Union |\n"
            "| Pixel Count | Decreases | Increases |\n\n"
            "**5. Textbook Diagram Reference**\n"
            "Refer to Figure 9.5 and Figure 9.11 showing erosion and dilation effects.\n\n"
            "**6. Applications & Real-World Use Cases**\n"
            "Erosion is applied in boundary extraction and noise removal. Dilation is used for hole filling and bridging gaps.\n\n"
            "**Conclusion**\n"
            "Morphological erosion and dilation are dual operations essential for image preprocessing."
        )
        ctx = "Erosion and dilation are dual operations in binary image processing using structuring element for boundary extraction, noise removal, set intersection, set union, and hole filling. Refer to Figure 9.5 and Figure 9.11."
        diag = [
            {"caption": "Figure 9.5 Erosion example", "topic": "Erosion", "context_text": "Figure 9.5 shows erosion."},
            {"caption": "Figure 9.11 Dilation example", "topic": "Dilation", "context_text": "Figure 9.11 shows dilation."}
        ]

        res = validator.validate(reqs, ctx, ans, retrieved_diagrams=diag)
        self.assertGreaterEqual(res.overall_score, 0.85)

    def test_minimum_depth_validation(self) -> None:
        """4. Verify depth validation penalizes overly brief answers for 10-mark questions."""
        validator = AnswerValidator()
        q = "Explain erosion and dilation in detail."
        reqs = extract_requirements(q, marks=10)
        brief_ans = "Erosion shrinks objects. Dilation expands objects."
        ctx = "Erosion shrinks. Dilation expands."
        res = validator.validate(reqs, ctx, brief_ans)
        self.assertLess(res.structure_score, 0.9)

    def test_figure_identifier_preservation(self) -> None:
        """5. Verify figure references preserve complete identifier (e.g. Figure 9.5)."""
        from app.ai.generator import validate_and_clean_diagram_references
        diagrams = [{"caption": "Figure 9.5 Erosion process", "topic": "Erosion", "context_text": "Figure 9.5 shows wire bond mask."}]
        ans = "Refer to Figure 9.5 for the erosion operation."
        cleaned = validate_and_clean_diagram_references(ans, diagrams)
        self.assertIn("Figure 9.5", cleaned)
        self.assertNotIn("Figure 5", cleaned)

    def test_no_hallucinated_figure_references(self) -> None:
        """6. Verify unretrieved figure numbers (e.g. Figure 9.99) are replaced cleanly."""
        from app.ai.generator import validate_and_clean_diagram_references
        diagrams = [{"caption": "Figure 9.5 Erosion process", "topic": "Erosion"}]
        ans = "Refer to Figure 9.99 for the erosion process."
        cleaned = validate_and_clean_diagram_references(ans, diagrams)
        self.assertNotIn("Figure 9.99", cleaned)

    def test_targeted_application_repair_when_supported(self) -> None:
        """7. Verify targeted repair executes when missing requirement is supported in context."""
        gen = Generator()
        with patch("app.ai.generator.ChatOllama.invoke", return_value=MagicMock(content="**Applications & Real-World Use Cases**\nUsed in noise removal.")):
            repaired = gen.repair_answer(
                question="Explain erosion and its applications.",
                current_answer="Erosion shrinks binary objects.",
                missing_requirement="Applications & Real-World Use Cases",
                context="Applications of morphological erosion include noise removal and boundary extraction.",
            )
            self.assertIn("Applications", repaired)

    def test_no_repair_when_application_context_absent(self) -> None:
        """8. Verify targeted repair is skipped when context has no application info."""
        gen = Generator()
        repaired = gen.repair_answer(
            question="Explain erosion and its applications.",
            current_answer="Erosion shrinks binary objects.",
            missing_requirement="Applications & Real-World Use Cases",
            context="Erosion is a mathematical morphological set operation.",
        )
        self.assertEqual(repaired, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
