"""
app/ai/diagram_extractor.py
-----------------------------

Textbook Diagram Extractor for EDU VISION — Phase 14.

Extracts logical, meaningful figures/diagrams from uploaded PDF textbooks
during document ingestion.

Key Features:
  1. Logical Figure Extraction & Sub-image Merging:
     Merges nearby raw PDF image objects (e.g. sub-figures (a), (b), (c))
     on the same page into a single unified figure crop.
  2. Bounding Box & Page Margin Filtering:
     Ignores tiny icons, math symbols, bullet points, headers/footers,
     divider lines, and background decorations.
  3. Visual Hash Deduplication:
     Uses 16x16 perceptual hashing to filter out repeated publisher logos,
     watermarks, and duplicate graphics across pages.
  4. High-Quality Cropping & Storage Compression:
     Crops logical figure bounding boxes at 180 DPI, scales down if max
     dimension > 1200px, and saves optimized PNG files.
  5. Detailed Statistics & Transparency Logging:
     Logs candidate images evaluated, clusters formed, duplicates skipped,
     and accepted logical diagrams.
"""

from __future__ import annotations

import io
import hashlib
import logging
import re
import uuid
from pathlib import Path
from typing import Optional, TYPE_CHECKING

from PIL import Image

if TYPE_CHECKING:
    import fitz
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Minimum rendered dimensions on page (in PDF points, 1 pt = 1/72 inch)
MIN_RECT_WIDTH_PT = 70.0   # ~97 pixels
MIN_RECT_HEIGHT_PT = 50.0  # ~70 pixels

# Minimum area fraction of page to be considered a figure
MIN_PAGE_AREA_FRACTION = 0.025  # 2.5% of page area

# Max dimension (width or height) in pixels for saved image files
MAX_IMAGE_DIMENSION_PX = 1200

# Render DPI for cropping logical figure regions
CROP_DPI = 180

# Render DPI for full-page fallback
FALLBACK_PAGE_DPI = 150

# Margins to ignore (top/bottom headers/footers)
HEADER_MARGIN_RATIO = 0.07  # Top 7% of page
FOOTER_MARGIN_RATIO = 0.93  # Bottom 7% of page

# Maximum distance between sub-images to cluster into one figure (in PDF points)
MAX_VERTICAL_CLUSTER_GAP_PT = 45.0
MAX_HORIZONTAL_CLUSTER_GAP_PT = 60.0

# Caption patterns
_CAPTION_PATTERNS = [
    re.compile(r"(fig(?:ure)?\.?\s*\d+[\.\-:].*)", re.IGNORECASE),
    re.compile(r"(figure\s+\d+[\.\-:].*)", re.IGNORECASE),
    re.compile(r"(diagram\s+\d+[\.\-:].*)", re.IGNORECASE),
    re.compile(r"(table\s+\d+[\.\-:].*)", re.IGNORECASE),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clean_text(text: Optional[str]) -> Optional[str]:
    """Clean text by replacing PDF ligatures, math symbols, and normalizing to clean ASCII."""
    if not text:
        return text
    # Replace common PDF ligatures & mathematical symbols
    text = (
        text.replace("\ufb01", "fi")
        .replace("\ufb02", "fl")
        .replace("\ufb00", "ff")
        .replace("\ufb03", "ffi")
        .replace("\ufb04", "ffl")
        .replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\x07", "")
    )
    # Convert to pure ascii to avoid console charmap errors
    text = text.encode("ascii", "ignore").decode("ascii")
    # Clean up whitespace
    cleaned = " ".join(text.split()).strip()
    return cleaned if cleaned else None


def _extract_caption(text: str) -> Optional[str]:
    """
    Try to find a figure/diagram caption in the given text snippet.
    Returns the first matched caption or None.
    """
    if not text:
        return None
    text = _clean_text(text) or ""
    for pattern in _CAPTION_PATTERNS:
        match = pattern.search(text)
        if match:
            caption = match.group(1).strip()
            # Truncate extremely long captions
            return _clean_text(caption[:300])
    return None


def _compute_image_hash(pil_img: Image.Image) -> str:
    """
    Compute a fast 16x16 average perceptual hash for an image.
    Used for visual deduplication across pages.
    """
    try:
        thumb = pil_img.convert("L").resize((16, 16), Image.Resampling.LANCZOS)
        pixels = list(thumb.getdata())
        avg = sum(pixels) / max(1, len(pixels))
        bits = "".join("1" if p > avg else "0" for p in pixels)
        return hashlib.md5(bits.encode("utf-8")).hexdigest()
    except Exception:
        return ""


def _get_uploads_root() -> Path:
    """Return the uploads root directory."""
    from app.core.config import settings
    uploads_root = Path(settings.UPLOAD_DIR)
    uploads_root.mkdir(parents=True, exist_ok=True)
    return uploads_root


def _diagram_dir(document_id: str) -> Path:
    """Return the diagram storage directory for a document."""
    diagram_dir = _get_uploads_root() / "diagrams" / document_id
    diagram_dir.mkdir(parents=True, exist_ok=True)
    return diagram_dir


def _relative_image_path(document_id: str, filename: str) -> str:
    """Return the image path relative to the uploads root."""
    return f"diagrams/{document_id}/{filename}"


def _cluster_rects(
    rects: list["fitz.Rect"],
    max_vertical_gap: float = MAX_VERTICAL_CLUSTER_GAP_PT,
    max_horizontal_gap: float = MAX_HORIZONTAL_CLUSTER_GAP_PT,
) -> list["fitz.Rect"]:
    """
    Cluster adjacent/overlapping sub-image bounding boxes on a page into
    unified logical figure bounding boxes.
    """
    import fitz

    if not rects:
        return []

    clusters: list[list[fitz.Rect]] = [[r] for r in rects]

    changed = True
    while changed:
        changed = False
        new_clusters: list[list[fitz.Rect]] = []

        while clusters:
            current_cluster = clusters.pop(0)

            i = 0
            while i < len(clusters):
                other_cluster = clusters[i]
                if _should_merge_clusters(
                    current_cluster,
                    other_cluster,
                    max_vertical_gap,
                    max_horizontal_gap,
                ):
                    current_cluster.extend(other_cluster)
                    clusters.pop(i)
                    changed = True
                else:
                    i += 1

            new_clusters.append(current_cluster)
        clusters = new_clusters

    unified_rects: list[fitz.Rect] = []
    for cluster in clusters:
        x0 = min(r.x0 for r in cluster)
        y0 = min(r.y0 for r in cluster)
        x1 = max(r.x1 for r in cluster)
        y1 = max(r.y1 for r in cluster)
        unified_rects.append(fitz.Rect(x0, y0, x1, y1))

    return unified_rects


def _should_merge_clusters(
    cluster_a: list["fitz.Rect"],
    cluster_b: list["fitz.Rect"],
    max_vertical_gap: float,
    max_horizontal_gap: float,
) -> bool:
    """Determine if two clusters of image rects on a page belong to the same figure."""
    for ra in cluster_a:
        for rb in cluster_b:
            if ra.intersects(rb):
                return True

            v_gap = max(0.0, max(ra.y0 - rb.y1, rb.y0 - ra.y1))
            h_gap = max(0.0, max(ra.x0 - rb.x1, rb.x0 - ra.x1))

            h_overlap = max(0.0, min(ra.x1, rb.x1) - max(ra.x0, rb.x0))
            v_overlap = max(0.0, min(ra.y1, rb.y1) - max(ra.y0, rb.y0))

            # Vertically close and horizontally overlapping or close
            if v_gap <= max_vertical_gap and (h_overlap > 0 or h_gap <= max_horizontal_gap):
                return True

            # Horizontally close and vertically overlapping
            if h_gap <= max_horizontal_gap and v_overlap > 0:
                return True

    return False


def _find_caption_near_rect(
    page: "fitz.Page",
    rect: "fitz.Rect",
    search_below_pt: float = 140.0,
) -> Optional[str]:
    """Search text blocks on the page near a figure bounding box for a caption."""
    import fitz

    try:
        blocks = page.get_text("blocks")
        page_rect = page.rect

        # Search region immediately below figure rect
        search_region_below = fitz.Rect(
            rect.x0 - 30,
            rect.y1 - 5,
            rect.x1 + 30,
            min(page_rect.height, rect.y1 + search_below_pt),
        )

        below_text = ""
        for b in blocks:
            b_rect = fitz.Rect(b[0], b[1], b[2], b[3])
            if b_rect.intersects(search_region_below):
                below_text += " " + b[4]

        caption = _extract_caption(below_text)
        if caption:
            return caption

        # Search region immediately above figure rect
        search_region_above = fitz.Rect(
            rect.x0 - 30,
            max(0, rect.y0 - 60),
            rect.x1 + 30,
            rect.y0 + 5,
        )
        above_text = ""
        for b in blocks:
            b_rect = fitz.Rect(b[0], b[1], b[2], b[3])
            if b_rect.intersects(search_region_above):
                above_text += " " + b[4]

        caption = _extract_caption(above_text)
        if caption:
            return caption

        # Full page text fallback
        return _extract_caption(page.get_text("text"))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Main Extractor
# ---------------------------------------------------------------------------

class DiagramExtractor:
    """
    Extracts textbook figures from uploaded PDF files.

    Used during document ingestion.
    """

    def extract_and_store(
        self,
        pdf_path: Path,
        document_id: uuid.UUID,
        db: "Session",
        source_filename: Optional[str] = None,
        topic_hint: Optional[str] = None,
    ) -> list[dict]:
        """
        Extract logical figures from a PDF and store metadata in the database.
        """
        if not pdf_path.exists():
            logger.warning("DiagramExtractor: PDF not found at %s", pdf_path)
            return []

        doc_id_str = str(document_id)
        src_name = source_filename or pdf_path.name

        try:
            import fitz
        except ImportError:
            logger.error(
                "PyMuPDF (fitz) is not installed. "
                "Cannot extract diagrams. Install with: pip install pymupdf"
            )
            return []

        try:
            pdf = fitz.open(str(pdf_path))
        except Exception as exc:
            logger.error(
                "DiagramExtractor: Failed to open PDF %s: %s",
                pdf_path,
                exc,
            )
            return []

        diagram_storage_dir = _diagram_dir(doc_id_str)
        total_pages = len(pdf)

        extracted: list[dict] = []
        seen_hashes: set[str] = set()

        raw_candidates_evaluated = 0
        logical_figures_formed = 0
        skipped_tiny = 0
        skipped_duplicate = 0

        image_index_counter = 0

        for page_number in range(1, total_pages + 1):
            page = pdf[page_number - 1]

            page_res, stats = self._process_page(
                page=page,
                page_number=page_number,
                document_id=document_id,
                doc_id_str=doc_id_str,
                src_name=src_name,
                topic_hint=topic_hint,
                diagram_storage_dir=diagram_storage_dir,
                db=db,
                seen_hashes=seen_hashes,
                start_image_index=image_index_counter,
            )

            extracted.extend(page_res)
            image_index_counter += len(page_res)

            raw_candidates_evaluated += stats["raw_candidates"]
            logical_figures_formed += stats["logical_figures"]
            skipped_tiny += stats["skipped_tiny"]
            skipped_duplicate += stats["skipped_duplicate"]

        pdf.close()

        logger.info(
            "DiagramExtractor Summary for '%s' (%d pages):\n"
            "  - Raw image candidates evaluated : %d\n"
            "  - Logical figure clusters formed : %d\n"
            "  - Accepted diagrams saved        : %d\n"
            "  - Skipped (tiny/margins/lines)   : %d\n"
            "  - Skipped (perceptual duplicate) : %d",
            src_name,
            total_pages,
            raw_candidates_evaluated,
            logical_figures_formed,
            len(extracted),
            skipped_tiny,
            skipped_duplicate,
        )

        return extracted

    def _process_page(
        self,
        page: "fitz.Page",
        page_number: int,
        document_id: uuid.UUID,
        doc_id_str: str,
        src_name: str,
        topic_hint: Optional[str],
        diagram_storage_dir: Path,
        db: "Session",
        seen_hashes: set[str],
        start_image_index: int,
    ) -> tuple[list[dict], dict]:
        """
        Process a single page: detect candidate rects, cluster into figures, crop, and save.
        """
        import fitz
        from app.database.repositories.diagram_repository import create_diagram

        results: list[dict] = []
        stats = {
            "raw_candidates": 0,
            "logical_figures": 0,
            "skipped_tiny": 0,
            "skipped_duplicate": 0,
        }

        try:
            page_rect = page.rect
            page_area = page_rect.width * page_rect.height
            page_text = page.get_text("text")

            header_top = page_rect.height * HEADER_MARGIN_RATIO
            footer_bottom = page_rect.height * FOOTER_MARGIN_RATIO

            image_info_list = page.get_images(full=True)
            candidate_rects: list[fitz.Rect] = []

            for img_info in image_info_list:
                xref = img_info[0]
                rects = page.get_image_rects(xref)

                for r in rects:
                    stats["raw_candidates"] += 1
                    # Intersect with page bounds
                    r = r & page_rect
                    if r.is_empty:
                        stats["skipped_tiny"] += 1
                        continue

                    # Header/footer filter
                    if (r.y1 < header_top or r.y0 > footer_bottom) and r.height < (page_rect.height * 0.20):
                        stats["skipped_tiny"] += 1
                        continue

                    # Minimum dimensions filter
                    if r.width < MIN_RECT_WIDTH_PT or r.height < MIN_RECT_HEIGHT_PT:
                        stats["skipped_tiny"] += 1
                        continue

                    # Minimum area filter
                    if (r.width * r.height) < (page_area * MIN_PAGE_AREA_FRACTION) and (r.width * r.height) < 10000.0:
                        stats["skipped_tiny"] += 1
                        continue

                    # Aspect ratio filter (ignore thin divider lines / vertical borders)
                    aspect = r.width / max(1.0, r.height)
                    if aspect > 10.0 or aspect < 0.1:
                        stats["skipped_tiny"] += 1
                        continue

                    candidate_rects.append(r)

            # Cluster candidate rects into logical figures
            merged_figure_rects = _cluster_rects(candidate_rects)
            stats["logical_figures"] = len(merged_figure_rects)

            image_idx = start_image_index
            for fig_rect in merged_figure_rects:
                # Add small padding around the logical figure bounds
                padded_rect = fitz.Rect(
                    max(0, fig_rect.x0 - 8),
                    max(0, fig_rect.y0 - 8),
                    min(page_rect.width, fig_rect.x1 + 8),
                    min(page_rect.height, fig_rect.y1 + 8),
                )

                # Render crop at 180 DPI
                pix = page.get_pixmap(clip=padded_rect, dpi=CROP_DPI)
                img_data = pix.tobytes("png")
                pil_img = Image.open(io.BytesIO(img_data))

                # Visual hash deduplication
                img_hash = _compute_image_hash(pil_img)
                if img_hash and img_hash in seen_hashes:
                    stats["skipped_duplicate"] += 1
                    continue
                if img_hash:
                    seen_hashes.add(img_hash)

                # Resize if exceeding max dimension
                if pil_img.width > MAX_IMAGE_DIMENSION_PX or pil_img.height > MAX_IMAGE_DIMENSION_PX:
                    pil_img.thumbnail(
                        (MAX_IMAGE_DIMENSION_PX, MAX_IMAGE_DIMENSION_PX),
                        Image.Resampling.LANCZOS,
                    )

                filename = f"p{page_number}_i{image_idx}.png"
                img_path = diagram_storage_dir / filename
                pil_img.save(img_path, format="PNG", optimize=True)

                caption = _find_caption_near_rect(page, padded_rect)
                context_text = _clean_text(page_text[:500]) if page_text else None
                topic = _clean_text(topic_hint or self._infer_topic(caption, context_text))

                relative_path = _relative_image_path(doc_id_str, filename)

                diagram = create_diagram(
                    db,
                    document_id=document_id,
                    page=page_number,
                    image_index=image_idx,
                    image_path=relative_path,
                    source_filename=src_name,
                    caption=caption,
                    context_text=context_text,
                    topic=topic,
                    is_full_page=False,
                    width=pil_img.width,
                    height=pil_img.height,
                )

                results.append({
                    "diagram_id": str(diagram.id),
                    "document_id": str(diagram.document_id),
                    "page": diagram.page,
                    "image_path": relative_path,
                    "caption": caption,
                    "context_text": context_text,
                    "topic": topic,
                    "is_full_page": False,
                    "width": pil_img.width,
                    "height": pil_img.height,
                })
                image_idx += 1

            # Fallback: full-page render if no candidate figures found but page is visual
            if not results and self._should_render_full_page(page_text, page_number):
                fallback_res = self._render_full_page_fallback(
                    page=page,
                    page_number=page_number,
                    document_id=document_id,
                    doc_id_str=doc_id_str,
                    src_name=src_name,
                    topic_hint=topic_hint,
                    page_text=page_text,
                    diagram_storage_dir=diagram_storage_dir,
                    db=db,
                    seen_hashes=seen_hashes,
                    image_index=image_idx,
                )
                if fallback_res is not None:
                    results.append(fallback_res)

        except Exception as exc:
            logger.error(
                "DiagramExtractor: Error processing page %d of '%s': %s",
                page_number,
                src_name,
                exc,
            )

        return results, stats

    def _should_render_full_page(
        self,
        page_text: str,
        page_number: int,
    ) -> bool:
        """Decide if a full-page render fallback is warranted (pages 2+, < 80 words)."""
        if page_number < 2:
            return False
        word_count = len(page_text.split())
        return word_count < 80

    def _render_full_page_fallback(
        self,
        page: "fitz.Page",
        page_number: int,
        document_id: uuid.UUID,
        doc_id_str: str,
        src_name: str,
        topic_hint: Optional[str],
        page_text: str,
        diagram_storage_dir: Path,
        db: "Session",
        seen_hashes: set[str],
        image_index: int,
    ) -> Optional[dict]:
        """Render the full page as a fallback image for vector-only figure pages."""
        from app.database.repositories.diagram_repository import create_diagram

        try:
            import fitz
            pixmap = page.get_pixmap(dpi=FALLBACK_PAGE_DPI)
            img_data = pixmap.tobytes("png")
            pil_img = Image.open(io.BytesIO(img_data))

            img_hash = _compute_image_hash(pil_img)
            if img_hash and img_hash in seen_hashes:
                return None
            if img_hash:
                seen_hashes.add(img_hash)

            if pil_img.width > MAX_IMAGE_DIMENSION_PX or pil_img.height > MAX_IMAGE_DIMENSION_PX:
                pil_img.thumbnail(
                    (MAX_IMAGE_DIMENSION_PX, MAX_IMAGE_DIMENSION_PX),
                    Image.Resampling.LANCZOS,
                )

            filename = f"p{page_number}_fullpage.png"
            img_path = diagram_storage_dir / filename
            pil_img.save(img_path, format="PNG", optimize=True)

            caption = _extract_caption(page_text)
            context_text = page_text[:500].strip() if page_text else None
            topic = topic_hint or self._infer_topic(caption, context_text)

            relative_path = _relative_image_path(doc_id_str, filename)

            diagram = create_diagram(
                db,
                document_id=document_id,
                page=page_number,
                image_index=image_index,
                image_path=relative_path,
                source_filename=src_name,
                caption=caption,
                context_text=context_text,
                topic=topic,
                is_full_page=True,
                width=pil_img.width,
                height=pil_img.height,
            )

            return {
                "diagram_id": str(diagram.id),
                "document_id": str(diagram.document_id),
                "page": diagram.page,
                "image_path": relative_path,
                "caption": caption,
                "context_text": context_text,
                "topic": topic,
                "is_full_page": True,
                "width": pil_img.width,
                "height": pil_img.height,
            }
        except Exception as exc:
            logger.warning(
                "DiagramExtractor: Full-page fallback failed for page %d: %s",
                page_number,
                exc,
            )
            return None

    def _infer_topic(
        self,
        caption: Optional[str],
        context_text: Optional[str],
    ) -> Optional[str]:
        """Infer topic label from caption or context text."""
        if caption:
            cleaned = re.sub(
                r"^(fig(?:ure)?\.?\s*\d+[\.\-:\s]+|diagram\s+\d+[\.\-:\s]+)",
                "",
                caption,
                flags=re.IGNORECASE,
            ).strip()
            if cleaned and len(cleaned) > 3:
                return cleaned[:100]

        if context_text:
            lines = [l.strip() for l in context_text.splitlines() if l.strip()]
            for line in lines[:3]:
                if len(line) > 10 and len(line) < 120:
                    return line[:100]

        return None
