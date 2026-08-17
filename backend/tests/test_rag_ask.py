"""
tests/test_rag_ask.py
---------------------

Unit and API tests for Authenticated RAG Question API (Phase 11).
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch
import uuid

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.rag.schemas import AskRequest, AskResponse, AskSourceResponse
from app.api.rag.service import RAGService
from app.main import app


class TestPhase11RAGAsk(unittest.TestCase):
    """
    Test suite for Phase 11 RAG Ask API and Service.
    """

    def setUp(self) -> None:
        self.student_id = uuid.uuid4()
        self.student_b_id = uuid.uuid4()
        self.teacher_id = uuid.uuid4()

        self.doc_own_id = uuid.uuid4()
        self.doc_teacher_shared_id = uuid.uuid4()
        self.doc_unauthorized_id = uuid.uuid4()

        self.mock_user = MagicMock()
        self.mock_user.id = self.student_id
        self.mock_user.is_active = True

        self.mock_db = MagicMock()

    # -----------------------------------------------------------------
    # Service Layer Tests
    # -----------------------------------------------------------------

    @patch("app.api.rag.service.RAGPipeline")
    def test_service_successful_answer_generation(self, mock_pipeline_cls: MagicMock) -> None:
        """
        1. Successful answer generation with retrieved sources.
        """
        mock_pipeline_instance = MagicMock()
        mock_pipeline_cls.return_value = mock_pipeline_instance

        mock_pipeline_instance.ask.return_value = {
            "answer": "Convolutional Neural Networks excel at image processing.",
            "sources": [
                {
                    "source": "lecture1.pdf",
                    "page": 5,
                    "document_id": str(self.doc_own_id),
                    "score": 0.89,
                }
            ],
            "document_id": self.doc_own_id,
        }

        service = RAGService()
        response = service.ask(
            question="What are CNNs used for?",
            document_id=self.doc_own_id,
            top_k=5,
            current_user=self.mock_user,
            db=self.mock_db,
        )

        self.assertIsInstance(response, AskResponse)
        self.assertEqual(response.answer, "Convolutional Neural Networks excel at image processing.")
        self.assertEqual(len(response.sources), 1)
        self.assertEqual(response.sources[0].source, "lecture1.pdf")
        self.assertEqual(response.sources[0].page, 5)
        self.assertEqual(response.sources[0].document_id, str(self.doc_own_id))
        self.assertEqual(response.sources[0].score, 0.89)
        self.assertEqual(response.document_id, self.doc_own_id)

    @patch("app.api.rag.service.RAGPipeline")
    def test_service_no_relevant_context(self, mock_pipeline_cls: MagicMock) -> None:
        """
        2. Insufficient context returned when no chunks match.
        """
        mock_pipeline_instance = MagicMock()
        mock_pipeline_cls.return_value = mock_pipeline_instance

        mock_pipeline_instance.ask.return_value = {
            "answer": "I couldn't find the answer in the uploaded study material.",
            "sources": [],
            "document_id": None,
        }

        service = RAGService()
        response = service.ask(
            question="Quantum physics principles?",
            top_k=5,
            current_user=self.mock_user,
            db=self.mock_db,
        )

        self.assertEqual(response.answer, "I couldn't find the answer in the uploaded study material.")
        self.assertEqual(response.sources, [])
        self.assertIsNone(response.document_id)

    @patch("app.api.rag.service.RAGPipeline")
    def test_service_unauthorized_document_access(self, mock_pipeline_cls: MagicMock) -> None:
        """
        3. Unauthorized document access raises HTTP 403 Forbidden.
        """
        mock_pipeline_instance = MagicMock()
        mock_pipeline_cls.return_value = mock_pipeline_instance
        mock_pipeline_instance.ask.side_effect = PermissionError("Access denied to document")

        service = RAGService()
        with self.assertRaises(HTTPException) as ctx:
            service.ask(
                question="Private notes",
                document_id=self.doc_unauthorized_id,
                current_user=self.mock_user,
                db=self.mock_db,
            )

        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("Access denied", ctx.exception.detail)

    @patch("app.api.rag.service.RAGPipeline")
    def test_service_question_without_document_id(self, mock_pipeline_cls: MagicMock) -> None:
        """
        4. Question without document_id queries all accessible documents.
        """
        mock_pipeline_instance = MagicMock()
        mock_pipeline_cls.return_value = mock_pipeline_instance
        mock_pipeline_instance.ask.return_value = {
            "answer": "General answer",
            "sources": [],
            "document_id": None,
        }

        service = RAGService()
        response = service.ask(
            question="Tell me about algorithms",
            document_id=None,
            current_user=self.mock_user,
            db=self.mock_db,
        )

        mock_pipeline_instance.ask.assert_called_once_with(
            question="Tell me about algorithms",
            top_k=5,
            document_id=None,
            user_id=self.student_id,
            db=self.mock_db,
        )
        self.assertEqual(response.answer, "General answer")

    # -----------------------------------------------------------------
    # Endpoint / Router Layer Tests
    # -----------------------------------------------------------------

    @patch("app.api.rag.router.service")
    def test_endpoint_authenticated_ask_with_specific_doc(self, mock_rag_service: MagicMock) -> None:
        """
        5. Endpoint POST /api/v1/rag/ask with specific document_id.
        """
        from app.api.auth.dependencies import get_current_active_user
        from app.database.database import get_db

        mock_rag_service.ask.return_value = AskResponse(
            answer="Specific document answer",
            sources=[
                AskSourceResponse(
                    source="chapter1.pdf",
                    page=2,
                    document_id=str(self.doc_own_id),
                    score=0.95,
                )
            ],
            document_id=self.doc_own_id,
        )

        app.dependency_overrides[get_current_active_user] = lambda: self.mock_user
        app.dependency_overrides[get_db] = lambda: self.mock_db

        try:
            client = TestClient(app)
            response = client.post(
                "/api/v1/rag/ask",
                json={
                    "question": "What is covered in chapter 1?",
                    "document_id": str(self.doc_own_id),
                    "top_k": 3,
                },
            )

            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["answer"], "Specific document answer")
            self.assertEqual(data["document_id"], str(self.doc_own_id))
            self.assertEqual(len(data["sources"]), 1)
            self.assertEqual(data["sources"][0]["source"], "chapter1.pdf")
            self.assertEqual(data["sources"][0]["score"], 0.95)

            mock_rag_service.ask.assert_called_once_with(
                question="What is covered in chapter 1?",
                document_id=self.doc_own_id,
                top_k=3,
                marks=None,
                current_user=self.mock_user,
                db=self.mock_db,
            )
        finally:
            app.dependency_overrides.clear()


if __name__ == "__main__":
    unittest.main()
