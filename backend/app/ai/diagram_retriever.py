"""
app/ai/diagram_retriever.py
-----------------------------

VTU Textbook Diagram Retriever for EDU VISION — Phase 14.

Retrieves relevant textbook figures from the database based on:
  - Student question / topic
  - Allowed document IDs (same security rules as text retrieval)
  - Optional specific document_id filter

SECURITY:
  Uses the same document access security as the text Retriever.
  Students cannot access diagrams from another student's private document.
  Teacher-shared documents follow the same visibility rules.

Returns actual stored diagram metadata — never fabricates diagrams.
"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Optional
from uuid import UUID

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

from app.database.repositories.diagram_repository import (
    search_diagrams_by_keywords,
    search_diagrams_by_topic,
    get_diagrams_for_document,
)
from app.database.repositories.document_repository import (
    get_accessible_document_ids,
    is_document_accessible,
)

logger = logging.getLogger(__name__)


class DiagramRetriever:
    """
    Retrieves textbook diagram records from PostgreSQL.

    Enforces the same document access security rules as the text Retriever.
    """

    def retrieve(
        self,
        question: str,
        topic: str = "",
        important_keywords: Optional[list[str]] = None,
        document_id: UUID | str | None = None,
        user_id: UUID | str | None = None,
        db: Optional["Session"] = None,
        allowed_document_ids: Optional[list[UUID | str]] = None,
        top_k: int = 3,
    ) -> list[dict]:
        """
        Retrieve the most relevant textbook figures for a question.

        Access control mirrors the text Retriever exactly:
          - Case 1: allowed_document_ids provided → use directly.
          - Case 2: db + user_id → look up accessible IDs.
          - Case 3: document_id only → use it directly (no DB check).

        Args:
            question: The student's question text.
            topic: Identified topic from QuestionAnalyzer.
            important_keywords: Optional list of important concept keywords.
            document_id: Optional specific document to search within.
            user_id: Authenticated user ID for permission checks.
            db: Database session for permission and diagram queries.
            allowed_document_ids: Pre-computed list of accessible document IDs.
            top_k: Maximum number of diagrams to return (strictly 1 to 3).

        Returns:
            List of diagram result dicts with relevance_score.

        Raises:
            PermissionError: If document_id is provided but not accessible.
            ValueError: If document_id is provided but not found.
        """
        close_db_after = False
        if db is None:
            try:
                from app.database.database import SessionLocal
                db = SessionLocal()
                close_db_after = True
            except Exception as exc:
                logger.debug("DiagramRetriever: Fallback SessionLocal unavailable: %s", exc)
                db = None

        if db is None:
            # Without a DB session we cannot do any retrieval
            logger.debug(
                "DiagramRetriever: No database session provided, returning empty."
            )
            return []

        try:
            # Enforce maximum limit of 3 diagrams
            top_k = min(max(1, top_k), 3)

            # ------------------------------------------------------------------
            # Step 1: Resolve allowed document IDs (security enforcement)
            # ------------------------------------------------------------------
            resolved_ids: list[str] = self._resolve_allowed_ids(
                db=db,
                document_id=document_id,
                user_id=user_id,
                allowed_document_ids=allowed_document_ids,
            )

            if not resolved_ids:
                return []

            # ------------------------------------------------------------------
            # Step 2: Extract search keywords
            # ------------------------------------------------------------------
            search_keywords = self._extract_keywords(
                question=question,
                topic=topic,
                important_keywords=important_keywords,
            )

            # ------------------------------------------------------------------
            # Step 3: Query database for relevant diagrams
            # ------------------------------------------------------------------
            diagrams = []
            try:
                search_topic = self._build_search_topic(question, topic)
                diagrams = search_diagrams_by_topic(
                    db=db,
                    topic=search_topic,
                    allowed_document_ids=resolved_ids,
                    limit=30,
                )
                if not diagrams and search_keywords:
                    diagrams = search_diagrams_by_keywords(
                        db=db,
                        keywords=search_keywords,
                        allowed_document_ids=resolved_ids,
                        limit=30,
                    )

                # Security-scoped fallback: if requested document_id has no diagrams, search all accessible documents
                if not diagrams and document_id is not None:
                    accessible_ids = get_accessible_document_ids(db, user_id=user_id)
                    if accessible_ids and set(accessible_ids) != set(resolved_ids):
                        diagrams = search_diagrams_by_topic(
                            db=db,
                            topic=search_topic,
                            allowed_document_ids=accessible_ids,
                            limit=30,
                        )
                        if not diagrams and search_keywords:
                            diagrams = search_diagrams_by_keywords(
                                db=db,
                                keywords=search_keywords,
                                allowed_document_ids=accessible_ids,
                                limit=30,
                            )
            except Exception as exc:
                logger.error("DiagramRetriever: Database query failed: %s", exc)
                return []

            if not diagrams:
                return []
        finally:
            if close_db_after and db is not None:
                try:
                    db.close()
                except Exception:
                    pass

        # ------------------------------------------------------------------
        # Step 4: Score and rank results
        # ------------------------------------------------------------------
        scored = self._score_diagrams(
            diagrams=diagrams,
            question=question,
            topic=topic,
            important_keywords=important_keywords,
            requested_document_id=document_id,
        )

        # Return top_k (max 3)
        results = scored[:top_k]

        logger.debug(
            "DiagramRetriever: Returning %d diagram(s) for question '%s'.",
            len(results),
            question[:50],
        )

        return results

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve_allowed_ids(
        self,
        db: "Session",
        document_id: UUID | str | None,
        user_id: UUID | str | None,
        allowed_document_ids: Optional[list[UUID | str]],
    ) -> list[str]:
        """
        Determine the list of accessible document IDs.

        Mirrors the logic in Retriever.retrieve() for security parity.
        """
        # Case 1: Explicit allowed_document_ids passed
        if allowed_document_ids is not None:
            allowed_str_ids = [str(doc_id) for doc_id in allowed_document_ids]

            if document_id is not None:
                doc_str_id = str(document_id)
                if doc_str_id not in allowed_str_ids:
                    raise PermissionError(
                        f"Access denied to document {document_id}"
                    )
                return [doc_str_id]
            else:
                return allowed_str_ids

        # Case 2: Database session passed
        if db is not None:
            if document_id is not None:
                accessible, doc = is_document_accessible(
                    db,
                    document_id=document_id,
                    user_id=user_id,
                )
                if doc is None:
                    raise ValueError(
                        f"Document {document_id} not found."
                    )
                if not accessible:
                    raise PermissionError(
                        f"Access denied to document {document_id}"
                    )
                return [str(document_id)]
            else:
                accessible_ids = get_accessible_document_ids(
                    db,
                    user_id=user_id,
                )
                if not accessible_ids and user_id is None:
                    # System fallback: when user_id is None, query all available document IDs in DB
                    from app.database.models.document import Document
                    accessible_ids = [str(d_id) for (d_id,) in db.query(Document.id).all()]
                return accessible_ids

        # Case 3: Only document_id (no auth check — permissive)
        if document_id is not None:
            return [str(document_id)]

        return []

    def _extract_keywords(
        self,
        question: str,
        topic: str,
        important_keywords: Optional[list[str]] = None,
    ) -> list[str]:
        """
        Extract search keywords and keyphrases from question, topic, and concepts.
        """
        keywords: list[str] = []

        if important_keywords:
            for kw in important_keywords:
                if kw and len(kw.strip()) >= 2:
                    keywords.append(kw.strip().lower())

        combined = (question + " " + topic).lower()

        stop_words = {
            "explain", "describe", "definition", "define", "detail", "role",
            "used", "with", "suitable", "diagram", "diagrams", "show", "figure",
            "draw", "sketch", "what", "how", "does", "from", "that", "this",
            "these", "those", "their", "there", "where", "when", "which", "while",
            "and", "the", "for", "using", "discuss", "are", "process", "processing"
        }

        # Multi-word keyphrases (2-3 words)
        words = re.findall(r"\b[a-zA-Z0-9\-]+\b", combined)
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i + 1]
            if w1 not in stop_words and w2 not in stop_words and len(w1) > 2 and len(w2) > 2:
                phrase = f"{w1} {w2}"
                if phrase not in keywords:
                    keywords.append(phrase)

        # Single words > 3 chars
        for w in words:
            if w not in stop_words and len(w) > 3 and w not in keywords:
                keywords.append(w)

        return keywords

    def _build_search_topic(self, question: str, topic: str) -> str:
        """
        Build a search string from the question and topic.
        """
        if topic and len(topic.strip()) > 3:
            return topic.strip()

        q_cleaned = re.sub(
            r"^(explain|define|describe|discuss|compare|differentiate|"
            r"list|what is|what are|how does|how do)\s+",
            "",
            question.strip(),
            flags=re.IGNORECASE,
        )
        return q_cleaned[:100].strip() or question[:100].strip()

    def _score_diagrams(
        self,
        diagrams: list,
        question: str,
        topic: str,
        important_keywords: Optional[list[str]] = None,
        requested_document_id: UUID | str | None = None,
    ) -> list[dict]:
        """
        Score and rank diagrams by keyword relevance.
        """
        search_keywords = self._extract_keywords(question, topic, important_keywords)
        req_doc_str = str(requested_document_id) if requested_document_id else None

        scored: list[tuple[float, dict]] = []

        for diagram in diagrams:
            score = 0.0

            caption = (diagram.caption or "").lower()
            diag_topic = (diagram.topic or "").lower()
            context = (diagram.context_text or "").lower()
            filename = (diagram.source_filename or "").lower()

            for kw in search_keywords:
                if not kw:
                    continue
                is_multiword = " " in kw

                if kw in caption:
                    score += 0.4 if is_multiword else 0.2
                if kw in diag_topic:
                    score += 0.35 if is_multiword else 0.15
                if kw in context:
                    score += 0.2 if is_multiword else 0.1
                if kw in filename:
                    score += 0.15 if is_multiword else 0.05

            if score == 0.0:
                continue

            # Prefer requested document
            if req_doc_str and str(diagram.document_id) == req_doc_str:
                score += 0.2

            # Prefer extracted figure over full page
            if not diagram.is_full_page:
                score += 0.1

            # Scale relevance_score between 0.1 and 1.0
            norm_score = max(0.1, min(1.0, round(score / 2.0, 4)))

            image_url = self._build_image_url(diagram.image_path)

            scored.append((score, {
                "diagram_id": str(diagram.id),
                "document_id": str(diagram.document_id),
                "page": diagram.page,
                "caption": diagram.caption,
                "image_url": image_url,
                "image_path": diagram.image_path,
                "topic": diagram.topic,
                "context_text": diagram.context_text,
                "is_full_page": diagram.is_full_page,
                "source_filename": diagram.source_filename,
                "relevance_score": norm_score,
            }))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored]

    def _build_image_url(self, image_path: str) -> str:
        """
        Convert a relative image_path to a URL that the frontend can use.

        The uploads directory is served as a static mount at /uploads/.
        So diagrams/doc_id/p1_i0.png → /uploads/diagrams/doc_id/p1_i0.png
        """
        return f"/uploads/{image_path}"
