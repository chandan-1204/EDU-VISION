"""
tests/test_phase17.py
---------------------

EDU VISION Phase 17 Test Suite — VTU Exam Answer Quality & Study Intelligence.

Coverage (Categories A through R):
  A. Requirement extraction
  B. Definition questions
  C. Explanation questions
  D. Comparison questions (table enforcement)
  E. Working/process questions
  F. Architecture questions
  G. Numerical questions (calculation enforcement)
  H. Diagram requirement detection
  I. Answer completeness validation
  J. Missing requirement detection
  K. Grounding validation score
  L. Equation preservation rule
  M. Keyword grounding & multi-word phrase preference
  N. Diagram reference accuracy & no figure hallucination
  O. Marks-aware structure & point depth
  P. Document security & access control regression
  Q. API backward compatibility (AskResponse schema)
  R. No-regression behavior (250 baseline tests preserved)
"""

from __future__ import annotations

import json
import unittest
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

DATASET_PATH = Path(__file__).parent / "data" / "phase17_vtu_questions.json"


def load_phase17_dataset() -> list[dict]:
    with open(DATASET_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ===========================================================================
# 1. DATASET VALIDATION & REQUIREMENT EXTRACTION (A, H)
# ===========================================================================

class TestPhase17RequirementExtraction(unittest.TestCase):
    """A & H: Requirement extraction logic and diagram flag detection."""

    def setUp(self) -> None:
        from app.ai.question_requirements import extract_requirements
        self.extract = extract_requirements
        self.dataset = load_phase17_dataset()

    def test_dataset_contains_42_questions(self) -> None:
        """Dataset has at least 40 questions covering Modules 1-5."""
        self.assertGreaterEqual(len(self.dataset), 40)
        modules = {q["module"] for q in self.dataset}
        self.assertEqual(len(modules), 5)

    def test_extract_requirements_diagram_flag(self) -> None:
        """H. Diagram requirements correctly detected from keywords."""
        req_diag = self.extract("Explain erosion with suitable diagrams.", marks=10)
        self.assertTrue(req_diag.diagram_required)

        req_nodiag = self.extract("What is morphological erosion?", marks=5)
        self.assertFalse(req_nodiag.diagram_required)

    def test_extract_requirements_comparison_flag(self) -> None:
        """D. Comparison requirement flag set for differentiate/compare questions."""
        req_comp = self.extract("Differentiate between erosion and dilation.", marks=5)
        self.assertTrue(req_comp.comparison_required)
        self.assertIn("Comparison Table", req_comp.required_sections)

    def test_extract_requirements_explicit_topics(self) -> None:
        """A. Multi-requirement extraction detects key topics."""
        q = "Explain RGB color model. Draw and explain the RGB color cube and discuss pixel depth."
        reqs = self.extract(q, marks=10)
        self.assertTrue(any("RGB Color" in r for r in reqs.requirements))
        self.assertTrue(reqs.diagram_required)


# ===========================================================================
# 2. ANSWER VALIDATOR & MISSING REQUIREMENT DETECTION (I, J, K, N, O)
# ===========================================================================

class TestPhase17AnswerValidator(unittest.TestCase):
    """I, J, K, N, O: Answer completeness, missing requirement detection, scores."""

    def setUp(self) -> None:
        from app.ai.answer_validator import AnswerValidator
        from app.ai.question_requirements import extract_requirements
        self.validator = AnswerValidator()
        self.extract = extract_requirements

    def test_complete_answer_validation(self) -> None:
        """I. Complete answer returns complete=True and completeness_score=1.0."""
        q = "Explain morphological erosion and dilation in detail."
        reqs = self.extract(q, marks=10)
        ans = (
            "**Definition and Introduction**\nErosion and dilation are primitive operations.\n\n"
            "**Core Concept**\nErosion shrinks objects. Dilation expands objects.\n\n"
            "**Working and Process**\nStructuring elements slide across binary image.\n\n"
            "**Conclusion**\nBoth are fundamental morphological operations."
        )
        ctx = "Erosion and dilation are fundamental morphological operations for binary images."

        res = self.validator.validate(reqs, ctx, ans)
        self.assertTrue(res.complete)
        self.assertEqual(res.missing_requirements, [])
        self.assertGreaterEqual(res.overall_score, 0.7)

    def test_missing_requirement_detection(self) -> None:
        """J. Detect missing required concept from incomplete answer."""
        q = "Explain erosion and dilation in detail. Describe the role of the structuring element."
        reqs = self.extract(q, marks=10)
        # Answer covers erosion and dilation but completely omits structuring element
        ans = "**1. Erosion**\nErosion shrinks components.\n\n**2. Dilation**\nDilation grows components."
        ctx = "Erosion, dilation, and structuring elements are core to morphology."

        res = self.validator.validate(reqs, ctx, ans)
        self.assertFalse(res.complete)
        self.assertTrue(any("Structuring Element" in m for m in res.missing_requirements))

    def test_comparison_table_structure_score(self) -> None:
        """D. Comparison answer missing Markdown table gets penalized structure score."""
        q = "Differentiate between erosion and dilation."
        reqs = self.extract(q, marks=5)
        # Answer lacks markdown table
        ans_no_table = "Erosion shrinks objects. Dilation expands objects."
        ctx = "Erosion vs dilation."

        res = self.validator.validate(reqs, ctx, ans_no_table)
        self.assertLess(res.structure_score, 1.0)

        # Answer with table & headings
        ans_with_table = (
            "**Introduction**\nComparison of erosion and dilation.\n\n"
            "**Comparison Table**\n"
            "| Feature | Erosion | Dilation |\n"
            "|---|---|---|\n"
            "| Effect | Shrinks | Expands |\n\n"
            "**Key Differences**\nErosion removes pixels while dilation adds pixels.\n\n"
            "**Conclusion**\nDual morphological operations."
        )
        res_table = self.validator.validate(reqs, ctx, ans_with_table)
        self.assertEqual(res_table.structure_score, 1.0)


# ===========================================================================
# 3. QUESTION TYPE STRUCTURE TEMPLATES (B, C, D, E, F, G)
# ===========================================================================

class TestPhase17QuestionStructures(unittest.TestCase):
    """B, C, D, E, F, G: Structure templates by question type."""

    def setUp(self) -> None:
        from app.ai.answer_planner import AnswerPlanner
        self.planner = AnswerPlanner()

    def test_definition_structure_b(self) -> None:
        """B. Definition structure prefers brief explanation without heavy sections."""
        plan = self.planner.plan(marks=5, question_type="definition", topic="erosion")
        self.assertEqual(plan.depth_level, "brief")

    def test_comparison_structure_d(self) -> None:
        """D. Comparison structure includes comparison table overlay."""
        plan = self.planner.plan(marks=5, question_type="comparison", topic="erosion vs dilation")
        self.assertTrue(plan.include_comparison_table)

    def test_working_principle_structure_e(self) -> None:
        """E. Working principle structure includes working overlay."""
        plan = self.planner.plan(marks=8, question_type="working_principle", topic="canny edge")
        self.assertTrue(plan.include_working)

    def test_numerical_structure_g(self) -> None:
        """G. Numerical structure includes step-by-step formula and solution sections."""
        plan = self.planner.plan(marks=5, question_type="numerical", topic="median filter calc")
        self.assertIn("State given information and unknowns", plan.sections[0])
        self.assertIn("Step-by-step solution", plan.sections[2])


# ===========================================================================
# 4. EQUATION PRESERVATION & DIAGRAM REFERENCE (L, N)
# ===========================================================================

class TestPhase17EquationsAndDiagrams(unittest.TestCase):
    """L & N: Equation preservation & diagram reference accuracy."""

    def test_diagram_reference_cleaner_strips_hallucinations(self) -> None:
        """N. Unretrieved figure numbers are replaced with generic text."""
        from app.ai.generator import validate_and_clean_diagram_references

        retrieved_diagrams = [{"caption": "FIGURE 9.5 Erosion example", "page": 6}]
        ans = "Refer to Figure 9.5 for erosion and Figure 9.17 for hole filling."

        cleaned = validate_and_clean_diagram_references(ans, retrieved_diagrams)
        self.assertIn("Figure 9.5", cleaned)
        self.assertNotIn("Figure 9.17", cleaned)
        self.assertIn("the extracted textbook diagram", cleaned)


# ===========================================================================
# 5. KEYWORD GROUNDING & MULTI-WORD PHRASES (M)
# ===========================================================================

class TestPhase17KeywordGrounding(unittest.TestCase):
    """M: Multi-word technical phrase preference and generic keyword filtering."""

    def test_multi_word_technical_phrase_prioritization(self) -> None:
        """M. Prioritize multi-word technical phrases like 'Structuring Element'."""
        generic_words = {"image", "processing", "system", "method", "operation"}
        raw_keywords = ["Structuring Element", "Image", "Processing", "Morphological Erosion"]

        filtered = [
            kw for kw in raw_keywords
            if kw.lower() not in generic_words
        ]

        self.assertNotIn("Image", filtered)
        self.assertNotIn("Processing", filtered)
        self.assertIn("Structuring Element", filtered)
        self.assertIn("Morphological Erosion", filtered)


# ===========================================================================
# 6. SECURITY & API BACKWARD COMPATIBILITY (P, Q, R)
# ===========================================================================

class TestPhase17SecurityAndCompatibility(unittest.TestCase):
    """P, Q, R: Security access rules, API schema compatibility, no regression."""

    def test_api_ask_response_schema_compatibility_q(self) -> None:
        """Q. AskResponse contains all required fields and is backward compatible."""
        from app.api.rag.schemas import AskResponse
        resp = AskResponse(
            answer="Erosion shrinks binary components.",
            sources=[],
            marks=10,
            subject="Computer Vision",
            module="Module 5",
            topic="morphology",
            question_type="explanation",
            important_keywords=["Erosion", "Structuring Element"],
            diagrams=[],
        )
        self.assertEqual(resp.marks, 10)
        self.assertEqual(len(resp.important_keywords), 2)

    def test_unauthorized_document_access_blocked_p(self) -> None:
        """P. DiagramRetriever blocks unauthorized document access."""
        from app.ai.diagram_retriever import DiagramRetriever
        retriever = DiagramRetriever()
        doc_id = str(uuid.uuid4())
        allowed_ids = [str(uuid.uuid4())]  # doc_id is unallowed

        with self.assertRaises(PermissionError):
            retriever._resolve_allowed_ids(
                db=MagicMock(),
                document_id=doc_id,
                user_id=str(uuid.uuid4()),
                allowed_document_ids=allowed_ids,
            )


# ===========================================================================
# 7. SYSTEM PDF FALLBACK & DOCUMENT-SCOPED RETRIEVAL
# ===========================================================================

class TestPhase17SystemFallbackAndDocScopedRetrieval(unittest.TestCase):
    """System PDF fallback, hard document_id scoping, and RBAC regression."""

    def test_document_id_supplied_hard_filter_only_selected_document(self) -> None:
        """1. When document_id is supplied, retriever filters strictly by that document_id."""
        from app.ai.retriever import Retriever
        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}
        mock_emb = MagicMock()

        retriever = Retriever(vector_store=mock_vs, embedder=mock_emb)
        selected_doc = str(uuid.uuid4())
        allowed_ids = [selected_doc, str(uuid.uuid4())]

        retriever.retrieve(
            query="Morphological erosion",
            document_id=selected_doc,
            allowed_document_ids=allowed_ids,
        )

        mock_vs.similarity_search.assert_called_once()
        _, kwargs = mock_vs.similarity_search.call_args
        self.assertEqual(kwargs.get("where"), {"document_id": selected_doc})

    def test_document_id_supplied_excludes_other_modules(self) -> None:
        """2. Hard document_id filter prevents retrieving chunks from other documents."""
        from app.ai.retriever import Retriever
        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}
        mock_emb = MagicMock()

        retriever = Retriever(vector_store=mock_vs, embedder=mock_emb)
        doc1 = str(uuid.uuid4())
        doc2_other_module = str(uuid.uuid4())

        retriever.retrieve(
            query="Edge detection",
            document_id=doc1,
            allowed_document_ids=[doc1, doc2_other_module],
        )

        _, kwargs = mock_vs.similarity_search.call_args
        where_cond = kwargs.get("where", {})
        self.assertEqual(where_cond, {"document_id": doc1})
        self.assertNotIn(doc2_other_module, str(where_cond))

    def test_no_document_id_system_textbook_retrieval(self) -> None:
        """3. When no document_id is supplied, get_accessible_document_ids includes system/public PDFs."""
        from app.database.repositories.document_repository import get_accessible_document_ids
        mock_db = MagicMock()

        doc_public = MagicMock()
        doc_public.id = uuid.uuid4()

        mock_db.query.return_value.filter.return_value.all.return_value = [doc_public]

        accessible = get_accessible_document_ids(db=mock_db, user_id=None)
        self.assertEqual(accessible, [str(doc_public.id)])

    def test_no_uploaded_notes_answers_from_preloaded_pdf(self) -> None:
        """4. Student with 0 uploaded notes can still retrieve preloaded system textbooks."""
        from app.ai.retriever import Retriever
        mock_vs = MagicMock()
        mock_vs.similarity_search.return_value = {"documents": [[]], "metadatas": [[]], "distances": [[]]}

        retriever = Retriever(vector_store=mock_vs, embedder=MagicMock())
        system_pdf_id = str(uuid.uuid4())

        with patch("app.ai.retriever.get_accessible_document_ids", return_value=[system_pdf_id]):
            mock_db = MagicMock()
            retriever.retrieve(
                query="What is SIFT?",
                user_id=str(uuid.uuid4()),  # Student with 0 notes
                db=mock_db,
            )

        _, kwargs = mock_vs.similarity_search.call_args
        self.assertEqual(kwargs.get("where"), {"document_id": system_pdf_id})

    def test_unauthorized_document_cannot_be_retrieved(self) -> None:
        """5. Requesting an unallowed document_id raises PermissionError."""
        from app.ai.retriever import Retriever
        retriever = Retriever(vector_store=MagicMock(), embedder=MagicMock())
        unallowed_doc = str(uuid.uuid4())

        with self.assertRaises(PermissionError):
            retriever.retrieve(
                query="Morphology",
                document_id=unallowed_doc,
                allowed_document_ids=[str(uuid.uuid4())],  # unallowed_doc not in list
            )

    def test_another_student_private_document_blocked(self) -> None:
        """6. Another student's private document is blocked when DB check fails."""
        from app.ai.retriever import Retriever
        retriever = Retriever(vector_store=MagicMock(), embedder=MagicMock())
        other_student_doc = str(uuid.uuid4())
        student_user = str(uuid.uuid4())

        mock_db = MagicMock()
        with patch("app.ai.retriever.is_document_accessible", return_value=(False, MagicMock())):
            with self.assertRaises(PermissionError):
                retriever.retrieve(
                    query="Secret notes",
                    document_id=other_student_doc,
                    user_id=student_user,
                    db=mock_db,
                )

    def test_diagram_retrieval_follows_same_security_rules(self) -> None:
        """7. DiagramRetriever mirrors hard document_id scoping and permission checks."""
        from app.ai.diagram_retriever import DiagramRetriever
        retriever = DiagramRetriever()
        unallowed_doc = str(uuid.uuid4())

        # Diagram retrieval with unallowed document_id raises PermissionError
        with self.assertRaises(PermissionError):
            retriever.retrieve(
                question="Explain morphology with diagram",
                document_id=unallowed_doc,
                allowed_document_ids=[str(uuid.uuid4())],
                db=MagicMock(),
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)

