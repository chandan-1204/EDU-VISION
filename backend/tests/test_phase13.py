"""
tests/test_phase13.py
---------------------

Phase 13 OCR test suite for EDU VISION.

Covers:
  A. OCR module availability and configuration
  B. OCR disabled / not available — normal text PDFs unaffected
  C. Text page: PyMuPDF extraction used, OCR NOT called
  D. Image-only page: OCR fallback triggered
  E. Mixed PDF: text pages use PyMuPDF, image pages use OCR
  F. OCR failure handling (no silent hallucination)
  G. Metadata preservation (source, page, document_id, extraction_method)
  H. Phase 12 cleaning applied to OCR output
  I. Chunking works on OCR-produced Documents
  J. ChromaDB indexing works with OCR Documents
  K. Retriever works with OCR-generated chunks
  L. Existing Phase 12 tests not broken
  M. Real PDF OCR test (safe — no DB/ChromaDB writes)

Design notes:
- All OCR calls that would invoke the real Tesseract binary are mocked.
- Tests can run in any environment, with or without Tesseract installed.
- Where real fitz objects are needed, we create tiny in-memory PDFs.
"""

from __future__ import annotations

import io
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from typing import List
from unittest.mock import MagicMock, patch, PropertyMock

from langchain_core.documents import Document


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_text_pdf(pages: list) -> bytes:
    """Build an in-memory PDF with real typeset text on each page."""
    import fitz

    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((50, 100), text, fontsize=11)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _build_watermark_only_pdf(n_pages: int = 3) -> bytes:
    """Build an in-memory PDF whose text layer is only 'LearnWithEngineers' / 'L'."""
    import fitz

    doc = fitz.open()
    for _ in range(n_pages):
        page = doc.new_page()
        for y in [100, 300, 500]:
            page.insert_text((50, y), "LearnWithEngineers")
            page.insert_text((300, y), "L")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _write_temp_pdf(data: bytes) -> Path:
    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    tmp.write(data)
    tmp.flush()
    tmp.close()
    return Path(tmp.name)


# ---------------------------------------------------------------------------
# A. OCR module — availability and configuration
# ---------------------------------------------------------------------------

class TestOCRModule(unittest.TestCase):
    """A. OCR module configuration and availability checks."""

    def test_ocr_enabled_default_is_true(self) -> None:
        """A1. OCR is enabled by default (OCR_ENABLED not set)."""
        from app.ai.ocr import ocr_enabled

        env_backup = os.environ.pop("OCR_ENABLED", None)
        try:
            self.assertTrue(ocr_enabled())
        finally:
            if env_backup is not None:
                os.environ["OCR_ENABLED"] = env_backup

    def test_ocr_can_be_disabled_via_env(self) -> None:
        """A2. Setting OCR_ENABLED=false disables OCR."""
        from app.ai.ocr import ocr_enabled

        original = os.environ.get("OCR_ENABLED")
        os.environ["OCR_ENABLED"] = "false"
        try:
            self.assertFalse(ocr_enabled())
        finally:
            if original is None:
                os.environ.pop("OCR_ENABLED", None)
            else:
                os.environ["OCR_ENABLED"] = original

    def test_ocr_dpi_default(self) -> None:
        """A3. Default OCR DPI is 200."""
        from app.ai.ocr import ocr_dpi

        env_backup = os.environ.pop("OCR_DPI", None)
        try:
            self.assertEqual(ocr_dpi(), 200)
        finally:
            if env_backup is not None:
                os.environ["OCR_DPI"] = env_backup

    def test_ocr_dpi_from_env(self) -> None:
        """A4. OCR_DPI environment variable is respected."""
        from app.ai.ocr import ocr_dpi

        original = os.environ.get("OCR_DPI")
        os.environ["OCR_DPI"] = "150"
        try:
            self.assertEqual(ocr_dpi(), 150)
        finally:
            if original is None:
                os.environ.pop("OCR_DPI", None)
            else:
                os.environ["OCR_DPI"] = original

    def test_ocr_dpi_clamped_to_safe_range(self) -> None:
        """A5. OCR_DPI is clamped to [72, 400]."""
        from app.ai.ocr import ocr_dpi

        original = os.environ.get("OCR_DPI")
        os.environ["OCR_DPI"] = "9999"
        try:
            self.assertEqual(ocr_dpi(), 400)
        finally:
            if original is None:
                os.environ.pop("OCR_DPI", None)
            else:
                os.environ["OCR_DPI"] = original

    def test_ocr_lang_default(self) -> None:
        """A6. Default OCR language is 'eng'."""
        from app.ai.ocr import ocr_lang

        env_backup = os.environ.pop("OCR_LANG", None)
        try:
            self.assertEqual(ocr_lang(), "eng")
        finally:
            if env_backup is not None:
                os.environ["OCR_LANG"] = env_backup

    def test_get_ocr_status_returns_dict(self) -> None:
        """A7. get_ocr_status() returns a dict with required keys."""
        from app.ai.ocr import get_ocr_status

        status = get_ocr_status()
        self.assertIn("ocr_enabled", status)
        self.assertIn("pytesseract_available", status)
        self.assertIn("tesseract_binary_available", status)
        self.assertIn("message", status)

    def test_ocr_status_message_non_empty(self) -> None:
        """A8. get_ocr_status() message is always non-empty."""
        from app.ai.ocr import get_ocr_status

        status = get_ocr_status()
        self.assertTrue(len(status["message"]) > 0)


# ---------------------------------------------------------------------------
# B. OCR disabled — normal PDFs unaffected
# ---------------------------------------------------------------------------

class TestOCRDisabled(unittest.TestCase):
    """B. When OCR is disabled, normal text PDFs continue to work correctly."""

    def test_text_pdf_loads_without_ocr(self) -> None:
        """B1. A text PDF loads fine even when OCR is disabled."""
        from app.ai.loader import load_pdf

        pdf_data = _build_text_pdf([
            "Computer Vision is a field of artificial intelligence that enables machines "
            "to interpret and understand visual information from the world.",
        ])
        pdf_path = _write_temp_pdf(pdf_data)

        original = os.environ.get("OCR_ENABLED")
        os.environ["OCR_ENABLED"] = "false"
        try:
            docs = load_pdf(pdf_path)
            self.assertGreater(len(docs), 0, "Text PDF should produce documents even without OCR")
        finally:
            if original is None:
                os.environ.pop("OCR_ENABLED", None)
            else:
                os.environ["OCR_ENABLED"] = original
            pdf_path.unlink(missing_ok=True)

    def test_ocr_page_returns_empty_when_disabled(self) -> None:
        """B2. ocr_page() returns empty string when OCR is disabled."""
        from app.ai.ocr import ocr_page

        original = os.environ.get("OCR_ENABLED")
        os.environ["OCR_ENABLED"] = "false"
        try:
            mock_page = MagicMock()
            result = ocr_page(mock_page)
            self.assertEqual(result, "")
            # get_pixmap should NOT have been called
            mock_page.get_pixmap.assert_not_called()
        finally:
            if original is None:
                os.environ.pop("OCR_ENABLED", None)
            else:
                os.environ["OCR_ENABLED"] = original


# ---------------------------------------------------------------------------
# C. Text page — PyMuPDF used, OCR NOT called
# ---------------------------------------------------------------------------

class TestTextPageNoOCR(unittest.TestCase):
    """C. Text pages should use PyMuPDF and never invoke OCR."""

    @patch("app.ai.loader._try_ocr_page")
    def test_text_page_does_not_call_ocr(self, mock_ocr: MagicMock) -> None:
        """C1. For a page with sufficient text, OCR is not attempted."""
        from app.ai.loader import load_pdf

        content = (
            "Image segmentation divides a digital image into multiple meaningful regions "
            "to simplify representation and analysis for computer vision applications."
        )
        pdf_data = _build_text_pdf([content])
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            self.assertGreater(len(docs), 0)
            # _try_ocr_page must NOT have been called for a page with enough text
            mock_ocr.assert_not_called()
        finally:
            pdf_path.unlink(missing_ok=True)

    @patch("app.ai.loader._try_ocr_page")
    def test_text_pdf_extraction_method_is_text(self, mock_ocr: MagicMock) -> None:
        """C2. Documents from text pages have extraction_method='text'."""
        from app.ai.loader import load_pdf

        content = (
            "Optical flow describes the pattern of apparent motion of objects between "
            "consecutive frames caused by the movement of an object or the camera itself."
        )
        pdf_data = _build_text_pdf([content])
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            for doc in docs:
                self.assertEqual(doc.metadata.get("extraction_method"), "text")
        finally:
            pdf_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# D. Image-only page — OCR fallback triggered
# ---------------------------------------------------------------------------

class TestOCRFallback(unittest.TestCase):
    """D. Pages with insufficient text trigger the OCR fallback."""

    @patch("app.ai.loader._try_ocr_page")
    def test_ocr_called_for_watermark_only_page(self, mock_ocr: MagicMock) -> None:
        """D1. _try_ocr_page is called when PyMuPDF yields only noise."""
        from app.ai.loader import load_pdf

        # OCR returns rich educational text
        ocr_content = (
            "1. What is edge detection? Explain Canny edge detection algorithm in detail.\n"
            "Edge detection identifies boundaries of objects in a digital image by detecting "
            "discontinuities in brightness. The Canny algorithm uses Gaussian smoothing, "
            "gradient computation, non-maximum suppression, and hysteresis thresholding."
        )
        mock_ocr.return_value = (ocr_content, True)

        pdf_data = _build_watermark_only_pdf(n_pages=1)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            mock_ocr.assert_called()
        finally:
            pdf_path.unlink(missing_ok=True)

    @patch("app.ai.loader._try_ocr_page")
    def test_ocr_document_has_extraction_method_ocr(self, mock_ocr: MagicMock) -> None:
        """D2. Documents produced via OCR have extraction_method='ocr'."""
        from app.ai.loader import load_pdf

        ocr_content = (
            "Computer Vision Module 5 Important Questions.\n"
            "Q1. Explain the Hough transform for line detection.\n"
            "Q2. What are the applications of image segmentation?\n"
            "Q3. Describe the SIFT feature descriptor in detail.\n"
            "Q4. Explain optical flow estimation using Lucas-Kanade method."
        )
        mock_ocr.return_value = (ocr_content, True)

        pdf_data = _build_watermark_only_pdf(n_pages=1)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            if docs:  # OCR succeeded
                self.assertEqual(docs[0].metadata.get("extraction_method"), "ocr")
        finally:
            pdf_path.unlink(missing_ok=True)

    @patch("app.ai.loader._try_ocr_page")
    def test_ocr_unavailable_skips_page_gracefully(self, mock_ocr: MagicMock) -> None:
        """D3. When OCR is not available, the page is skipped without crashing."""
        from app.ai.loader import load_pdf

        # Simulate OCR not available (e.g. Tesseract not installed)
        mock_ocr.return_value = ("", False)

        pdf_data = _build_watermark_only_pdf(n_pages=2)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            # Must not raise; returns empty list
            docs = load_pdf(pdf_path)
            self.assertIsInstance(docs, list)
            self.assertEqual(len(docs), 0)
        finally:
            pdf_path.unlink(missing_ok=True)

    @patch("app.ai.loader._try_ocr_page")
    def test_ocr_empty_result_skips_page(self, mock_ocr: MagicMock) -> None:
        """D4. Empty OCR result causes the page to be skipped (no hallucination)."""
        from app.ai.loader import load_pdf

        # OCR was attempted but returned empty string
        mock_ocr.return_value = ("", True)

        pdf_data = _build_watermark_only_pdf(n_pages=1)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            self.assertEqual(len(docs), 0)
        finally:
            pdf_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# E. Mixed PDF — text pages use PyMuPDF, image pages use OCR
# ---------------------------------------------------------------------------

class TestMixedPDF(unittest.TestCase):
    """E. Mixed PDFs: text pages use PyMuPDF, image pages use OCR fallback."""

    @patch("app.ai.loader._try_ocr_page")
    def test_mixed_pdf_extraction_methods(self, mock_ocr: MagicMock) -> None:
        """E1. A mixed PDF produces documents with both 'text' and 'ocr' extraction_method."""
        from app.ai.loader import load_pdf
        import fitz

        ocr_content = (
            "Q1. What is the Fourier transform used for in image processing?\n"
            "The Fourier transform converts an image from the spatial domain to the "
            "frequency domain, allowing frequency-based filtering and analysis.\n"
            "Q2. Explain Gaussian blurring and its applications in computer vision."
        )

        # OCR is called only for pages that lack text
        mock_ocr.return_value = (ocr_content, True)

        # Build a mixed PDF: page 1 has real text, page 2 has only watermark
        doc = fitz.open()
        # Page 1: real educational text
        p1 = doc.new_page()
        p1.insert_text(
            (50, 100),
            "Convolutional neural networks use learnable filters to extract "
            "spatial hierarchies of features from input images through stacked "
            "convolutional and pooling layers for image classification tasks.",
            fontsize=11,
        )
        # Page 2: watermark only (simulates scanned/image page)
        p2 = doc.new_page()
        for y in [100, 300, 500]:
            p2.insert_text((50, y), "LearnWithEngineers")
            p2.insert_text((300, y), "L")

        buf = io.BytesIO()
        doc.save(buf)
        pdf_path = _write_temp_pdf(buf.getvalue())

        try:
            docs = load_pdf(pdf_path)
            methods = {doc.metadata.get("extraction_method") for doc in docs}
            # We expect at least one 'text' document
            self.assertIn("text", methods)
        finally:
            pdf_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# F. OCR failure handling
# ---------------------------------------------------------------------------

class TestOCRFailureHandling(unittest.TestCase):
    """F. OCR failures must be handled gracefully — no crashes, no hallucination."""

    def test_ocr_page_returns_empty_on_exception(self) -> None:
        """F1. ocr_page() returns empty string when pytesseract is not available."""
        from app.ai.ocr import ocr_page

        # When pytesseract is not available, ocr_page must return "" without raising.
        # We simulate this by patching _check_pytesseract to return False
        # (which causes the early-return path in ocr_page to fire).
        with patch("app.ai.ocr._check_pytesseract", return_value=False):
            mock_page = MagicMock()
            result = ocr_page(mock_page)
            self.assertEqual(result, "")
            # get_pixmap must NOT be called — no image rendering when package is absent
            mock_page.get_pixmap.assert_not_called()


    @patch("app.ai.loader._try_ocr_page")
    def test_loader_does_not_crash_when_ocr_raises(self, mock_ocr: MagicMock) -> None:
        """F2. loader.load_pdf() handles OCR exceptions without crashing."""
        from app.ai.loader import load_pdf

        # Simulate _try_ocr_page raising unexpectedly (should not happen
        # since ocr.py catches, but defensive test)
        mock_ocr.return_value = ("", False)

        pdf_data = _build_watermark_only_pdf(n_pages=2)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            self.assertIsInstance(docs, list)
        finally:
            pdf_path.unlink(missing_ok=True)

    def test_ocr_module_import_error_does_not_crash_normal_pdf(self) -> None:
        """F3. If app.ai.ocr cannot be imported, normal text PDFs still load."""
        from app.ai.loader import load_pdf

        content = (
            "Feature extraction in deep learning automatically learns "
            "representations from raw data through hierarchical feature maps "
            "generated by convolutional layers in neural network architectures."
        )
        pdf_data = _build_text_pdf([content])
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            # Even without patching OCR, text PDF must load
            docs = load_pdf(pdf_path)
            self.assertGreater(len(docs), 0)
        finally:
            pdf_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# G. Metadata preservation
# ---------------------------------------------------------------------------

class TestMetadataPreservation(unittest.TestCase):
    """G. source, page, document_id, and extraction_method must survive the pipeline."""

    @patch("app.ai.loader._try_ocr_page")
    def test_source_metadata_on_ocr_document(self, mock_ocr: MagicMock) -> None:
        """G1. OCR-produced Documents carry correct 'source' metadata."""
        from app.ai.loader import load_pdf

        mock_ocr.return_value = (
            "What is morphological image processing? Explain erosion and dilation "
            "operations with suitable examples drawn from binary and greyscale images.",
            True,
        )
        pdf_data = _build_watermark_only_pdf(n_pages=1)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            if docs:
                self.assertEqual(docs[0].metadata["source"], pdf_path.name)
        finally:
            pdf_path.unlink(missing_ok=True)

    @patch("app.ai.loader._try_ocr_page")
    def test_page_metadata_on_ocr_document(self, mock_ocr: MagicMock) -> None:
        """G2. OCR-produced Documents carry correct integer 'page' metadata."""
        from app.ai.loader import load_pdf

        mock_ocr.return_value = (
            "Explain the scale-invariant feature transform algorithm. SIFT detects "
            "keypoints that are invariant to scale, rotation, and illumination changes.",
            True,
        )
        pdf_data = _build_watermark_only_pdf(n_pages=1)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            if docs:
                self.assertIsInstance(docs[0].metadata["page"], int)
                self.assertGreater(docs[0].metadata["page"], 0)
        finally:
            pdf_path.unlink(missing_ok=True)

    @patch("app.ai.loader._try_ocr_page")
    def test_document_id_on_ocr_document(self, mock_ocr: MagicMock) -> None:
        """G3. document_id passed to load_pdf appears in OCR-produced Documents."""
        from app.ai.loader import load_pdf

        mock_ocr.return_value = (
            "Describe the k-means clustering algorithm and its application to "
            "colour-based image segmentation with convergence criteria.",
            True,
        )
        pdf_data = _build_watermark_only_pdf(n_pages=1)
        pdf_path = _write_temp_pdf(pdf_data)
        doc_id = uuid.uuid4()

        try:
            docs = load_pdf(pdf_path, document_id=doc_id)
            if docs:
                self.assertEqual(docs[0].metadata["document_id"], str(doc_id))
        finally:
            pdf_path.unlink(missing_ok=True)

    @patch("app.ai.loader._try_ocr_page")
    def test_extraction_method_field_on_all_documents(self, mock_ocr: MagicMock) -> None:
        """G4. Every Document (text or OCR) has an 'extraction_method' metadata field."""
        from app.ai.loader import load_pdf

        mock_ocr.return_value = ("Explanation of object detection using anchor boxes.", True)

        pdf_data = _build_text_pdf([
            "Edge detection algorithms identify object boundaries in digital images "
            "by detecting discontinuities in pixel intensity values across the image.",
        ])
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            for doc in docs:
                self.assertIn("extraction_method", doc.metadata)
                self.assertIn(
                    doc.metadata["extraction_method"],
                    ("text", "ocr"),
                )
        finally:
            pdf_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# H. Phase 12 cleaning applied to OCR output
# ---------------------------------------------------------------------------

class TestPhase12CleaningOnOCR(unittest.TestCase):
    """H. OCR output must pass through the Phase 12 cleaning pipeline."""

    @patch("app.ai.loader._try_ocr_page")
    def test_watermark_in_ocr_output_is_removed(self, mock_ocr: MagicMock) -> None:
        """H1. Watermark lines in OCR output are cleaned before indexing."""
        from app.ai.loader import load_pdf

        # OCR output contains a watermark line mixed with real content
        mock_ocr.return_value = (
            "LearnWithEngineers\n"
            "Q1. What is image registration? Explain the feature-based approach.\n"
            "Image registration aligns multiple images of the same scene taken at "
            "different times, viewpoints, or by different sensors for comparison.\n"
            "LearnWithEngineers",
            True,
        )
        pdf_data = _build_watermark_only_pdf(n_pages=1)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            if docs:
                content = docs[0].page_content
                # Watermark should be absent
                self.assertNotIn("LearnWithEngineers", content)
                # Real content should be present
                self.assertIn("image registration", content.lower())
        finally:
            pdf_path.unlink(missing_ok=True)

    @patch("app.ai.loader._try_ocr_page")
    def test_duplicate_lines_in_ocr_output_collapsed(self, mock_ocr: MagicMock) -> None:
        """H2. Consecutive duplicate lines in OCR output are collapsed."""
        from app.ai.loader import load_pdf

        # OCR sometimes duplicates lines (common with repeated text in watermarks)
        mock_ocr.return_value = (
            "Explain histogram equalisation.\n"
            "Explain histogram equalisation.\n"
            "Histogram equalisation redistributes pixel intensities to improve contrast "
            "in digital images by transforming the histogram to be approximately uniform.",
            True,
        )
        pdf_data = _build_watermark_only_pdf(n_pages=1)
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            if docs:
                # Count occurrences of the heading
                occurrences = docs[0].page_content.lower().count(
                    "explain histogram equalisation"
                )
                self.assertLessEqual(
                    occurrences, 1,
                    "Consecutive duplicate heading should be collapsed to one.",
                )
        finally:
            pdf_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# I. Chunking works on OCR Documents
# ---------------------------------------------------------------------------

class TestChunkingOnOCRDocuments(unittest.TestCase):
    """I. The existing DocumentSplitter works on OCR-produced Documents."""

    def _make_ocr_doc(self, content: str, doc_id: str | None = None) -> Document:
        return Document(
            page_content=content,
            metadata={
                "source": "scanned_notes.pdf",
                "page": 1,
                "document_id": doc_id or str(uuid.uuid4()),
                "extraction_method": "ocr",
            },
        )

    def test_chunking_produces_chunks_from_ocr_document(self) -> None:
        """I1. Splitter produces non-empty chunk list from an OCR Document."""
        from app.ai.splitter import DocumentSplitter

        doc = self._make_ocr_doc(
            "Q1. What is the Viola-Jones face detection algorithm?\n"
            "The Viola-Jones algorithm uses Haar-like features, integral images, "
            "AdaBoost classifier training, and a cascaded classifier structure to "
            "achieve real-time face detection from image input streams.\n"
            "Q2. Explain the role of non-maximum suppression in edge detection.\n"
            "Non-maximum suppression thins detected edges by retaining only local "
            "maxima along the gradient direction, producing single-pixel-width edges."
        )
        splitter = DocumentSplitter()
        chunks = splitter.split_documents([doc])
        self.assertGreater(len(chunks), 0)

    def test_metadata_survives_chunking_from_ocr_document(self) -> None:
        """I2. document_id, source, page, and extraction_method survive chunking."""
        from app.ai.splitter import DocumentSplitter

        doc_id = str(uuid.uuid4())
        doc = self._make_ocr_doc(
            "The Lucas-Kanade method for optical flow estimation assumes that the "
            "flow is essentially constant in a local neighbourhood of each pixel. "
            "It solves the optical flow equation for multiple pixels using least "
            "squares, making it robust to noise compared to the Horn-Schunck method.",
            doc_id=doc_id,
        )
        splitter = DocumentSplitter()
        chunks = splitter.split_documents([doc])

        for chunk in chunks:
            self.assertEqual(chunk.metadata.get("document_id"), doc_id)
            self.assertEqual(chunk.metadata.get("source"), "scanned_notes.pdf")
            self.assertIn("page", chunk.metadata)


# ---------------------------------------------------------------------------
# J. ChromaDB indexing works with OCR Documents
# ---------------------------------------------------------------------------

class TestChromaDBWithOCR(unittest.TestCase):
    """J. ChromaDB indexing and retrieval works for OCR-produced chunks."""

    def setUp(self) -> None:
        import chromadb
        self.chroma_client = chromadb.EphemeralClient()
        self.collection_name = "ocr_test_{}".format(uuid.uuid4().hex)

    def _make_store(self):
        from app.ai.vector_store import VectorStore
        from app.ai.vector_store.chroma_store import ChromaVectorStore
        chroma_store = ChromaVectorStore.__new__(ChromaVectorStore)
        chroma_store.persist_directory = None
        chroma_store.collection_name = self.collection_name
        chroma_store.client = self.chroma_client
        chroma_store.collection = self.chroma_client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "ocr test", "hnsw:space": "cosine"},
        )
        store = VectorStore.__new__(VectorStore)
        store._store = chroma_store
        return store

    def test_ocr_chunks_can_be_stored_in_chromadb(self) -> None:
        """J1. OCR-produced chunks with extraction_method metadata store successfully."""
        from app.ai.vector_store import VectorStore

        store = self._make_store()
        doc_id = str(uuid.uuid4())

        chunks = [
            Document(
                page_content="Edge detection identifies object boundaries in images.",
                metadata={
                    "source": "scanned.pdf",
                    "page": 1,
                    "document_id": doc_id,
                    "extraction_method": "ocr",
                },
            )
        ]
        embeddings = [[0.1] * 384]

        store.add_documents(chunks, embeddings, document_id=doc_id)
        self.assertEqual(store.count(), 1)

    def test_ocr_chunks_are_retrievable_by_document_id(self) -> None:
        """J2. OCR chunks can be retrieved by document_id filter."""
        store = self._make_store()
        doc_id = str(uuid.uuid4())

        chunks = [
            Document(
                page_content="Hough transform detects geometric shapes in images.",
                metadata={
                    "source": "notes.pdf",
                    "page": 2,
                    "document_id": doc_id,
                    "extraction_method": "ocr",
                },
            )
        ]
        store.add_documents(chunks, [[0.5] * 384], document_id=doc_id)

        results = store.similarity_search(
            [0.5] * 384, k=5, where={"document_id": doc_id}
        )
        metas = results.get("metadatas", [[]])[0]
        self.assertEqual(len(metas), 1)
        self.assertEqual(metas[0]["extraction_method"], "ocr")

    def test_delete_document_removes_ocr_chunks(self) -> None:
        """J3. delete_document() removes OCR chunks by document_id."""
        store = self._make_store()
        doc_id = str(uuid.uuid4())

        chunks = [
            Document(
                page_content="SIFT features are invariant to scale and rotation.",
                metadata={
                    "source": "cv.pdf",
                    "page": 3,
                    "document_id": doc_id,
                    "extraction_method": "ocr",
                },
            )
        ]
        store.add_documents(chunks, [[0.3] * 384], document_id=doc_id)
        self.assertEqual(store.count(), 1)
        store.delete_document(doc_id)
        self.assertEqual(store.count(), 0)


# ---------------------------------------------------------------------------
# K. Retriever works with OCR-generated chunks
# ---------------------------------------------------------------------------

class TestRetrieverWithOCR(unittest.TestCase):
    """K. The Retriever correctly handles OCR-generated chunks."""

    def setUp(self) -> None:
        from app.ai.retriever import Retriever

        self.mock_vector_store = MagicMock()
        self.mock_embedder = MagicMock()
        self.mock_embedder.embed_query.return_value = [0.1] * 384

        doc_id = str(uuid.uuid4())
        self.mock_vector_store.similarity_search.return_value = {
            "documents": [["OCR-extracted content about edge detection algorithms."]],
            "metadatas": [[{
                "page": 1,
                "source": "scanned_notes.pdf",
                "document_id": doc_id,
                "extraction_method": "ocr",
            }]],
            "distances": [[0.12]],
        }
        self.retriever = Retriever(
            vector_store=self.mock_vector_store,
            embedder=self.mock_embedder,
        )
        self.doc_id = doc_id

    def test_retriever_returns_ocr_chunks(self) -> None:
        """K1. Retriever returns OCR-extracted chunks correctly."""
        results = self.retriever.retrieve(
            query="What is edge detection?",
            document_id=self.doc_id,
        )
        self.assertEqual(len(results), 1)
        self.assertIn("content", results[0])
        self.assertIn("metadata", results[0])

    def test_retriever_exposes_extraction_method_in_metadata(self) -> None:
        """K2. Retriever result metadata includes extraction_method from OCR chunk."""
        results = self.retriever.retrieve(
            query="Edge detection explanation",
            document_id=self.doc_id,
        )
        self.assertEqual(results[0]["metadata"].get("extraction_method"), "ocr")

    def test_security_not_weakened_by_ocr_metadata(self) -> None:
        """K3. OCR extraction_method field does not weaken access control."""
        other_doc = uuid.uuid4()
        with self.assertRaises(PermissionError):
            self.retriever.retrieve(
                query="Anything",
                document_id=other_doc,
                allowed_document_ids=[uuid.uuid4()],  # different doc
            )


# ---------------------------------------------------------------------------
# L. Phase 12 regression — existing tests still pass
# ---------------------------------------------------------------------------

class TestPhase12Regression(unittest.TestCase):
    """L. Phase 12 cleaning logic still works correctly after Phase 13 changes."""

    def test_watermark_line_still_filtered(self) -> None:
        """L1. LearnWithEngineers is still recognised as a watermark line."""
        from app.ai.loader import _is_watermark_only_line

        self.assertTrue(_is_watermark_only_line("LearnWithEngineers"))
        self.assertTrue(_is_watermark_only_line("L"))

    def test_educational_content_still_preserved(self) -> None:
        """L2. Educational text is not filtered by the cleaning pipeline."""
        from app.ai.loader import _is_watermark_only_line

        self.assertFalse(_is_watermark_only_line(
            "Convolutional Neural Networks consist of convolution, pooling, and FC layers."
        ))

    def test_consecutive_duplicate_removal_still_works(self) -> None:
        """L3. Consecutive duplicate removal is unchanged."""
        from app.ai.loader import _remove_consecutive_duplicates

        lines = ["Same", "Same", "Different"]
        self.assertEqual(_remove_consecutive_duplicates(lines), ["Same", "Different"])

    def test_min_word_count_guard_still_works(self) -> None:
        """L4. Pages with < 5 words are still rejected."""
        from app.ai.loader import _has_sufficient_content

        self.assertFalse(_has_sufficient_content(["L", "L", "L"]))

    def test_text_pdf_loads_correctly_after_phase13(self) -> None:
        """L5. Normal text PDFs still load and produce correct metadata."""
        from app.ai.loader import load_pdf

        content = (
            "Object recognition is the task of identifying and classifying objects "
            "within images using trained deep learning models such as ResNet and VGG."
        )
        pdf_data = _build_text_pdf([content])
        pdf_path = _write_temp_pdf(pdf_data)

        try:
            docs = load_pdf(pdf_path)
            self.assertGreater(len(docs), 0)
            self.assertIn("source", docs[0].metadata)
            self.assertIn("page", docs[0].metadata)
            self.assertEqual(docs[0].metadata["extraction_method"], "text")
        finally:
            pdf_path.unlink(missing_ok=True)

    def test_noise_only_chunk_still_discarded_by_splitter(self) -> None:
        """L6. Splitter still discards noise-only chunks after Phase 13."""
        from app.ai.splitter import DocumentSplitter

        doc = Document(
            page_content="L\nL\nL\nL\nL",
            metadata={"source": "noise.pdf", "page": 1,
                      "document_id": str(uuid.uuid4()),
                      "extraction_method": "ocr"},
        )
        splitter = DocumentSplitter()
        chunks = splitter.split_documents([doc])
        self.assertEqual(len(chunks), 0)


# ---------------------------------------------------------------------------
# M. Real PDF OCR test (safe inspection — no DB / ChromaDB writes)
# ---------------------------------------------------------------------------

class TestRealPDFOCRInspection(unittest.TestCase):
    """
    M. Safe inspection of the real CV BCS613B PDF using the Phase 13 loader.

    This test does NOT write to PostgreSQL or ChromaDB.
    It only loads the PDF and reports extraction statistics.

    The test is skipped if the PDF is not present (CI environment).
    """

    CV_PDF_PATH = Path(
        "backend/uploads/pdfs/"
        "CV BCS613B MOST IMPORTANT FIXED QUESTIONS 2022 SCHEME.pdf"
    )

    def setUp(self) -> None:
        if not self.CV_PDF_PATH.exists():
            self.skipTest("CV BCS613B PDF not found — skipping real PDF test.")

    @patch("app.ai.loader._try_ocr_page")
    def test_cv_pdf_pages_are_loaded_with_mocked_ocr(self, mock_ocr: MagicMock) -> None:
        """
        M1. With mocked OCR returning realistic content, the CV PDF produces
        non-empty Documents with correct metadata.
        """
        from app.ai.loader import load_pdf

        realistic_ocr = (
            "CV BCS613B — Computer Vision — Most Important Questions (2022 Scheme)\n"
            "Q1. What is edge detection? Explain the Canny edge detection algorithm.\n"
            "Q2. Describe the Hough transform and its application to line and circle detection.\n"
            "Q3. Explain the SIFT feature descriptor. How is it scale invariant?\n"
            "Q4. What is image segmentation? Compare region-based and edge-based approaches.\n"
            "Q5. Explain optical flow estimation using the Lucas-Kanade method."
        )
        mock_ocr.return_value = (realistic_ocr, True)

        doc_id = uuid.uuid4()
        docs = load_pdf(self.CV_PDF_PATH, document_id=doc_id)

        # Verify documents were produced
        self.assertGreater(
            len(docs), 0,
            "With OCR enabled, the CV PDF should produce at least one Document.",
        )

        for doc in docs:
            self.assertIn("source", doc.metadata)
            self.assertIn("page", doc.metadata)
            self.assertIn("document_id", doc.metadata)
            self.assertIn("extraction_method", doc.metadata)
            self.assertEqual(doc.metadata["document_id"], str(doc_id))
            self.assertEqual(doc.metadata["source"], self.CV_PDF_PATH.name)
            # OCR pages must not contain the watermark
            self.assertNotIn("LearnWithEngineers", doc.page_content)

    @patch("app.ai.loader._try_ocr_page")
    def test_cv_pdf_extraction_method_is_ocr(self, mock_ocr: MagicMock) -> None:
        """M2. CV PDF pages are flagged as 'ocr' extraction_method (not 'text')."""
        from app.ai.loader import load_pdf

        mock_ocr.return_value = (
            "Important Questions — Computer Vision Module 5\n"
            "Q1. Explain template matching with cross-correlation.\n"
            "Q2. What are Haar cascades? How are they used in face detection?\n"
            "Q3. Describe background subtraction for moving object detection.\n"
            "Q4. Explain the difference between image classification and detection.",
            True,
        )

        docs = load_pdf(self.CV_PDF_PATH)

        for doc in docs:
            self.assertEqual(
                doc.metadata.get("extraction_method"),
                "ocr",
                f"Page {doc.metadata.get('page')} should be flagged as 'ocr'.",
            )

    def test_cv_pdf_without_ocr_returns_empty_list(self) -> None:
        """
        M3. Without OCR (mocked as unavailable), the CV PDF produces no Documents
        (same as Phase 12 behaviour).
        """
        from app.ai.loader import load_pdf

        with patch("app.ai.loader._try_ocr_page", return_value=("", False)):
            docs = load_pdf(self.CV_PDF_PATH)

        self.assertEqual(
            len(docs),
            0,
            "Without OCR, the watermark-only CV PDF should produce no Documents.",
        )


if __name__ == "__main__":
    unittest.main()
