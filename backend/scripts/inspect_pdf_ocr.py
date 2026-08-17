"""
scripts/inspect_pdf_ocr.py
--------------------------

Phase 13 — Safe OCR inspection script for EDU VISION.

PURPOSE
-------
Inspect a PDF using the Phase 13 loader and report:
  - Total pages
  - Pages extracted via PyMuPDF text (method = "text")
  - Pages extracted via OCR (method = "ocr")
  - Pages with no usable content (skipped)
  - Sample extracted content from each page
  - Metadata for each produced Document

This script does NOT:
  - Write to PostgreSQL
  - Write to ChromaDB
  - Modify any existing indexed documents
  - Trigger re-indexing

USAGE
-----
From the d:\\Chandan_repos\\EDU-VISION directory:

  backend\\env\\Scripts\\python.exe scripts\\inspect_pdf_ocr.py

Or to inspect a specific PDF:

  backend\\env\\Scripts\\python.exe scripts\\inspect_pdf_ocr.py "backend/uploads/pdfs/MY_FILE.pdf"

TESSERACT NOTE
--------------
If Tesseract is not installed, OCR pages will be skipped gracefully.
The script will report which pages needed OCR and whether it succeeded.

Install Tesseract (Windows):
  https://github.com/UB-Mannheim/tesseract/wiki

Then optionally set TESSERACT_CMD in backend/.env:
  TESSERACT_CMD=C:\\Program Files\\Tesseract-OCR\\tesseract.exe
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Set up sys.path so we can import app modules from this script.
# This script lives at  backend/scripts/inspect_pdf_ocr.py
# BACKEND_DIR = the parent of this script's parent (backend/)
# ---------------------------------------------------------------------------
_THIS_FILE = Path(__file__).resolve()
BACKEND_DIR = _THIS_FILE.parent.parent   # .../backend/
sys.path.insert(0, str(BACKEND_DIR))

# Load .env before importing app modules
_env_file = BACKEND_DIR / ".env"
if _env_file.exists():
    try:
        from dotenv import dotenv_values
        for key, value in dotenv_values(_env_file).items():
            if value is not None:
                os.environ.setdefault(key, value)
    except ImportError:
        for line in _env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

REPO_ROOT = BACKEND_DIR.parent


# ---------------------------------------------------------------------------
# Main inspection logic
# ---------------------------------------------------------------------------

def inspect_pdf(pdf_path: Path) -> None:
    """Run the Phase 13 loader on the given PDF and print a detailed report."""
    from app.ai.ocr import get_ocr_status
    from app.ai.loader import load_pdf

    print("=" * 70)
    print(f"EDU-VISION Phase 13 — PDF OCR Inspection")
    print("=" * 70)
    print(f"PDF: {pdf_path}")
    print()

    # Show OCR status
    status = get_ocr_status()
    print("OCR STATUS")
    print("-" * 40)
    for key, val in status.items():
        print(f"  {key}: {val}")
    print()

    if not pdf_path.exists():
        print(f"ERROR: File not found: {pdf_path}")
        sys.exit(1)

    # Show raw page count
    try:
        import fitz
        raw_doc = fitz.open(pdf_path)
        total_raw_pages = len(raw_doc)
        print(f"Total raw pages in PDF: {total_raw_pages}")
        print()

        print("RAW TEXT SAMPLE (first 5 pages, first 5 lines each)")
        print("-" * 40)
        for i in range(min(5, total_raw_pages)):
            page = raw_doc[i]
            raw_lines = [l.strip() for l in page.get_text("text").splitlines() if l.strip()]
            print(f"  Page {i + 1} ({len(raw_lines)} non-blank lines):")
            for line in raw_lines[:5]:
                print(f"    {line!r}")
        raw_doc.close()
        print()
    except Exception as e:
        print(f"  Could not open PDF with PyMuPDF: {e}")
        print()

    # Run the Phase 13 loader
    print("RUNNING PHASE 13 LOADER (PyMuPDF + OCR fallback)")
    print("-" * 40)
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    docs = load_pdf(pdf_path)

    print()
    print("LOADER RESULTS")
    print("=" * 70)
    print(f"Documents produced: {len(docs)}")
    print()

    if not docs:
        print(
            "No usable documents were produced.\n"
            "Possible reasons:\n"
            "  1. The PDF is entirely image-based and Tesseract is not installed.\n"
            "  2. The PDF contains only watermark text with no educational content.\n"
            "  3. OCR was run but returned insufficient text.\n"
            "\n"
            "Solutions:\n"
            "  - Install Tesseract OCR (see script header for link).\n"
            "  - Set TESSERACT_CMD in backend/.env to the Tesseract binary path.\n"
            "  - Verify the PDF contains readable printed content (not handwritten).\n"
        )
        return

    text_pages = [d for d in docs if d.metadata.get("extraction_method") == "text"]
    ocr_pages  = [d for d in docs if d.metadata.get("extraction_method") == "ocr"]

    print(f"  Pages extracted via PyMuPDF text:  {len(text_pages)}")
    print(f"  Pages extracted via OCR:           {len(ocr_pages)}")
    print(f"  Pages skipped (insufficient text): {total_raw_pages - len(docs)}")
    print()

    # Print per-document summary
    print("DOCUMENT DETAILS")
    print("-" * 70)
    for doc in docs:
        meta = doc.metadata
        words = len(doc.page_content.split())
        method = meta.get("extraction_method", "?")
        print(f"  Page {meta.get('page'):>3}  [{method:4}]  {words:>4} words")
        # Sample first 2 lines of content
        preview_lines = [l for l in doc.page_content.splitlines() if l.strip()][:2]
        for line in preview_lines:
            print(f"           {line[:75]!r}")
        print()

    # Print full sample from first OCR page (or first page if all text)
    sample_doc = ocr_pages[0] if ocr_pages else docs[0]
    print("SAMPLE CONTENT")
    print(f"  (Page {sample_doc.metadata.get('page')}, "
          f"method={sample_doc.metadata.get('extraction_method')})")
    print("-" * 70)
    print(sample_doc.page_content[:800])
    print()

    print("METADATA")
    print("-" * 70)
    for doc in docs:
        print(f"  {doc.metadata}")
    print()

    print("=" * 70)
    print("Inspection complete. No data was written to PostgreSQL or ChromaDB.")
    print("=" * 70)


def main() -> None:
    # Default to the known problematic PDF
    default_pdf = (
        BACKEND_DIR
        / "uploads"
        / "pdfs"
        / "CV BCS613B MOST IMPORTANT FIXED QUESTIONS 2022 SCHEME.pdf"
    )

    if len(sys.argv) > 1:
        pdf_path = Path(sys.argv[1])
    else:
        pdf_path = default_pdf

    inspect_pdf(pdf_path)


if __name__ == "__main__":
    main()
