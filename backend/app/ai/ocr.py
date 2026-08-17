"""
app/ai/ocr.py
-------------

OCR support for EDU VISION — Phase 13.

Provides page-level OCR fallback for scanned/image-based PDFs using:
  - PyMuPDF  (fitz)  – renders PDF pages to pixel images
  - pytesseract      – Python wrapper around the Tesseract OCR engine
  - Pillow           – image pre-processing

Architecture
------------
This module is purely a *fallback* used by loader.py.
Normal text-based PDFs are never touched by this code.
Only pages whose PyMuPDF text extraction yields insufficient content
are sent through the OCR pipeline.

Configuration (environment variables)
--------------------------------------
OCR_ENABLED     – "true" / "false"  (default: "true")
                  Set to "false" to disable OCR globally and run
                  exactly as Phase 12 did (no OCR at all).

TESSERACT_CMD   – Optional absolute path to the tesseract executable.
                  Example: C:\\Program Files\\Tesseract-OCR\\tesseract.exe
                  Leave unset to use whatever is on the system PATH.

OCR_DPI         – Rendering resolution (default: 200).
                  Higher = better OCR on small text, slower + more memory.
                  Range: 72–400.  200 is a good balance.

OCR_LANG        – Tesseract language code (default: "eng").
                  Use "eng+hin" for multi-language documents.

Windows installation
--------------------
1. Download and install Tesseract from:
   https://github.com/UB-Mannheim/tesseract/wiki
   (recommended: tesseract-ocr-w64-setup-5.x.x.xxx.exe)

2. During installation, add Tesseract to the system PATH,
   or set the TESSERACT_CMD environment variable to the full path.

3. Verify: open a terminal and run:
       tesseract --version

4. Install the Python packages (already in requirements-ai.txt):
       pip install pytesseract Pillow

Handwriting notice
------------------
Tesseract is designed for printed/typeset text.
It can partially read clean handwriting but is NOT reliable for
arbitrary handwritten VTU evaluation schemes.
Advanced handwriting recognition requires dedicated vision models
(e.g. Google Document AI, Azure Form Recognizer, or a fine-tuned
vision-language model). That is out of scope for Phase 13.

Limitations summary
--------------------
- Tesseract accuracy depends heavily on scan quality and DPI.
- Very low-resolution, skewed, or noisy scans may produce poor output.
- Diagrams and mathematical formulae are extracted as text only
  (no semantic understanding of visuals).
- Handwritten text is not reliably recognised.
- OCR is CPU-intensive; high-DPI images consume significant memory.
"""

from __future__ import annotations

import io
import logging
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Runtime availability checks (lazy, cached)
# ---------------------------------------------------------------------------

_PYTESSERACT_AVAILABLE: Optional[bool] = None
_TESSERACT_BINARY_AVAILABLE: Optional[bool] = None


def _check_pytesseract() -> bool:
    """Return True if pytesseract Python package is importable."""
    global _PYTESSERACT_AVAILABLE
    if _PYTESSERACT_AVAILABLE is None:
        try:
            import pytesseract  # noqa: F401
            _PYTESSERACT_AVAILABLE = True
        except ImportError:
            _PYTESSERACT_AVAILABLE = False
            logger.warning(
                "pytesseract is not installed. OCR fallback will not be available. "
                "Install it with: pip install pytesseract Pillow"
            )
    return _PYTESSERACT_AVAILABLE


def _check_tesseract_binary() -> bool:
    """Return True if the Tesseract OCR binary can be found and executed."""
    global _TESSERACT_BINARY_AVAILABLE
    if _TESSERACT_BINARY_AVAILABLE is None:
        if not _check_pytesseract():
            _TESSERACT_BINARY_AVAILABLE = False
            return False
        try:
            import pytesseract

            _configure_tesseract_path(pytesseract)
            pytesseract.get_tesseract_version()
            _TESSERACT_BINARY_AVAILABLE = True
            logger.info(
                "Tesseract OCR binary detected. OCR fallback is available."
            )
        except Exception as exc:
            _TESSERACT_BINARY_AVAILABLE = False
            logger.warning(
                "Tesseract OCR binary not found or not executable: %s. "
                "OCR fallback is disabled. "
                "Install Tesseract from https://github.com/UB-Mannheim/tesseract/wiki "
                "or set the TESSERACT_CMD environment variable to the full path of the "
                "tesseract executable (e.g. C:\\Program Files\\Tesseract-OCR\\tesseract.exe).",
                exc,
            )
    return _TESSERACT_BINARY_AVAILABLE


def _configure_tesseract_path(pytesseract_module) -> None:
    """
    Apply the TESSERACT_CMD environment variable if set.

    If TESSERACT_CMD is not configured, pytesseract will search the
    system PATH automatically.
    """
    cmd = os.environ.get("TESSERACT_CMD", "").strip()
    if cmd:
        pytesseract_module.pytesseract.tesseract_cmd = cmd
        logger.debug("Tesseract binary path set from TESSERACT_CMD: %s", cmd)


# ---------------------------------------------------------------------------
# OCR configuration helpers
# ---------------------------------------------------------------------------

def ocr_enabled() -> bool:
    """
    Return True if OCR is globally enabled.

    Controlled by the OCR_ENABLED environment variable (default: true).
    Set OCR_ENABLED=false to disable OCR without removing the code.
    """
    val = os.environ.get("OCR_ENABLED", "true").strip().lower()
    return val not in {"false", "0", "no", "off"}


def ocr_dpi() -> int:
    """
    Return the DPI used when rendering PDF pages to images for OCR.

    Controlled by the OCR_DPI environment variable (default: 200).
    """
    try:
        dpi = int(os.environ.get("OCR_DPI", "200"))
        return max(72, min(dpi, 400))  # clamp to sane range
    except ValueError:
        return 200


def ocr_lang() -> str:
    """
    Return the Tesseract language string.

    Controlled by the OCR_LANG environment variable (default: "eng").
    """
    return os.environ.get("OCR_LANG", "eng").strip() or "eng"


# ---------------------------------------------------------------------------
# Core OCR function
# ---------------------------------------------------------------------------

def ocr_page(fitz_page) -> str:
    """
    Run OCR on a single PyMuPDF page object.

    Pipeline:
      1. Render the page to a PIL Image using PyMuPDF (no disk I/O).
      2. Optionally pre-process the image (convert to greyscale).
      3. Run pytesseract OCR.
      4. Return the raw extracted text string.

    Args:
        fitz_page: A ``fitz.Page`` object from an open ``fitz.Document``.

    Returns:
        Extracted text string. May be empty if OCR finds nothing useful.
        Never raises — logs errors and returns empty string instead.

    Raises:
        Does not raise. All exceptions are caught and logged.
    """
    if not ocr_enabled():
        logger.debug("OCR is disabled (OCR_ENABLED=false). Skipping page OCR.")
        return ""

    if not _check_pytesseract():
        return ""

    if not _check_tesseract_binary():
        return ""

    try:
        import pytesseract
        from PIL import Image

        _configure_tesseract_path(pytesseract)

        dpi = ocr_dpi()
        lang = ocr_lang()

        # Render PDF page to a pixel map using PyMuPDF
        pixmap = fitz_page.get_pixmap(dpi=dpi)

        # Convert to PIL Image (PNG bytes in memory — no disk I/O)
        img_bytes = pixmap.tobytes("png")
        image = Image.open(io.BytesIO(img_bytes))

        # Convert to greyscale — improves Tesseract accuracy on most scans
        if image.mode not in ("L", "LA"):
            image = image.convert("L")

        # Run OCR
        ocr_config = "--psm 6"  # assume a uniform block of text
        text: str = pytesseract.image_to_string(
            image,
            lang=lang,
            config=ocr_config,
        )

        # Release image memory
        del image
        del pixmap
        del img_bytes

        return text

    except Exception as exc:
        logger.error(
            "OCR failed on page: %s. Returning empty string.",
            exc,
        )
        return ""


# ---------------------------------------------------------------------------
# Availability query (for tests / health checks)
# ---------------------------------------------------------------------------

def is_ocr_available() -> bool:
    """
    Return True if OCR is enabled AND the Tesseract binary is reachable.

    Useful for:
    - skipping OCR-dependent tests in environments without Tesseract.
    - health-check endpoints.
    """
    return ocr_enabled() and _check_tesseract_binary()


def get_ocr_status() -> dict:
    """
    Return a dict describing the current OCR readiness.

    Example response::

        {
            "ocr_enabled": true,
            "pytesseract_available": true,
            "tesseract_binary_available": false,
            "ocr_dpi": 200,
            "ocr_lang": "eng",
            "message": "Tesseract binary not found. ..."
        }
    """
    enabled = ocr_enabled()
    py_ok = _check_pytesseract()
    bin_ok = _check_tesseract_binary() if py_ok else False

    if not enabled:
        msg = "OCR is disabled via OCR_ENABLED environment variable."
    elif not py_ok:
        msg = "pytesseract Python package is not installed."
    elif not bin_ok:
        msg = (
            "Tesseract OCR binary not found. "
            "Install Tesseract from https://github.com/UB-Mannheim/tesseract/wiki "
            "and optionally set TESSERACT_CMD to the full path."
        )
    else:
        msg = "OCR is fully operational."

    return {
        "ocr_enabled": enabled,
        "pytesseract_available": py_ok,
        "tesseract_binary_available": bin_ok,
        "ocr_dpi": ocr_dpi(),
        "ocr_lang": ocr_lang(),
        "message": msg,
    }
