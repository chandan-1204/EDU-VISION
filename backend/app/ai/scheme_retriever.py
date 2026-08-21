"""
app/ai/scheme_retriever.py
--------------------------

Phase 21 — VTU Scheme of Evaluation Intelligence.

Provides:
  - is_scheme_document(): Detect Scheme & Solutions docs from filename/metadata.
  - SchemeRetriever: Secure retrieval of Scheme & Solutions chunks.
  - extract_scheme_info(): Grounded extraction of evaluation points and mark allocations.
  - analyze_scheme_chunks(): Aggregated Scheme analysis.

SECURITY:
  Reuses existing is_document_accessible() and get_accessible_document_ids().
  Private Scheme documents are never exposed to unauthorized users.
  Follows identical RBAC rules as the text Retriever.

GROUNDING RULES:
  - NEVER fabricate evaluation points or mark distributions.
  - Only report mark splits explicitly present in retrieved chunks.
  - If no Scheme documents exist, return safe empty fallback.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List, Optional
from uuid import UUID

from app.ai.retriever import Retriever

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Scheme document filename/metadata detection patterns
# ---------------------------------------------------------------------------

_SCHEME_PATTERNS: list[str] = [
    r"scheme[-_\s]?(?:and[-_\s]?)?solutions?",
    r"scheme[-_\s]?solutions?",
    r"scheme[-_\s]?of[-_\s]?eval(?:uation)?",
    r"eval(?:uation)?[-_\s]?scheme",
    r"(?:^|[-_\s])sch[-_\s]?[a-zA-Z0-9]+",  # e.g. SCH_BCS501, SCH-BCS501
    r"(?:^|[-_\s\.])scheme(?:[-_\s\.]|$)",
    r"(?:^|[-_\s\.])solutions?(?:[-_\s\.]|$)",
]

_EXCLUSION_PATTERNS: list[str] = [
    r"textbook",
    r"lecture[-_\s]?note",
    r"study[-_\s]?material",
    r"syllabus",
]

# ---------------------------------------------------------------------------
# Regex patterns for mark allocations & question metadata
# ---------------------------------------------------------------------------

_MARKS_PATTERN = re.compile(
    r"(?:^|\s|\(|\[)(\d{1,2})\s*(?:marks?|m\b|M\b)(?:\s*[\)\]]|\s|$)",
    re.IGNORECASE | re.MULTILINE,
)

_MODULE_PATTERN = re.compile(
    r"\b(?:module|mod|unit)[.\s\-_]*([1-5])\b",
    re.IGNORECASE,
)

# Pattern matching explicit itemized mark allocations (e.g. "Definition - 2 marks", "Working: 4M", "Diagram 2 Marks", "Marks Allocation: Process Explanation 6Marks")
_EXPLICIT_MARK_ALLOC_PATTERN = re.compile(
    r"(?:^|\n|[\*;•\-]\s*)([A-Za-z0-9 \t/,\-\(\)\:]{2,60}?)\s*(?:[\:\=—\-\–]|\s+[-—]\s+|\s*\(|\s+)\s*(\d{1,2})\s*(?:marks?|m\b|M\b)\)?",
    re.IGNORECASE,
)

_DIAGRAM_KEYWORD_PATTERN = re.compile(
    r"\b(?:diagram|figure|fig|sketch|illustration|draw)\b",
    re.IGNORECASE,
)

_EQUATION_KEYWORD_PATTERN = re.compile(
    r"\b(?:equation|formula|expression|mathematical|notation)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class ExtractedSchemeInfo:
    """Structured evaluation info extracted from a Scheme & Solutions chunk."""
    question_text: str = ""
    question_number: Optional[str] = None
    module: Optional[str] = None
    marks: Optional[int] = None
    evaluation_points: List[str] = field(default_factory=list)
    mark_allocation: Dict[str, int] = field(default_factory=dict)
    expected_answer_components: List[str] = field(default_factory=list)
    diagram_required: bool = False
    equation_required: bool = False
    subject: Optional[str] = None


@dataclass
class SchemeAnalysis:
    """Aggregated analysis of retrieved Scheme & Solutions chunks."""
    scheme_available: bool = False
    retrieved_chunks_count: int = 0
    extracted_schemes: List[ExtractedSchemeInfo] = field(default_factory=list)
    expected_points: List[str] = field(default_factory=list)
    mark_distribution: Dict[str, int] = field(default_factory=dict)
    diagram_required: bool = False
    equation_required: bool = False
    scheme_coverage: float = 0.0


# ---------------------------------------------------------------------------
# Document type detection
# ---------------------------------------------------------------------------

def is_scheme_document(
    filename: str = "",
    metadata: Optional[Dict[str, Any]] = None,
) -> bool:
    """
    Detect whether a document is a VTU Scheme & Solutions document.

    Checks filename and metadata. Rejects textbooks, syllabus, and raw question papers
    that lack scheme/solution indications.

    Args:
        filename: Document filename string.
        metadata: Optional metadata dictionary.

    Returns:
        True if the document is a Scheme & Solutions document.
    """
    search_text = (filename or "").lower()

    if metadata:
        for key in ("title", "subject", "original_name", "source_filename", "source"):
            val = metadata.get(key)
            if val:
                search_text += " " + str(val).lower()

    # Reject clear textbook/notes markers
    for excl in _EXCLUSION_PATTERNS:
        if re.search(excl, search_text, re.IGNORECASE):
            return False

    # Reject plain question papers if no scheme/solution/sch marker is present
    if ("question paper" in search_text or "prev year" in search_text or "qp-" in search_text) and not any(kw in search_text for kw in ["scheme", "solution", "sch_"]):
        return False

    # Match scheme patterns
    for pat in _SCHEME_PATTERNS:
        if re.search(pat, search_text, re.IGNORECASE):
            return True

    return False


# ---------------------------------------------------------------------------
# Helper functions for OCR normalization and garbage filtering
# ---------------------------------------------------------------------------

def normalize_ocr_text(text: str) -> str:
    """Normalize OCR spacing e.g., '6Marks' -> '6 Marks', collapse whitespace."""
    if not text:
        return ""
    # Space out digits attached to 'Marks' or 'M' e.g. "6Marks" -> "6 Marks", "2marks" -> "2 Marks"
    res = re.sub(r"(\d+)\s*(marks?|m\b)", r"\1 Marks", text, flags=re.IGNORECASE)
    # Collapse multiple whitespace
    res = re.sub(r"[ \t]+", " ", res)
    return res


def clean_evaluation_label(label: str) -> str:
    """Clean OCR prefixes and trailing punctuation from evaluation label."""
    if not label:
        return ""
    # Strip leading whitespace before running prefix removal
    cleaned = label.strip()
    cleaned = re.sub(
        r"^(?:marks?\s*allocation|allocation|marks?|q\.\d+|module\s*\d+|unit\s*\d+)\s*[\:\=\-—\–\s]*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"[\s\:\-\—\–]+\d+\s*marks?.*$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"^[=\;\:\|\-\_\.\, \t\*\•]+", "", cleaned)
    cleaned = re.sub(r"[=\;\:\|\-\_\.\, \t]+$", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if not cleaned:
        return ""

    # Normalize capitalization nicely
    return cleaned.title()


def is_valid_evaluation_point(point: str) -> bool:
    """Check if point is a clean, meaningful evaluation point (rejecting OCR garbage)."""
    if not point or not isinstance(point, str):
        return False

    cleaned = point.strip()
    if len(cleaned) < 3:
        return False

    # Must contain at least 3 alphabetic characters
    alpha_count = sum(1 for c in cleaned if c.isalpha())
    if alpha_count < 3:
        return False

    # Reject strings starting with or consisting of malformed OCR characters (= ;, : |, etc.)
    lower = cleaned.lower()
    if lower in {"= ; mark", "; mark", "= mark", "| mark", "mark", "marks", "= ;", "rio fram", "mark allocation"}:
        return False

    if re.match(r"^[=\;\:\|\-\_\.\, \t]+", cleaned) and len(re.sub(r"^[=\;\:\|\-\_\.\, \t]+", "", cleaned)) < 3:
        return False

    if re.search(r"^[=\;\:\s\|]+\s*mark", lower):
        return False

    # Check ratio of alphabetic chars vs total length
    letters_and_spaces = sum(1 for c in cleaned if c.isalpha() or c.isspace())
    if letters_and_spaces / len(cleaned) < 0.4:
        return False

    return True


# ---------------------------------------------------------------------------
# Scheme info extraction from chunk content
# ---------------------------------------------------------------------------

def extract_scheme_info(
    chunk_content: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> ExtractedSchemeInfo:
    """
    Extract structured Scheme evaluation points and explicit mark allocations.

    Only returns values explicitly found in chunk text — no invented mark splits.

    Args:
        chunk_content: Text of retrieved chunk.
        metadata: Optional chunk metadata.

    Returns:
        ExtractedSchemeInfo populated with found evaluation data.
    """
    normalized_content = normalize_ocr_text(chunk_content)
    info = ExtractedSchemeInfo(question_text=normalized_content[:500])

    # Extract overall question marks if present (prefer standard full VTU question marks 5, 6, 7, 8, 10, 12, 15, 20)
    marks_matches = _MARKS_PATTERN.findall(normalized_content)
    if marks_matches:
        valid_marks = []
        for m_str in marks_matches:
            try:
                m_val = int(m_str)
                if m_val in {2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20}:
                    valid_marks.append(m_val)
            except ValueError:
                pass
        if valid_marks:
            # Prefer standard question marks (5..20) over small itemized sub-marks (2..4)
            vtu_std = [m for m in valid_marks if m in {5, 6, 7, 8, 10, 12, 15, 20}]
            info.marks = max(vtu_std) if vtu_std else valid_marks[0]

    # Extract module
    mod_match = _MODULE_PATTERN.search(normalized_content)
    if mod_match:
        info.module = f"Module {mod_match.group(1)}"

    # Detect question number (e.g. Q.1 a, 2a, 3(b))
    q_num_match = re.search(
        r"^(?:Q(?:uestion)?\s*|Q\.?\s*)?(\d+[a-d]?)\s*[.):]",
        normalized_content.strip(),
        re.IGNORECASE,
    )
    if q_num_match:
        info.question_number = q_num_match.group(1)

    # Detect diagram and equation requirement
    info.diagram_required = bool(_DIAGRAM_KEYWORD_PATTERN.search(normalized_content))
    info.equation_required = bool(_EQUATION_KEYWORD_PATTERN.search(normalized_content))

    # Extract explicit itemized mark allocations (e.g. "Definition - 2 marks", "Process Explanation 6Marks")
    mark_alloc: Dict[str, int] = {}
    eval_points: List[str] = []

    alloc_matches = _EXPLICIT_MARK_ALLOC_PATTERN.findall(normalized_content)
    for component_raw, mark_str in alloc_matches:
        comp_clean = clean_evaluation_label(component_raw)
        if is_valid_evaluation_point(comp_clean):
            try:
                m_int = int(mark_str)
                mark_alloc[comp_clean] = m_int
                if comp_clean not in eval_points:
                    eval_points.append(comp_clean)
            except ValueError:
                pass

    # If no explicit mark alloc was matched via regex, attempt key heading / line extraction
    if not eval_points:
        lines = [line.strip() for line in normalized_content.splitlines() if line.strip()]
        for line in lines:
            # Bullet point or short evaluation point line
            if re.match(r"^[\*•\-]\s*([A-Za-z0-9\s/,\-\(\)]{3,60})$", line):
                raw_pt = re.sub(r"^[\*•\-]\s*", "", line).strip()
                pt = clean_evaluation_label(raw_pt)
                if is_valid_evaluation_point(pt) and pt not in eval_points:
                    eval_points.append(pt)
            elif "mark" in line.lower() or "allocation" in line.lower() or "solution" in line.lower():
                raw_line = re.sub(r"^(?:marks?|allocation|solution|note|q\.?\d+)\s*[:\-]\s*", "", line, flags=re.IGNORECASE).strip()
                pt = clean_evaluation_label(raw_line)
                if is_valid_evaluation_point(pt) and pt not in eval_points:
                    eval_points.append(pt)

    info.mark_allocation = mark_alloc
    info.evaluation_points = eval_points
    info.expected_answer_components = list(eval_points)

    if metadata:
        info.subject = metadata.get("subject") or metadata.get("title")

    return info


# ---------------------------------------------------------------------------
# Aggregated Scheme Analysis
# ---------------------------------------------------------------------------

def analyze_scheme_chunks(
    chunks: List[Dict[str, Any]],
    query: str = "",
) -> SchemeAnalysis:
    """
    Analyze retrieved Scheme chunks to compile expected evaluation points
    and explicit mark distribution.

    Args:
        chunks: List of retrieved chunk dicts with 'content' and 'metadata'.
        query: Student question string.

    Returns:
        SchemeAnalysis with grounded evaluation fields.
    """
    if not chunks:
        return SchemeAnalysis(scheme_available=False)

    extracted_schemes: List[ExtractedSchemeInfo] = []
    combined_points: List[str] = []
    combined_alloc: Dict[str, int] = {}
    diagram_req = False
    equation_req = False

    for chunk in chunks:
        content = chunk.get("content", "")
        meta = chunk.get("metadata", {})

        if not content or not content.strip():
            continue

        info = extract_scheme_info(content, meta)
        extracted_schemes.append(info)

        for pt in info.evaluation_points:
            if is_valid_evaluation_point(pt) and pt not in combined_points:
                combined_points.append(pt)

        for k, v in info.mark_allocation.items():
            if is_valid_evaluation_point(k):
                combined_alloc[k] = v

        if info.diagram_required:
            diagram_req = True
        if info.equation_required:
            equation_req = True

    if not extracted_schemes:
        return SchemeAnalysis(scheme_available=False)

    return SchemeAnalysis(
        scheme_available=True,
        retrieved_chunks_count=len(chunks),
        extracted_schemes=extracted_schemes,
        expected_points=combined_points[:10],
        mark_distribution=combined_alloc,
        diagram_required=diagram_req,
        equation_required=equation_req,
        scheme_coverage=0.0,  # Updated during answer validation
    )


# ---------------------------------------------------------------------------
# SchemeRetriever Class
# ---------------------------------------------------------------------------

class SchemeRetriever:
    """
    Retrieves VTU Scheme & Solutions document chunks from ChromaDB.

    Enforces identical document access security rules as the text Retriever:
      - Case 1: allowed_document_ids provided -> use directly.
      - Case 2: db + user_id -> look up accessible IDs.
      - Case 3: document_id only -> use directly.
    """

    def __init__(self, retriever: Retriever | None = None) -> None:
        self._retriever = retriever or Retriever()

    def retrieve(
        self,
        query: str,
        topic: str = "",
        important_keywords: Optional[List[str]] = None,
        marks: Optional[int] = None,
        module: Optional[str] = None,
        document_id: UUID | str | None = None,
        user_id: UUID | str | None = None,
        db: Optional["Session"] = None,
        allowed_document_ids: Optional[List[UUID | str]] = None,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant Scheme & Solutions chunks.

        Args:
            query: The student's question.
            topic: Primary topic.
            important_keywords: Important technical concepts.
            marks: Optional marks filter.
            module: Optional module filter.
            document_id: Optional specific document filter.
            user_id: Authenticated user ID.
            db: Database session.
            allowed_document_ids: Pre-computed accessible document IDs.
            top_k: Max scheme chunks to return.

        Returns:
            List of Scheme & Solutions chunks (max top_k).
        """
        try:
            # Build focused query with keywords
            query_parts = [query]
            if topic:
                query_parts.append(topic)
            if important_keywords:
                query_parts.extend(important_keywords[:5])
            query_parts.append("scheme solution marks allocation evaluation points")
            combined_query = " ".join(query_parts)[:512]

            raw_chunks = self._retriever.retrieve(
                query=combined_query,
                top_k=top_k * 2,  # retrieve extra then filter
                document_id=document_id,
                user_id=user_id,
                db=db,
                allowed_document_ids=allowed_document_ids,
            )
        except (PermissionError, ValueError):
            raise
        except Exception as exc:
            logger.warning("SchemeRetriever: retrieval error: %s", exc)
            return []

        # Filter to Scheme & Solutions documents only
        scheme_chunks = []
        for chunk in raw_chunks:
            meta = chunk.get("metadata", {})
            fname = meta.get("source_filename") or meta.get("filename") or meta.get("source") or ""
            if is_scheme_document(filename=fname, metadata=meta):
                scheme_chunks.append(chunk)
                if len(scheme_chunks) >= top_k:
                    break

        logger.info(
            "SchemeRetriever: %d Scheme chunk(s) found out of %d raw chunk(s).",
            len(scheme_chunks),
            len(raw_chunks),
        )
        return scheme_chunks
