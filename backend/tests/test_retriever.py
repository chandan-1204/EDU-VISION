"""
tests/test_retriever.py
------------------------

Unit tests for Document-Aware RAG Retrieval (Phase 10).
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch
import uuid

from app.ai.retriever import Retriever


class TestDocumentAwareRetriever(unittest.TestCase):
    """
    Test suite for Document-Aware RAG Retriever.
    """

    def setUp(self) -> None:
        self.mock_vector_store = MagicMock()
        self.mock_embedder = MagicMock()

        self.mock_embedder.embed_query.return_value = [0.1] * 384
        self.mock_vector_store.similarity_search.return_value = {
            "documents": [["Chunk content 1", "Chunk content 2"]],
            "metadatas": [[{"page": 1, "source": "test.pdf"}, {"page": 2, "source": "test.pdf"}]],
            "distances": [[0.1, 0.2]],
        }

        self.retriever = Retriever(
            vector_store=self.mock_vector_store,
            embedder=self.mock_embedder,
        )

        self.student_a_id = uuid.uuid4()
        self.student_b_id = uuid.uuid4()
        self.teacher_id = uuid.uuid4()

        self.doc_student_a_private = uuid.uuid4()
        self.doc_student_b_private = uuid.uuid4()
        self.doc_teacher_shared = uuid.uuid4()

    def test_student_retrieving_own_private_document(self) -> None:
        """
        1. Student A retrieves own private document -> Success.
        """
        mock_db = MagicMock()
        mock_doc = MagicMock()
        mock_doc.id = self.doc_student_a_private
        mock_doc.owner_id = self.student_a_id
        mock_doc.visibility = "private"

        mock_db.query.return_value.filter.return_value.first.return_value = mock_doc

        results = self.retriever.retrieve(
            query="What is Machine Learning?",
            document_id=self.doc_student_a_private,
            user_id=self.student_a_id,
            db=mock_db,
        )

        self.assertEqual(len(results), 2)
        self.mock_vector_store.similarity_search.assert_called_once_with(
            query_embedding=[0.1] * 384,
            k=5,
            where={"document_id": str(self.doc_student_a_private)},
        )

    @patch("app.ai.retriever.is_document_accessible")
    def test_student_retrieving_shared_teacher_document(self, mock_accessible) -> None:
        """
        2. Student A retrieves shared teacher document -> Success.
        """
        mock_doc = MagicMock()
        mock_doc.id = self.doc_teacher_shared
        mock_doc.owner_id = self.teacher_id
        mock_doc.visibility = "shared"

        mock_accessible.return_value = (True, mock_doc)
        mock_db = MagicMock()

        results = self.retriever.retrieve(
            query="Explain Neural Networks",
            document_id=self.doc_teacher_shared,
            user_id=self.student_a_id,
            db=mock_db,
        )

        self.assertEqual(len(results), 2)
        self.mock_vector_store.similarity_search.assert_called_once_with(
            query_embedding=[0.1] * 384,
            k=5,
            where={"document_id": str(self.doc_teacher_shared)},
        )

    def test_student_blocked_from_another_student_private_document(self) -> None:
        """
        3. Student A tries retrieving Student B's private document -> PermissionError raised.
        """
        mock_db = MagicMock()
        mock_doc = MagicMock()
        mock_doc.id = self.doc_student_b_private
        mock_doc.owner_id = self.student_b_id
        mock_doc.visibility = "private"

        mock_db.query.return_value.filter.return_value.first.return_value = mock_doc

        with self.assertRaises(PermissionError):
            self.retriever.retrieve(
                query="Secret notes",
                document_id=self.doc_student_b_private,
                user_id=self.student_a_id,
                db=mock_db,
            )

    def test_retrieval_without_document_id(self) -> None:
        """
        4. Retrieval without document_id -> Returns user's private docs + shared teacher docs.
        """
        mock_db = MagicMock()
        doc_1 = MagicMock()
        doc_1.id = self.doc_student_a_private
        doc_2 = MagicMock()
        doc_2.id = self.doc_teacher_shared

        mock_db.query.return_value.filter.return_value.all.return_value = [doc_1, doc_2]

        results = self.retriever.retrieve(
            query="General course query",
            user_id=self.student_a_id,
            db=mock_db,
        )

        self.assertEqual(len(results), 2)
        self.mock_vector_store.similarity_search.assert_called_once_with(
            query_embedding=[0.1] * 384,
            k=5,
            where={
                "document_id": {
                    "$in": [
                        str(self.doc_student_a_private),
                        str(self.doc_teacher_shared),
                    ]
                }
            },
        )

    def test_empty_or_no_matching_documents(self) -> None:
        """
        5. User with no accessible documents -> Returns [] immediately.
        """
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.all.return_value = []

        new_student_id = uuid.uuid4()
        results = self.retriever.retrieve(
            query="Anything?",
            user_id=new_student_id,
            db=mock_db,
        )

        self.assertEqual(results, [])
        self.mock_vector_store.similarity_search.assert_not_called()

    def test_retrieval_from_specific_document_via_allowed_ids(self) -> None:
        """
        6. Test direct allowed_document_ids filtering.
        """
        allowed = [self.doc_student_a_private, self.doc_teacher_shared]

        results = self.retriever.retrieve(
            query="Specific query",
            document_id=self.doc_student_a_private,
            allowed_document_ids=allowed,
        )

        self.assertEqual(len(results), 2)
        self.mock_vector_store.similarity_search.assert_called_once_with(
            query_embedding=[0.1] * 384,
            k=5,
            where={"document_id": str(self.doc_student_a_private)},
        )

    def test_invalid_or_nonexistent_document_id_rejected(self) -> None:
        """
        4. An invalid/nonexistent document_id is rejected -> ValueError raised.
        """
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = None

        nonexistent_id = uuid.uuid4()

        with self.assertRaises(ValueError) as ctx:
            self.retriever.retrieve(
                query="Query for missing document",
                document_id=nonexistent_id,
                user_id=self.student_a_id,
                db=mock_db,
            )

        self.assertIn("not found", str(ctx.exception).lower())

    def test_chromadb_filtering_uses_document_id_correctly(self) -> None:
        """
        6. Verify ChromaDB filtering uses document_id metadata correctly for single and multi-doc filters.
        """
        # Test single doc filter
        self.retriever.retrieve(
            query="Single doc filter test",
            document_id=self.doc_student_a_private,
        )
        self.mock_vector_store.similarity_search.assert_called_with(
            query_embedding=[0.1] * 384,
            k=5,
            where={"document_id": str(self.doc_student_a_private)},
        )

        # Test multi doc filter
        doc_1 = uuid.uuid4()
        doc_2 = uuid.uuid4()
        self.retriever.retrieve(
            query="Multi doc filter test",
            allowed_document_ids=[doc_1, doc_2],
        )
        self.mock_vector_store.similarity_search.assert_called_with(
            query_embedding=[0.1] * 384,
            k=5,
            where={"document_id": {"$in": [str(doc_1), str(doc_2)]}},
        )

    def test_backward_compatibility(self) -> None:
        """
        7. Legacy retrieval call without db, user_id, or document_id -> No filter.
        """
        results = self.retriever.retrieve(
            query="Legacy query",
            top_k=3,
        )

        self.assertEqual(len(results), 2)
        self.mock_vector_store.similarity_search.assert_called_with(
            query_embedding=[0.1] * 384,
            k=3,
            where=None,
        )


if __name__ == "__main__":
    unittest.main()
