"""
app/ai/previous_question_retriever.py
--------------------------------------

Phase 20 — VTU Previous Question Paper Intelligence.

Provides:
  - is_question_paper_document(): Detect question paper docs from filename/metadata.
  - PreviousQuestionRetriever: Secure retrieval of previous exam question chunks.
  - extract_question_info(): Deterministic extraction of marks/module/year.
  - analyze_previous_questions(): Evidence-based frequency and similarity analysis.

SECURITY:
  Reuses existing is_document_accessible() and get_accessible_document_ids().
  Private question papers are never exposed to other users.
  Follows identical RBAC rules as the text Retriever.

GROUNDING RULES:
  - NEVER fabricate previous questions, years, or frequencies.
  - Only report values actually present in retrieved chunks.
  - If no question papers are found, return safe empty fallback.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import TYPE_CHECKING, Any, Dict, List, Optional
from uuid import UUID

from app.ai.retriever import Retriever

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Question paper filename/metadata detection patterns
# ---------------------------------------------------------------------------

_QUESTION_PAPER_PATTERNS: list[str] = [
    r"question[-_\s]?paper",
    r"previous[-_\s]?question",
    r"previous[-_\s]?year",
    r"prev[-_\s]?year",
    r"vtu[-_\s]?question",
    r"see[-_\s]?question",
    r"exam[-_\s]?paper",
    r"question[-_\s]?bank",
    r"qp[-_\s]?\d{2,4}",          # e.g. qp2024, qp-24
    r"\bsee\b.*\bexam\b",
    r"\bexam\b.*\bpaper\b",
]

_TEXTBOOK_EXCLUSION_PATTERNS: list[str] = [
    r"textbook",
    r"lecture[-_\s]?note",
    r"study[-_\s]?material",
    r"syllabus",
    r"scheme",
]

# ---------------------------------------------------------------------------
# Year extraction pattern
# ---------------------------------------------------------------------------

_YEAR_PATTERN = re.compile(
    r"\b(20\d{2}|19\d{2}|jan(?:uary)?[-/]20\d{2}|jul(?:y)?[-/]20\d{2}|"
    r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[-\s/]?20\d{2})\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Marks extraction pattern (VTU-style: "[5 marks]", "(10M)", "5 Marks", etc.)
# ---------------------------------------------------------------------------

_MARKS_PATTERN = re.compile(
    r"(?:^|\s|\()(\d{1,2})\s*(?:marks?|m\b|M\b)(?:\s*\)|\s|$)",
    re.IGNORECASE | re.MULTILINE,
)

# ---------------------------------------------------------------------------
# Module extraction pattern
# ---------------------------------------------------------------------------

_MODULE_PATTERN = re.compile(
    r"\b(?:module|mod|unit)[.\s\-_]*([1-5])\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class ExtractedQuestionInfo:
    """Structured information extracted from a question-paper chunk."""
    question_text: str = ""
    marks: Optional[int] = None
    module: Optional[str] = None
    subject: Optional[str] = None
    exam_year: Optional[str] = None
    question_number: Optional[str] = None
    topic: Optional[str] = None


@dataclass
class PreviousQuestionAnalysis:
    """Aggregated analysis of retrieved previous question paper chunks."""
    question_count: int = 0
    similar_questions: List[str] = field(default_factory=list)
    frequently_asked_topics: List[str] = field(default_factory=list)
    frequently_asked_marks: List[int] = field(default_factory=list)
    exam_years: List[str] = field(default_factory=list)
    extracted_questions: List[ExtractedQuestionInfo] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Document type detection
# ---------------------------------------------------------------------------

def is_question_paper_document(
    filename: str = "",
    metadata: Optional[Dict[str, Any]] = None,
) -> bool:
    """
    Detect whether a document is a previous VTU question paper.

    Detection is based on filename and available metadata (title, subject).
    Textbook documents are explicitly excluded to prevent misclassification.

    Args:
        filename: Document filename or original_name string.
        metadata: Optional document metadata dict (may contain 'title', 'subject', etc.).

    Returns:
        True if the document is likely a previous question paper.
    """
    search_text = (filename or "").lower()

    if metadata:
        for key in ("title", "subject", "original_name", "source_filename", "source"):
            val = metadata.get(key)
            if val:
                search_text += " " + str(val).lower()

    # Reject clear textbook markers first
    for excl_pat in _TEXTBOOK_EXCLUSION_PATTERNS:
        if re.search(excl_pat, search_text, re.IGNORECASE):
            return False

    # Match question paper patterns
    for pat in _QUESTION_PAPER_PATTERNS:
        if re.search(pat, search_text, re.IGNORECASE):
            return True

    return False


# ---------------------------------------------------------------------------
# Question info extraction from chunk text
# ---------------------------------------------------------------------------

def extract_question_info(chunk_content: str, metadata: Optional[Dict[str, Any]] = None) -> ExtractedQuestionInfo:
    """
    Extract structured fields from a question-paper chunk.

    Only returns values actually found in the text — no invented values.

    Args:
        chunk_content: Raw text of the chunk.
        metadata: Optional chunk metadata from vector store.

    Returns:
        ExtractedQuestionInfo with populated fields where found.
    """
    info = ExtractedQuestionInfo(question_text=chunk_content[:500])

    # Extract marks
    marks_matches = _MARKS_PATTERN.findall(chunk_content)
    if marks_matches:
        for m_str in marks_matches:
            try:
                m_val = int(m_str)
                if m_val in {5, 6, 7, 8, 10}:
                    info.marks = m_val
                    break
            except ValueError:
                pass

    # Extract module
    mod_match = _MODULE_PATTERN.search(chunk_content)
    if mod_match:
        info.module = f"Module {mod_match.group(1)}"

    # Extract year
    year_matches = _YEAR_PATTERN.findall(chunk_content)
    if year_matches:
        raw = year_matches[0]
        # Normalize to 4-digit year
        year_match_4 = re.search(r"20\d{2}", raw)
        if year_match_4:
            info.exam_year = year_match_4.group(0)

    # Extract subject from metadata
    if metadata:
        info.subject = metadata.get("subject") or metadata.get("title")
        if not info.module:
            src = metadata.get("source_filename") or metadata.get("source") or ""
            mod_in_meta = _MODULE_PATTERN.search(src)
            if mod_in_meta:
                info.module = f"Module {mod_in_meta.group(1)}"

    # Try to detect question number patterns (e.g. "1a.", "Q3.", "5(a)")
    q_num_match = re.search(r"^(?:Q(?:uestion)?\s*)?(\d+[a-d]?)\s*[.):]", chunk_content.strip(), re.IGNORECASE)
    if q_num_match:
        info.question_number = q_num_match.group(1)

    return info


# ---------------------------------------------------------------------------
# Similarity utility
# ---------------------------------------------------------------------------

def _question_similarity(q1: str, q2: str) -> float:
    """Return SequenceMatcher similarity ratio between two question strings."""
    q1_n = q1.lower().strip()[:300]
    q2_n = q2.lower().strip()[:300]
    return SequenceMatcher(None, q1_n, q2_n).ratio()


# ---------------------------------------------------------------------------
# Aggregated analysis
# ---------------------------------------------------------------------------

def analyze_previous_questions(
    chunks: List[Dict[str, Any]],
    query: str = "",
    topic_keywords: Optional[List[str]] = None,
    similarity_threshold: float = 0.55,
) -> PreviousQuestionAnalysis:
    """
    Analyze retrieved previous question chunks to extract patterns.

    Evidence-based — only reports values actually present in retrieved chunks.
    Never fabricates questions, years, or frequencies.

    Args:
        chunks: List of retrieved chunk dicts with 'content' and 'metadata'.
        query: The original student query (for similarity matching).
        topic_keywords: Optional topic keywords for matching.
        similarity_threshold: Minimum similarity score for "similar question" detection.

    Returns:
        PreviousQuestionAnalysis with populated, evidence-based fields.
    """
    if not chunks:
        return PreviousQuestionAnalysis()

    extracted_list: List[ExtractedQuestionInfo] = []
    all_years: List[str] = []
    all_marks: List[int] = []
    similar_questions: List[str] = []
    topic_term_counts: Counter = Counter()

    for chunk in chunks:
        content = chunk.get("content", "")
        meta = chunk.get("metadata", {})

        if not content or not content.strip():
            continue

        info = extract_question_info(content, meta)
        extracted_list.append(info)

        if info.exam_year:
            all_years.append(info.exam_year)

        if info.marks:
            all_marks.append(info.marks)

        # Topic keyword counting from content
        if topic_keywords:
            content_lower = content.lower()
            for kw in topic_keywords:
                if kw.lower() in content_lower:
                    topic_term_counts[kw] += 1

        # Similarity to query
        if query and len(content.strip()) > 20:
            sim = _question_similarity(query, content)
            if sim >= similarity_threshold:
                # Take first 200 chars as representative question snippet
                snippet = content.strip()[:200].split("\n")[0].strip()
                if snippet and snippet not in similar_questions:
                    similar_questions.append(snippet)

    # Deduplicate and sort years
    unique_years = sorted(set(all_years), reverse=True)[:5]

    # Frequently asked marks (by occurrence count)
    marks_counter = Counter(all_marks)
    frequent_marks = [m for m, _ in marks_counter.most_common(3) if m in {5, 6, 7, 8, 10}]

    # Frequently asked topics (only from those actually in context)
    frequent_topics = [t for t, _ in topic_term_counts.most_common(5) if topic_term_counts[t] >= 1]

    return PreviousQuestionAnalysis(
        question_count=len(extracted_list),
        similar_questions=similar_questions[:5],
        frequently_asked_topics=frequent_topics,
        frequently_asked_marks=frequent_marks,
        exam_years=unique_years,
        extracted_questions=extracted_list,
    )


# ---------------------------------------------------------------------------
# Secure Previous Question Retriever
# ---------------------------------------------------------------------------

class PreviousQuestionRetriever:
    """
    Retrieves previous VTU exam question paper chunks from ChromaDB.

    Enforces the SAME document access security rules as the text Retriever:
      - Case 1: allowed_document_ids provided → use directly.
      - Case 2: db + user_id → look up accessible IDs.
      - Case 3: document_id only → use it directly (no DB check).

    Filters retrieved chunks to only those from question paper documents
    using is_question_paper_document() on chunk metadata.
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
        top_k: int = 8,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant previous question paper chunks.

        Args:
            query: The student's question or query.
            topic: Identified topic from QuestionAnalyzer.
            important_keywords: Important concept keywords.
            marks: Optional marks filter.
            module: Optional module filter.
            document_id: Optional specific document filter.
            user_id: Authenticated user ID.
            db: Database session for permission checks.
            allowed_document_ids: Pre-computed accessible document IDs.
            top_k: Max chunks to retrieve before filtering.

        Returns:
            List of question-paper chunks (may be empty if none found).
        """
        try:
            # Build a focused query combining topic and keywords
            query_parts = [query]
            if topic:
                query_parts.append(topic)
            if important_keywords:
                query_parts.extend(important_keywords[:5])
            combined_query = " ".join(query_parts)[:512]

            # Retrieve more chunks so we have a good pool to filter from
            raw_chunks = self._retriever.retrieve(
                query=combined_query,
                top_k=top_k * 2,  # retrieve extra, then filter
                document_id=document_id,
                user_id=user_id,
                db=db,
                allowed_document_ids=allowed_document_ids,
            )
        except (PermissionError, ValueError):
            # Re-raise security errors — never swallow them
            raise
        except Exception as exc:
            logger.warning("PreviousQuestionRetriever: retrieval error: %s", exc)
            return []

        # Filter to question-paper documents only
        qp_chunks = []
        for chunk in raw_chunks:
            meta = chunk.get("metadata", {})
            fname = meta.get("source_filename") or meta.get("filename") or meta.get("source") or ""
            if is_question_paper_document(filename=fname, metadata=meta):
                # Apply optional module filter
                if module:
                    content_lower = chunk.get("content", "").lower()
                    meta_str = str(meta).lower()
                    mod_num = re.search(r"\d", module)
                    if mod_num and mod_num.group(0) not in content_lower and mod_num.group(0) not in meta_str:
                        continue
                qp_chunks.append(chunk)
                if len(qp_chunks) >= top_k:
                    break

        logger.info(
            "PreviousQuestionRetriever: %d QP chunk(s) found from %d raw chunk(s).",
            len(qp_chunks),
            len(raw_chunks),
        )
        return qp_chunks
