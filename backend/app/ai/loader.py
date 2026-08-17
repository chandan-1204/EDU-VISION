"""
app/ai/loader.py
----------------

PDF loading utilities for EDU VISION.
Provides text extraction with header, footer, and watermark cleaning,
preserving document structure, page numbers, and document_id metadata.

Phase 12 improvements:
- Single-character noise residuals (e.g. "L") are now filtered.
- Consecutive duplicate lines on a page are collapsed to one occurrence.
- Pages that are entirely noise after cleaning are discarded gracefully.
- Minimum meaningful-word count guards against junk pages.

Phase 13 improvements (OCR):
- Image-only / scanned pages are detected automatically.
- OCR fallback via pytesseract is applied only when PyMuPDF yields
  insufficient text for a page.
- OCR output passes through the same Phase 12 cleaning pipeline.
- extraction_method metadata ("text" or "ocr") is added to every Document.
- OCR is configurable via OCR_ENABLED / TESSERACT_CMD / OCR_DPI / OCR_LANG
  environment variables.
- If Tesseract is not installed, normal text PDFs continue working unchanged.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from pathlib import Path
from typing import List, Optional, Set, Tuple
from uuid import UUID

import fitz
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Watermark / noise patterns
# ---------------------------------------------------------------------------

# Common watermark and noise regex patterns
WATERMARK_PATTERNS = [
    re.compile(r"learn\s*with\s*engineers", re.IGNORECASE),
    re.compile(r"downloaded\s+from\s+.*", re.IGNORECASE),
    re.compile(r"scanned\s+by\s+camscanner", re.IGNORECASE),
    re.compile(r"watermark", re.IGNORECASE),
    re.compile(r"www\.[a-z0-9\-]+\.[a-z]{2,}", re.IGNORECASE),
]

# Patterns for page number lines (e.g., "Page 1 of 10", "- 12 -", "12 / 45")
PAGE_NUMBER_PATTERN = re.compile(
    r"^(page\s+\d+(\s+of\s+\d+)?|\-\s*\d+\s*\-|\d+\s*/\s*\d+)$",
    re.IGNORECASE,
)

# Decorative noise line pattern (e.g., "------------", "************")
DECORATIVE_LINE_PATTERN = re.compile(r"^[\-\*\=\_\.\#\~\s]{4,}$")

# Single-character or very-short lines that are almost certainly noise artefacts
# (e.g. the "L" residual that appears alongside LearnWithEngineers watermarks)
SINGLE_CHAR_NOISE_PATTERN = re.compile(r"^[^a-zA-Z0-9]*[a-zA-Z0-9][^a-zA-Z0-9]*$")

# Minimum number of meaningful words a page must contain after cleaning
# to be included as a Document.  Pages below this threshold are discarded
# (or sent to OCR if available).
_MIN_MEANINGFUL_WORDS = 5


# ---------------------------------------------------------------------------
# Phase 12 cleaning helpers  (unchanged)
# ---------------------------------------------------------------------------

def _is_watermark_only_line(line: str) -> bool:
    """
    Check if a line consists solely of watermark or noise text.

    Returns True for:
    - Page number lines ("Page 1 of 10", "- 12 -", etc.)
    - Decorative separator lines ("------", "======", etc.)
    - Lines whose entire content matches a known watermark pattern.
    - Single-character or near-empty lines that carry no educational value
      (e.g. the lone "L" left over after a LearnWithEngineers watermark image).
    """
    trimmed = line.strip()
    if not trimmed:
        return False

    # Single alphanumeric character lines are almost always noise artefacts
    if len(trimmed) <= 2 and SINGLE_CHAR_NOISE_PATTERN.match(trimmed):
        return True

    if PAGE_NUMBER_PATTERN.match(trimmed):
        return True

    if DECORATIVE_LINE_PATTERN.match(trimmed):
        return True

    for pattern in WATERMARK_PATTERNS:
        if pattern.fullmatch(trimmed):
            return True

    return False


def _clean_inline_watermarks(line: str) -> str:
    """Remove inline watermark phrases from a line while keeping valid text."""
    cleaned = line
    for pattern in WATERMARK_PATTERNS:
        cleaned = pattern.sub("", cleaned)
    # Clean redundant spaces left by inline removal
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    return cleaned.strip()


def _find_repeated_headers_footers(page_lines_list: List[List[str]]) -> Set[str]:
    """
    Identify lines near the top (header) or bottom (footer) of pages that repeat
    frequently across multiple pages in the PDF document.
    """
    num_pages = len(page_lines_list)
    if num_pages < 2:
        return set()

    candidate_counts: Counter[str] = Counter()

    for lines in page_lines_list:
        if not lines:
            continue

        # Top 3 lines (headers) and bottom 3 lines (footers)
        header_lines = [l.strip() for l in lines[:3] if l.strip()]
        footer_lines = [l.strip() for l in lines[-3:] if l.strip()]

        seen_on_page = set(header_lines + footer_lines)
        for cand in seen_on_page:
            # Don't count very short numbers or symbols as headers/footers
            if len(cand) > 2:
                candidate_counts[cand] += 1

    # Lines appearing in >= 35% of pages (or >= 2 pages if doc has 3+ pages)
    min_freq = max(2, int(num_pages * 0.35))
    repeated_lines = {
        line for line, count in candidate_counts.items()
        if count >= min_freq
    }

    return repeated_lines


def _remove_consecutive_duplicates(lines: List[str]) -> List[str]:
    """
    Remove consecutive identical non-blank lines.

    If the same line appears multiple times in a row (a common pattern with
    repeated watermarks or broken PDF extraction), collapse to a single copy.
    Blank lines are left untouched to preserve paragraph structure.
    """
    result: List[str] = []
    prev = None
    for line in lines:
        if line == "":
            result.append(line)
            prev = None  # reset so content after a blank is not collapsed
        elif line != prev:
            result.append(line)
            prev = line
    return result


def _has_sufficient_content(lines: List[str]) -> bool:
    """
    Return True if the cleaned lines contain enough meaningful words to be
    worth indexing.

    A page that only has residual single-word or single-letter lines after
    cleaning should not become a Document — it adds noise to ChromaDB.
    """
    word_count = sum(
        len(line.split())
        for line in lines
        if line.strip()
    )
    return word_count >= _MIN_MEANINGFUL_WORDS


def _clean_page_lines(
    lines: List[str],
    repeated_noise_lines: Set[str],
) -> List[str]:
    """
    Clean extracted text lines for a single page.

    Pipeline:
    1. Skip repeated header/footer lines (detected document-wide).
    2. Skip watermark-only lines.
    3. Remove inline watermark phrases from mixed lines.
    4. Collapse consecutive duplicate non-blank lines.
    5. Normalise multiple blank lines to at most one consecutive blank.

    Preserved: headings, definitions, numbered Q&A, bullet points,
    formulas, examples, paragraphs, and table text.
    """
    cleaned_lines: List[str] = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            cleaned_lines.append("")
            continue

        # Skip lines that match repeated header/footer across the document
        if stripped in repeated_noise_lines:
            continue

        # Skip purely watermark/noise lines
        if _is_watermark_only_line(stripped):
            continue

        # Clean inline watermark phrases while preserving surrounding text
        line_cleaned = _clean_inline_watermarks(stripped)

        if line_cleaned:
            cleaned_lines.append(line_cleaned)

    # Collapse consecutive duplicate lines (another common watermark pattern)
    deduped_lines = _remove_consecutive_duplicates(cleaned_lines)

    # Normalize multiple blank lines to max 1 consecutive blank
    result_lines: List[str] = []
    prev_blank = False
    for line in deduped_lines:
        is_blank = (line == "")
        if is_blank and prev_blank:
            continue
        result_lines.append(line)
        prev_blank = is_blank

    return result_lines


# ---------------------------------------------------------------------------
# Phase 13: OCR integration helpers
# ---------------------------------------------------------------------------

def _extract_text_from_page(page: fitz.Page) -> str:
    """
    Extract raw text from a PyMuPDF page using the built-in text layer.
    Returns an empty string if the page has no text layer.
    """
    return page.get_text("text")


def _try_ocr_page(page: fitz.Page) -> Tuple[str, bool]:
    """
    Attempt OCR on a single PyMuPDF page.

    Returns:
        (ocr_text, ocr_was_attempted)

        ocr_was_attempted is True even if OCR returned empty text,
        as long as the OCR call was made (Tesseract is available).
    """
    try:
        from app.ai.ocr import ocr_page, is_ocr_available

        if not is_ocr_available():
            return "", False

        text = ocr_page(page)
        return text, True

    except ImportError:
        logger.warning("app.ai.ocr module could not be imported.")
        return "", False


def _page_has_meaningful_text(lines: List[str], repeated_noise: Set[str]) -> bool:
    """
    Return True if a page's raw extracted lines contain meaningful text
    after cleaning — i.e., PyMuPDF text extraction is sufficient.

    Used to decide whether OCR fallback is needed for this page.
    """
    cleaned = _clean_page_lines(lines, repeated_noise)
    return _has_sufficient_content(cleaned)


# ---------------------------------------------------------------------------
# Public API  (unchanged signatures — backward compatible)
# ---------------------------------------------------------------------------

def load_pdf(
    pdf_path: Path,
    document_id: Optional[UUID | str] = None,
) -> list[Document]:
    """
    Load a single PDF using PyMuPDF and return clean Documents (one per page).

    Phase 13 behavior:
    - For each page, PyMuPDF text extraction is tried first.
    - If the extracted text is insufficient (noise/watermark-only),
      OCR is attempted as a fallback (if Tesseract is available).
    - OCR output goes through the same Phase 12 cleaning pipeline.
    - Each Document includes an ``extraction_method`` metadata field:
      ``"text"`` for normal extraction, ``"ocr"`` for OCR-extracted pages.

    Preserves page numbers, source filename, and document_id metadata.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    pdf = fitz.open(pdf_path)
    total_pages = len(pdf)

    # Pass 1: collect raw lines for every page (used for repeated-header detection)
    page_raw_lines: List[List[str]] = []
    for page in pdf:
        text = _extract_text_from_page(page)
        lines = [line.rstrip() for line in text.splitlines()]
        page_raw_lines.append(lines)

    # Identify document-wide repeated header/footer lines
    repeated_noise = _find_repeated_headers_footers(page_raw_lines)

    documents: list[Document] = []

    # Counters for the final summary log
    pages_text = 0
    pages_ocr = 0
    pages_skipped = 0

    for page_number, raw_lines in enumerate(page_raw_lines, start=1):
        page = pdf[page_number - 1]  # fitz uses 0-based indexing

        # ------------------------------------------------------------------
        # Attempt 1: PyMuPDF text extraction
        # ------------------------------------------------------------------
        cleaned_lines = _clean_page_lines(raw_lines, repeated_noise)
        cleaned_text = "\n".join(cleaned_lines).strip()
        extraction_method = "text"

        if _has_sufficient_content(cleaned_lines):
            # Good text — use it directly
            pages_text += 1
        else:
            # ------------------------------------------------------------------
            # Attempt 2: OCR fallback
            # ------------------------------------------------------------------
            logger.debug(
                "Page %d of '%s' has insufficient text from PyMuPDF "
                "(%d words after cleaning). Trying OCR.",
                page_number,
                pdf_path.name,
                sum(len(l.split()) for l in cleaned_lines if l.strip()),
            )

            ocr_text, ocr_attempted = _try_ocr_page(page)

            if ocr_attempted and ocr_text.strip():
                # Run OCR output through the same cleaning pipeline
                ocr_lines = [line.rstrip() for line in ocr_text.splitlines()]
                cleaned_ocr_lines = _clean_page_lines(ocr_lines, repeated_noise)
                cleaned_ocr_text = "\n".join(cleaned_ocr_lines).strip()

                if _has_sufficient_content(cleaned_ocr_lines):
                    cleaned_text = cleaned_ocr_text
                    extraction_method = "ocr"
                    pages_ocr += 1
                    logger.debug(
                        "Page %d of '%s': OCR produced %d words.",
                        page_number,
                        pdf_path.name,
                        sum(len(l.split()) for l in cleaned_ocr_lines if l.strip()),
                    )
                else:
                    logger.debug(
                        "Page %d of '%s': OCR returned text but still insufficient "
                        "after cleaning. Page skipped.",
                        page_number,
                        pdf_path.name,
                    )
                    pages_skipped += 1
                    continue
            elif not ocr_attempted:
                # OCR not available — skip page as in Phase 12
                logger.debug(
                    "Page %d of '%s': OCR not available. Page skipped.",
                    page_number,
                    pdf_path.name,
                )
                pages_skipped += 1
                continue
            else:
                # OCR returned nothing useful
                logger.debug(
                    "Page %d of '%s': OCR returned empty text. Page skipped.",
                    page_number,
                    pdf_path.name,
                )
                pages_skipped += 1
                continue

        if not cleaned_text:
            pages_skipped += 1
            continue

        metadata: dict = {
            "source": pdf_path.name,
            "page": page_number,
            "extraction_method": extraction_method,
        }
        if document_id is not None:
            metadata["document_id"] = str(document_id)

        documents.append(
            Document(
                page_content=cleaned_text,
                metadata=metadata,
            )
        )

    pdf.close()

    logger.info(
        "Loaded '%s': %d/%d pages → %d text, %d OCR, %d skipped.",
        pdf_path.name,
        len(documents),
        total_pages,
        pages_text,
        pages_ocr,
        pages_skipped,
    )

    if not documents:
        logger.warning(
            "PDF '%s' produced no usable pages after cleaning%s. "
            "The file may contain image-only content with no extractable text.",
            pdf_path.name,
            " and OCR" if pages_skipped == total_pages else "",
        )

    return documents


def load_pdfs(
    folder: Path,
    document_id: Optional[UUID | str] = None,
) -> list[Document]:
    """
    Load all PDFs inside a folder.
    """
    documents: list[Document] = []

    pdf_files = sorted(list(folder.glob("*.pdf")))

    for pdf in pdf_files:
        documents.extend(load_pdf(pdf, document_id=document_id))

    return documents