"""
tests/test_phase12.py
---------------------

Phase 12 test suite for EDU VISION.

Covers:
  A. PDF extraction
  B. Text cleaning (loader internals)
  C. Chunking quality
  D. Metadata preservation
  E. ChromaDB store / search / delete
  F. Retriever security behaviour
  G. RAG pipeline integration

All tests use mocks or in-memory fakes so they run without a live
PostgreSQL database, Ollama, or ChromaDB instance.
"""

from __future__ import annotations

import io
import tempfile
import unittest
import uuid
from pathlib import Path
from typing import List
from unittest.mock import MagicMock, patch

from langchain_core.documents import Document


# ---------------------------------------------------------------------------
# Helpers - build minimal in-memory test PDFs with PyMuPDF (fitz)
# ---------------------------------------------------------------------------

def _build_watermark_only_pdf(pages: int = 3) -> bytes:
    """Return a PDF whose every page contains only repeated 'LearnWithEngineers' text."""
    import fitz

    pdf = fitz.open()
    for _ in range(pages):
        page = pdf.new_page()
        for y in [100, 300, 500]:
            page.insert_text((50, y), "LearnWithEngineers")
            page.insert_text((300, y), "L")
    buf = io.BytesIO()
    pdf.save(buf)
    return buf.getvalue()


def _build_educational_pdf(content_pages: list) -> bytes:
    """Return a PDF where each page carries real educational text with a watermark line at the top."""
    import fitz

    pdf = fitz.open()
    for page_text in content_pages:
        page = pdf.new_page()
        page.insert_text((50, 30), "LearnWithEngineers")
        page.insert_text((50, 80), page_text)
    buf = io.BytesIO()
    pdf.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# A. PDF extraction
# ---------------------------------------------------------------------------

class TestPDFExtraction(unittest.TestCase):
    """A. PDF extraction tests."""

    def _write_temp_pdf(self, data: bytes) -> Path:
        tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp.write(data)
        tmp.flush()
        tmp.close()
        return Path(tmp.name)

    def test_educational_pdf_loads_pages(self) -> None:
        """A1. Real educational content pages are loaded."""
        from app.ai.loader import load_pdf

        content = [
            "What is Computer Vision? Computer Vision is a field of AI that enables machines to interpret images.",
            "Image processing involves analysing digital images to extract meaningful information.",
            "Feature extraction identifies relevant patterns in images for object recognition tasks.",
        ]
        pdf_data = _build_educational_pdf(content)
        pdf_path = self._write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            self.assertGreater(len(docs), 0, "Should return at least one page Document")
        finally:
            pdf_path.unlink(missing_ok=True)

    def test_source_metadata_present(self) -> None:
        """A2. Every Document has a 'source' metadata field."""
        from app.ai.loader import load_pdf

        content = [
            "Convolutional neural networks are a type of deep learning model used for image recognition tasks.",
        ]
        pdf_data = _build_educational_pdf(content)
        pdf_path = self._write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            for doc in docs:
                self.assertIn("source", doc.metadata)
                self.assertEqual(doc.metadata["source"], pdf_path.name)
        finally:
            pdf_path.unlink(missing_ok=True)

    def test_page_metadata_present(self) -> None:
        """A3. Every Document has a 'page' metadata field."""
        from app.ai.loader import load_pdf

        content = [
            "Edge detection is a technique to identify boundaries of objects in an image using gradient methods.",
            "Histogram equalisation improves contrast by redistributing pixel intensity values across the range.",
        ]
        pdf_data = _build_educational_pdf(content)
        pdf_path = self._write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            for doc in docs:
                self.assertIn("page", doc.metadata)
                self.assertIsInstance(doc.metadata["page"], int)
                self.assertGreater(doc.metadata["page"], 0)
        finally:
            pdf_path.unlink(missing_ok=True)

    def test_document_id_metadata_preserved(self) -> None:
        """A4. document_id passed to load_pdf appears in every Document's metadata."""
        from app.ai.loader import load_pdf

        content = [
            "Object detection algorithms like YOLO perform real-time identification of objects within images.",
        ]
        pdf_data = _build_educational_pdf(content)
        pdf_path = self._write_temp_pdf(pdf_data)
        doc_id = uuid.uuid4()

        try:
            docs = load_pdf(pdf_path, document_id=doc_id)
            for doc in docs:
                self.assertIn("document_id", doc.metadata)
                self.assertEqual(doc.metadata["document_id"], str(doc_id))
        finally:
            pdf_path.unlink(missing_ok=True)

    def test_watermark_only_pdf_returns_empty_list(self) -> None:
        """A5. A PDF containing only watermark text returns no usable Documents."""
        from app.ai.loader import load_pdf

        pdf_data = _build_watermark_only_pdf(pages=5)
        pdf_path = self._write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            self.assertEqual(
                len(docs),
                0,
                "Watermark-only PDF should produce 0 Documents after cleaning",
            )
        finally:
            pdf_path.unlink(missing_ok=True)

    def test_missing_pdf_raises_file_not_found(self) -> None:
        """A6. load_pdf raises FileNotFoundError for non-existent paths."""
        from app.ai.loader import load_pdf

        with self.assertRaises(FileNotFoundError):
            load_pdf(Path("/nonexistent/path/file.pdf"))


# ---------------------------------------------------------------------------
# B. Text cleaning (loader internals)
# ---------------------------------------------------------------------------

class TestTextCleaning(unittest.TestCase):
    """B. Text cleaning tests."""

    def test_watermark_line_is_filtered(self) -> None:
        """B1. LearnWithEngineers is recognised as a watermark-only line."""
        from app.ai.loader import _is_watermark_only_line

        self.assertTrue(_is_watermark_only_line("LearnWithEngineers"))
        self.assertTrue(_is_watermark_only_line("learnwithengineers"))
        self.assertTrue(_is_watermark_only_line("Learn With Engineers"))

    def test_single_char_residual_is_filtered(self) -> None:
        """B2. Single-character residuals like 'L' are treated as noise."""
        from app.ai.loader import _is_watermark_only_line

        self.assertTrue(_is_watermark_only_line("L"))
        self.assertTrue(_is_watermark_only_line("A"))

    def test_educational_content_is_preserved(self) -> None:
        """B3. Real educational text lines are NOT filtered."""
        from app.ai.loader import _is_watermark_only_line

        educational_lines = [
            "Computer Vision is a field of artificial intelligence.",
            "1. What is edge detection? Explain with examples.",
            "Convolutional Neural Networks consist of multiple layers.",
            "Answer: A histogram is a graphical representation of data.",
        ]
        for line in educational_lines:
            self.assertFalse(
                _is_watermark_only_line(line),
                "Expected '{}' to be preserved, but it was filtered.".format(line),
            )

    def test_empty_line_is_not_watermark(self) -> None:
        """B4. Empty/blank lines are NOT treated as watermark lines."""
        from app.ai.loader import _is_watermark_only_line

        self.assertFalse(_is_watermark_only_line(""))
        self.assertFalse(_is_watermark_only_line("   "))

    def test_repeated_header_detection(self) -> None:
        """B5. Lines appearing at the top of many pages are detected as headers."""
        from app.ai.loader import _find_repeated_headers_footers

        pages = [
            ["LearnWithEngineers", "Chapter 1: Computer Vision basics and fundamentals"],
            ["LearnWithEngineers", "Image processing fundamentals and core techniques used"],
            ["LearnWithEngineers", "Feature extraction methods in modern computer vision"],
            ["LearnWithEngineers", "Object recognition using deep learning architectures"],
        ]
        repeated = _find_repeated_headers_footers(pages)
        self.assertIn(
            "LearnWithEngineers",
            repeated,
            "LearnWithEngineers should be detected as a repeated header",
        )

    def test_educational_lines_not_flagged_as_headers(self) -> None:
        """B6. Unique educational content lines are NOT flagged as repeated headers."""
        from app.ai.loader import _find_repeated_headers_footers

        pages = [
            ["LearnWithEngineers", "Computer Vision processes images to extract information."],
            ["LearnWithEngineers", "Edge detection identifies object boundaries using gradients."],
            ["LearnWithEngineers", "Histogram equalisation redistributes pixel intensity values."],
        ]
        repeated = _find_repeated_headers_footers(pages)
        self.assertNotIn(
            "Computer Vision processes images to extract information.",
            repeated,
        )
        self.assertNotIn(
            "Edge detection identifies object boundaries using gradients.",
            repeated,
        )

    def test_consecutive_duplicate_lines_collapsed(self) -> None:
        """B7. Consecutive identical non-blank lines are collapsed to one."""
        from app.ai.loader import _remove_consecutive_duplicates

        lines = ["Same line", "Same line", "Same line", "Different line"]
        result = _remove_consecutive_duplicates(lines)
        self.assertEqual(result, ["Same line", "Different line"])

    def test_blank_lines_reset_consecutive_dedup(self) -> None:
        """B8. Blank lines reset consecutive dedup so content after a blank is not dropped."""
        from app.ai.loader import _remove_consecutive_duplicates

        lines = ["Content", "", "Content"]
        result = _remove_consecutive_duplicates(lines)
        self.assertEqual(result, ["Content", "", "Content"])

    def test_page_with_enough_words_passes_content_check(self) -> None:
        """B9. Pages with sufficient meaningful words pass the content check."""
        from app.ai.loader import _has_sufficient_content

        lines = [
            "Computer Vision is an interdisciplinary field of artificial intelligence.",
            "It deals with processing and analysing images to extract meaningful information.",
        ]
        self.assertTrue(_has_sufficient_content(lines))

    def test_page_with_few_words_fails_content_check(self) -> None:
        """B10. Pages with fewer than _MIN_MEANINGFUL_WORDS fail the content check."""
        from app.ai.loader import _has_sufficient_content

        lines = ["L", "L", "L"]
        self.assertFalse(_has_sufficient_content(lines))


# ---------------------------------------------------------------------------
# C. Chunking quality
# ---------------------------------------------------------------------------

class TestChunkingQuality(unittest.TestCase):
    """C. Chunking quality tests."""

    def _make_docs(self, texts, doc_id=None):
        return [
            Document(
                page_content=t,
                metadata={
                    "source": "test.pdf",
                    "page": i + 1,
                    "document_id": doc_id or str(uuid.uuid4()),
                },
            )
            for i, t in enumerate(texts)
        ]

    def test_chunks_generated_from_content(self) -> None:
        """C1. Meaningful documents produce non-empty chunk list."""
        from app.ai.splitter import DocumentSplitter

        docs = self._make_docs([
            "Computer Vision is a field of AI that enables machines to interpret visual information. "
            "It uses deep learning models such as CNNs to process images. Applications include "
            "object detection, facial recognition, medical imaging, and autonomous driving.",
        ])
        splitter = DocumentSplitter()
        chunks = splitter.split_documents(docs)
        self.assertGreater(len(chunks), 0)

    def test_chunks_contain_meaningful_text(self) -> None:
        """C2. Every chunk has more than trivially short content."""
        from app.ai.splitter import DocumentSplitter

        docs = self._make_docs([
            "Convolutional Neural Networks use convolutional layers to automatically and adaptively "
            "learn spatial hierarchies of features from input images through backpropagation.",
        ])
        splitter = DocumentSplitter()
        chunks = splitter.split_documents(docs)
        for chunk in chunks:
            self.assertGreater(
                len(chunk.page_content.strip()),
                10,
                "Each chunk should have more than 10 characters of content",
            )

    def test_noise_only_document_produces_no_chunks(self) -> None:
        """C3. A document consisting only of single-char tokens produces no valid chunks."""
        from app.ai.splitter import DocumentSplitter

        docs = self._make_docs(["L\nL\nL\nL\nL"])
        splitter = DocumentSplitter()
        chunks = splitter.split_documents(docs)
        self.assertEqual(
            len(chunks),
            0,
            "Noise-only document should not produce any valid chunks",
        )

    def test_empty_document_list_returns_empty(self) -> None:
        """C4. Empty input produces empty output."""
        from app.ai.splitter import DocumentSplitter

        splitter = DocumentSplitter()
        self.assertEqual(splitter.split_documents([]), [])


# ---------------------------------------------------------------------------
# D. Metadata preservation through splitter
# ---------------------------------------------------------------------------

class TestMetadataPreservation(unittest.TestCase):
    """D. Metadata preservation tests."""

    def test_document_id_survives_splitting(self) -> None:
        """D1. document_id metadata is present on every chunk after splitting."""
        from app.ai.splitter import DocumentSplitter

        doc_id = str(uuid.uuid4())
        doc = Document(
            page_content=(
                "Edge detection algorithms such as Canny, Sobel, and Prewitt identify "
                "boundaries within images by computing intensity gradients. These techniques "
                "are fundamental to image processing pipelines used in computer vision systems."
            ),
            metadata={"source": "lecture.pdf", "page": 3, "document_id": doc_id},
        )
        splitter = DocumentSplitter()
        chunks = splitter.split_documents([doc])
        self.assertGreater(len(chunks), 0)
        for chunk in chunks:
            self.assertEqual(chunk.metadata.get("document_id"), doc_id)

    def test_source_survives_splitting(self) -> None:
        """D2. 'source' metadata is present on every chunk after splitting."""
        from app.ai.splitter import DocumentSplitter

        doc = Document(
            page_content=(
                "Image segmentation divides a digital image into multiple segments to simplify "
                "the representation of an image into something more meaningful and easier to analyse."
            ),
            metadata={"source": "textbook.pdf", "page": 5, "document_id": str(uuid.uuid4())},
        )
        splitter = DocumentSplitter()
        chunks = splitter.split_documents([doc])
        for chunk in chunks:
            self.assertEqual(chunk.metadata.get("source"), "textbook.pdf")

    def test_page_number_survives_splitting(self) -> None:
        """D3. 'page' metadata is present on every chunk after splitting."""
        from app.ai.splitter import DocumentSplitter

        doc = Document(
            page_content=(
                "Optical flow describes the pattern of apparent motion of image objects between "
                "consecutive frames caused by the movement of the object or camera in the scene."
            ),
            metadata={"source": "notes.pdf", "page": 7, "document_id": str(uuid.uuid4())},
        )
        splitter = DocumentSplitter()
        chunks = splitter.split_documents([doc])
        for chunk in chunks:
            self.assertIn("page", chunk.metadata)


# ---------------------------------------------------------------------------
# E. VectorStore (ChromaDB wrapper)
# ---------------------------------------------------------------------------

class TestVectorStore(unittest.TestCase):
    """E. VectorStore tests using an isolated in-memory collection."""

    def setUp(self) -> None:
        import chromadb
        self.chroma_client = chromadb.EphemeralClient()
        self.collection_name = "test_{}".format(uuid.uuid4().hex)

    def _make_store(self):
        from app.ai.vector_store import VectorStore
        from app.ai.vector_store.chroma_store import ChromaVectorStore
        chroma_store = ChromaVectorStore.__new__(ChromaVectorStore)
        chroma_store.persist_directory = None
        chroma_store.collection_name = self.collection_name
        chroma_store.client = self.chroma_client
        chroma_store.collection = self.chroma_client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "test", "hnsw:space": "cosine"},
        )
        store = VectorStore.__new__(VectorStore)
        store._store = chroma_store
        return store

    def _make_chunks(self, doc_id, n=3):
        texts = [
            "Computer Vision enables machines to interpret visual data from the world.",
            "Convolutional Neural Networks learn spatial hierarchies from pixel data.",
            "Object detection identifies and locates objects within digital images accurately.",
        ]
        return [
            Document(
                page_content=texts[i % len(texts)],
                metadata={"source": "test.pdf", "page": i + 1, "document_id": doc_id},
            )
            for i in range(n)
        ]

    def _fake_embeddings(self, n):
        return [[float(i)] * 384 for i in range(n)]

    def test_add_and_count_documents(self) -> None:
        """E1. Documents can be stored and count() reflects them."""
        store = self._make_store()
        doc_id = str(uuid.uuid4())
        chunks = self._make_chunks(doc_id, n=3)
        embeddings = self._fake_embeddings(3)

        store.add_documents(chunks, embeddings, document_id=doc_id)
        self.assertEqual(store.count(), 3)

    def test_similarity_search_returns_results(self) -> None:
        """E2. similarity_search returns results after indexing."""
        store = self._make_store()
        doc_id = str(uuid.uuid4())
        chunks = self._make_chunks(doc_id, n=2)
        embeddings = self._fake_embeddings(2)

        store.add_documents(chunks, embeddings, document_id=doc_id)

        results = store.similarity_search([0.5] * 384, k=2)
        docs_returned = results.get("documents", [[]])[0]
        self.assertGreater(len(docs_returned), 0)

    def test_document_id_filter_works(self) -> None:
        """E3. similarity_search with document_id where-filter only returns that doc's chunks."""
        store = self._make_store()

        doc_a = str(uuid.uuid4())
        doc_b = str(uuid.uuid4())

        chunks_a = self._make_chunks(doc_a, n=2)
        chunks_b = self._make_chunks(doc_b, n=2)

        store.add_documents(chunks_a, self._fake_embeddings(2), document_id=doc_a)
        store.add_documents(chunks_b, [[99.0] * 384, [98.0] * 384], document_id=doc_b)

        results = store.similarity_search(
            [0.0] * 384, k=10, where={"document_id": doc_a}
        )
        metadatas = results.get("metadatas", [[]])[0]
        for m in metadatas:
            self.assertEqual(m["document_id"], doc_a)

    def test_delete_document_removes_chunks(self) -> None:
        """E4. delete_document removes all chunks for that document_id."""
        store = self._make_store()
        doc_id = str(uuid.uuid4())
        chunks = self._make_chunks(doc_id, n=3)
        embeddings = self._fake_embeddings(3)

        store.add_documents(chunks, embeddings, document_id=doc_id)
        self.assertEqual(store.count(), 3)

        store.delete_document(doc_id)
        self.assertEqual(store.count(), 0)

    def test_metadata_document_id_stored_as_string(self) -> None:
        """E5. document_id is stored as string in ChromaDB metadata."""
        store = self._make_store()
        doc_id = uuid.uuid4()
        chunks = self._make_chunks(str(doc_id), n=1)
        embeddings = self._fake_embeddings(1)

        store.add_documents(chunks, embeddings, document_id=doc_id)

        results = store.similarity_search([0.0] * 384, k=1)
        metadatas = results.get("metadatas", [[]])[0]
        self.assertEqual(metadatas[0]["document_id"], str(doc_id))


# ---------------------------------------------------------------------------
# F. Retriever security
# ---------------------------------------------------------------------------

class TestRetrieverSecurity(unittest.TestCase):
    """F. Retriever security / access-control tests (Phase 10 regression)."""

    def setUp(self) -> None:
        self.mock_vector_store = MagicMock()
        self.mock_embedder = MagicMock()
        self.mock_embedder.embed_query.return_value = [0.1] * 384
        self.mock_vector_store.similarity_search.return_value = {
            "documents": [["Chunk content"]],
            "metadatas": [[{"page": 1, "source": "test.pdf", "document_id": "abc"}]],
            "distances": [[0.1]],
        }

        from app.ai.retriever import Retriever
        self.retriever = Retriever(
            vector_store=self.mock_vector_store,
            embedder=self.mock_embedder,
        )

        self.student_a = uuid.uuid4()
        self.student_b = uuid.uuid4()
        self.doc_a = uuid.uuid4()
        self.doc_b = uuid.uuid4()

    def test_allowed_document_ids_filters_correctly(self) -> None:
        """F1. Retriever respects allowed_document_ids list."""
        results = self.retriever.retrieve(
            query="Computer Vision",
            document_id=self.doc_a,
            allowed_document_ids=[self.doc_a, self.doc_b],
        )
        self.assertEqual(len(results), 1)
        self.mock_vector_store.similarity_search.assert_called_once_with(
            query_embedding=[0.1] * 384,
            k=5,
            where={"document_id": str(self.doc_a)},
        )

    def test_disallowed_document_id_raises_permission_error(self) -> None:
        """F2. Access to a document not in allowed_document_ids raises PermissionError."""
        other_doc = uuid.uuid4()
        with self.assertRaises(PermissionError):
            self.retriever.retrieve(
                query="Secret notes",
                document_id=other_doc,
                allowed_document_ids=[self.doc_a],
            )

    def test_empty_allowed_ids_returns_empty_list(self) -> None:
        """F3. Empty allowed_document_ids returns [] without hitting ChromaDB."""
        results = self.retriever.retrieve(
            query="Anything",
            allowed_document_ids=[],
        )
        self.assertEqual(results, [])
        self.mock_vector_store.similarity_search.assert_not_called()

    def test_db_based_private_document_access(self) -> None:
        """F4. Student can access their own private document via DB session."""
        mock_db = MagicMock()
        mock_doc = MagicMock()
        mock_doc.id = self.doc_a
        mock_doc.owner_id = self.student_a
        mock_doc.visibility = "private"
        mock_db.query.return_value.filter.return_value.first.return_value = mock_doc

        results = self.retriever.retrieve(
            query="What is Computer Vision?",
            document_id=self.doc_a,
            user_id=self.student_a,
            db=mock_db,
        )
        self.assertEqual(len(results), 1)

    def test_db_based_private_document_blocked_for_other_student(self) -> None:
        """F5. Student B is blocked from Student A's private document."""
        mock_db = MagicMock()
        mock_doc = MagicMock()
        mock_doc.id = self.doc_b
        mock_doc.owner_id = self.student_b
        mock_doc.visibility = "private"
        mock_db.query.return_value.filter.return_value.first.return_value = mock_doc

        with self.assertRaises(PermissionError):
            self.retriever.retrieve(
                query="Private notes",
                document_id=self.doc_b,
                user_id=self.student_a,
                db=mock_db,
            )

    def test_nonexistent_document_raises_value_error(self) -> None:
        """F6. Querying a non-existent document_id raises ValueError."""
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = None

        with self.assertRaises(ValueError):
            self.retriever.retrieve(
                query="Does not exist",
                document_id=uuid.uuid4(),
                user_id=self.student_a,
                db=mock_db,
            )

    def test_retrieval_without_filters_passes_no_where_clause(self) -> None:
        """F7. Retrieval with no filters passes where=None to ChromaDB."""
        results = self.retriever.retrieve(query="General query", top_k=3)
        self.mock_vector_store.similarity_search.assert_called_once_with(
            query_embedding=[0.1] * 384,
            k=3,
            where=None,
        )
        self.assertEqual(len(results), 1)


# ---------------------------------------------------------------------------
# G. RAG pipeline integration
# ---------------------------------------------------------------------------

class TestRAGPipeline(unittest.TestCase):
    """G. RAG pipeline integration tests."""

    @patch("app.ai.rag_pipeline.Generator")
    @patch("app.ai.rag_pipeline.Retriever")
    def test_ask_returns_answer_and_sources(self, mock_retriever_cls, mock_generator_cls):
        """G1. ask() returns answer and populated sources list."""
        from app.ai.rag_pipeline import RAGPipeline

        mock_retriever = MagicMock()
        mock_generator = MagicMock()
        mock_retriever_cls.return_value = mock_retriever
        mock_generator_cls.return_value = mock_generator

        doc_id = str(uuid.uuid4())
        mock_retriever.retrieve.return_value = [
            {
                "content": "Computer Vision enables machines to see and interpret visual data.",
                "metadata": {"source": "cv.pdf", "page": 1, "document_id": doc_id},
                "score": 0.92,
            }
        ]
        mock_generator.generate.return_value = "Computer Vision is a branch of AI."

        pipeline = RAGPipeline()
        result = pipeline.ask(question="What is Computer Vision?")

        self.assertIn("answer", result)
        self.assertIn("sources", result)
        self.assertEqual(result["answer"], "Computer Vision is a branch of AI.")
        self.assertEqual(len(result["sources"]), 1)
        self.assertEqual(result["sources"][0]["source"], "cv.pdf")
        self.assertEqual(result["sources"][0]["page"], 1)
        self.assertEqual(result["sources"][0]["document_id"], doc_id)

    @patch("app.ai.rag_pipeline.Generator")
    @patch("app.ai.rag_pipeline.Retriever")
    def test_ask_with_no_context_returns_fallback(self, mock_retriever_cls, mock_generator_cls):
        """G2. ask() returns fallback message when no chunks are retrieved."""
        from app.ai.rag_pipeline import RAGPipeline

        mock_retriever = MagicMock()
        mock_generator = MagicMock()
        mock_retriever_cls.return_value = mock_retriever
        mock_generator_cls.return_value = mock_generator

        mock_retriever.retrieve.return_value = []

        pipeline = RAGPipeline()
        result = pipeline.ask(question="What is quantum entanglement?")

        self.assertIn("couldn't find", result["answer"].lower())
        self.assertEqual(result["sources"], [])

    @patch("app.ai.rag_pipeline.Generator")
    @patch("app.ai.rag_pipeline.Retriever")
    def test_ask_permission_error_propagates(self, mock_retriever_cls, mock_generator_cls):
        """G3. PermissionError from retriever propagates through the pipeline."""
        from app.ai.rag_pipeline import RAGPipeline

        mock_retriever = MagicMock()
        mock_generator = MagicMock()
        mock_retriever_cls.return_value = mock_retriever
        mock_generator_cls.return_value = mock_generator

        mock_retriever.retrieve.side_effect = PermissionError("Access denied")

        pipeline = RAGPipeline()
        with self.assertRaises(PermissionError):
            pipeline.ask(question="Private content", document_id=uuid.uuid4())

    @patch("app.ai.rag_pipeline.Generator")
    @patch("app.ai.rag_pipeline.Retriever")
    def test_sources_contain_document_id(self, mock_retriever_cls, mock_generator_cls):
        """G4. Sources in ask() response always contain document_id."""
        from app.ai.rag_pipeline import RAGPipeline

        mock_retriever = MagicMock()
        mock_generator = MagicMock()
        mock_retriever_cls.return_value = mock_retriever
        mock_generator_cls.return_value = mock_generator

        doc_id = str(uuid.uuid4())
        mock_retriever.retrieve.return_value = [
            {
                "content": "Feature extraction detects relevant patterns in images.",
                "metadata": {"source": "cv.pdf", "page": 2, "document_id": doc_id},
                "score": 0.88,
            }
        ]
        mock_generator.generate.return_value = "Feature extraction is key."

        pipeline = RAGPipeline()
        result = pipeline.ask(question="What is feature extraction?")

        source = result["sources"][0]
        self.assertIn("document_id", source)
        self.assertEqual(source["document_id"], doc_id)


if __name__ == "__main__":
    unittest.main()
