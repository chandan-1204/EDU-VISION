"""
app/ai/rag_pipeline.py
----------------------

Retrieval-Augmented Generation pipeline for EDU VISION.

Phase 14 upgrade:
  - Original ask() method preserved unchanged (backwards compatible).
  - New ask_vtu() method implements the full VTU exam answer flow:

    Question
      ↓
    QuestionAnalyzer   → subject / topic / type / marks / diagram_needed
      ↓
    AnswerPlanner      → marks-aware structure instructions
      ↓
    Retriever          → secure text retrieval (unchanged)
      ↓
    DiagramRetriever   → secure diagram retrieval (same access rules)
      ↓
    Generator          → VTU exam-oriented answer generation
      ↓
    Structured Response (answer + keywords + sources + diagrams)
"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Optional
from uuid import UUID

from app.ai.generator import Generator
from app.ai.retriever import Retriever

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


class RAGPipeline:
    """
    Complete RAG pipeline.

    Flow (original ask()):
        Question
            ↓
        Retrieve Context
            ↓
        Generate Answer
            ↓
        Return Response

    Flow (new ask_vtu()):
        Question
            ↓
        QuestionAnalyzer + AnswerPlanner
            ↓
        Secure Text Retrieval (existing Retriever)
            ↓
        Secure Diagram Retrieval (new DiagramRetriever)
            ↓
        VTU Generator
            ↓
        Structured Response
    """

    def __init__(
        self,
        retriever: Retriever | None = None,
        generator: Generator | None = None,
    ) -> None:

        self.retriever = retriever or Retriever()
        self.generator = generator or Generator()

    # ------------------------------------------------------------------
    # Original ask() — UNCHANGED (backwards compatible)
    # ------------------------------------------------------------------

    def ask(
        self,
        question: str,
        top_k: int = 5,
        document_id: UUID | str | None = None,
        user_id: UUID | str | None = None,
        db: "Session | None" = None,
        allowed_document_ids: list[UUID | str] | None = None,
    ) -> dict:
        """
        Ask a question using RAG.

        Returns:
            {
                "answer": "...",
                "sources": [...]
            }
        """

        retrieved_chunks = self.retriever.retrieve(
            query=question,
            top_k=top_k,
            document_id=document_id,
            user_id=user_id,
            db=db,
            allowed_document_ids=allowed_document_ids,
        )

        if not retrieved_chunks:
            return {
                "answer": "I couldn't find the answer in the uploaded study material.",
                "sources": [],
                "document_id": document_id,
            }

        context = "\n\n".join(
            chunk["content"]
            for chunk in retrieved_chunks
        )

        if not context.strip():
            return {
                "answer": "I couldn't find the answer in the uploaded study material.",
                "sources": [],
                "document_id": document_id,
            }

        answer = self.generator.generate(
            question=question,
            context=context,
        )

        sources = []
        for chunk in retrieved_chunks:
            meta = dict(chunk.get("metadata", {}))
            if "score" in chunk:
                meta["score"] = chunk["score"]
            sources.append(meta)

        return {
            "answer": answer,
            "sources": sources,
            "document_id": document_id,
        }

    # ------------------------------------------------------------------
    # New ask_vtu() — Phase 14 VTU exam answer flow
    # ------------------------------------------------------------------

    def ask_vtu(
        self,
        question: str,
        marks: Optional[int] = None,
        top_k: int = 6,
        document_id: UUID | str | None = None,
        user_id: UUID | str | None = None,
        db: "Session | None" = None,
        allowed_document_ids: list[UUID | str] | None = None,
    ) -> dict:
        """
        Ask a VTU exam question with full Phase 14 pipeline.

        Args:
            question: Student's exam question.
            marks: Explicit marks (5/6/7/8/10), or None to auto-estimate.
            top_k: Number of text chunks to retrieve.
            document_id: Optional specific document filter.
            user_id: Authenticated user ID.
            db: Database session (required for diagram retrieval).
            allowed_document_ids: Pre-computed accessible document IDs.

        Returns:
            {
                "answer": str,
                "marks": int,
                "subject": str,
                "module": str | None,
                "topic": str,
                "question_type": str,
                "important_keywords": list[str],
                "sources": list[dict],
                "diagrams": list[dict],
                "document_id": UUID | None,
            }
        """
        from app.ai.question_analyzer import analyze_question, SUPPORTED_MARKS
        from app.ai.answer_planner import plan_answer
        from app.ai.diagram_retriever import DiagramRetriever

        logger.info(
            "RAGPipeline.ask_vtu: Question received: '%s...' (marks=%s, doc_id=%s, user_id=%s)",
            question[:60],
            marks,
            document_id,
            user_id,
        )

        # ------------------------------------------------------------------
        # Step 1: Analyze the question
        # ------------------------------------------------------------------
        analysis = analyze_question(question=question, marks=marks)
        resolved_marks = analysis.marks

        # ------------------------------------------------------------------
        # Step 2: Create answer plan
        # ------------------------------------------------------------------
        plan = plan_answer(
            marks=resolved_marks,
            question_type=analysis.question_type,
            topic=analysis.topic,
            diagram_likely=analysis.diagram_likely,
        )

        plan_instructions = plan.to_prompt_instructions()

        # ------------------------------------------------------------------
        # Step 3: Retrieve relevant text chunks (existing Retriever)
        # ------------------------------------------------------------------
        try:
            retrieved_chunks = self.retriever.retrieve(
                query=question,
                top_k=top_k,
                document_id=document_id,
                user_id=user_id,
                db=db,
                allowed_document_ids=allowed_document_ids,
            )
            logger.info("RAGPipeline: Text retrieval returned %d chunk(s).", len(retrieved_chunks))
        except (PermissionError, ValueError):
            logger.warning("RAGPipeline: Document access check denied or document not found.")
            raise
        except Exception as exc:
            logger.error("RAGPipeline: Text retrieval error: %s. Using graceful fallback.", exc)
            retrieved_chunks = []

        if not retrieved_chunks:
            logger.info("RAGPipeline: Empty retrieval result. Returning fallback answer.")
            return {
                "answer": (
                    "This topic could not be found in the retrieved study material.\n"
                    "Please ensure the relevant textbook or notes have been uploaded."
                ),
                "marks": resolved_marks,
                "subject": analysis.subject,
                "module": analysis.module,
                "topic": analysis.topic,
                "question_type": analysis.question_type,
                "important_keywords": analysis.important_concepts,
                "sources": [],
                "diagrams": [],
                "document_id": document_id,
            }

        context = "\n\n".join(
            chunk["content"]
            for chunk in retrieved_chunks
        )

        # ------------------------------------------------------------------
        # Step 4: Retrieve relevant textbook diagrams
        # ------------------------------------------------------------------
        diagrams: list[dict] = []
        if analysis.diagram_likely and db is not None:
            try:
                diagram_retriever = DiagramRetriever()
                diagrams = diagram_retriever.retrieve(
                    question=question,
                    topic=analysis.topic,
                    important_keywords=analysis.important_concepts,
                    document_id=document_id,
                    user_id=user_id,
                    db=db,
                    allowed_document_ids=allowed_document_ids,
                    top_k=3,
                )
                logger.info("RAGPipeline: Diagram retrieval returned %d diagram(s).", len(diagrams))
            except (PermissionError, ValueError):
                raise
            except Exception as exc:
                logger.error("RAGPipeline: Diagram retrieval error: %s", exc)
                diagrams = []

        # ------------------------------------------------------------------
        # Step 5: Build diagram info string for the prompt
        # ------------------------------------------------------------------
        diagram_info = self._format_diagram_info(diagrams)

        # ------------------------------------------------------------------
        # Step 6: Extract requirements & Generate initial VTU answer (Phase 17)
        # ------------------------------------------------------------------
        from app.ai.question_requirements import extract_requirements
        from app.ai.answer_validator import AnswerValidator

        reqs = extract_requirements(
            question=question,
            marks=resolved_marks,
            question_type=analysis.question_type,
        )

        answer = self.generator.generate_vtu_answer(
            question=question,
            context=context,
            answer_plan_instructions=plan_instructions,
            diagram_info=diagram_info,
            diagrams=diagrams,
        )

        # ------------------------------------------------------------------
        # Step 6b: Answer Completeness Validation & Targeted Repair (Phase 17)
        # ------------------------------------------------------------------
        validator = AnswerValidator()
        validation = validator.validate(
            requirements=reqs,
            retrieved_context=context,
            generated_answer=answer,
            retrieved_diagrams=diagrams,
        )

        if not validation.complete and getattr(validation, "repairable_missing_requirements", []):
            logger.info("RAGPipeline: Incomplete answer detected. Repairable missing: %s", validation.repairable_missing_requirements)
            repair_snippets = []
            for missing_req in validation.repairable_missing_requirements:
                repair_text = self.generator.repair_answer(
                    question=question,
                    current_answer=answer,
                    missing_requirement=missing_req,
                    context=context,
                )
                if isinstance(repair_text, str) and repair_text.strip() and repair_text.strip().upper() != "SKIP":
                    repair_snippets.append(repair_text.strip())

            if repair_snippets:
                logger.info("RAGPipeline: Applied %d targeted answer repairs.", len(repair_snippets))
                # Insert repairs before Conclusion or append at end
                if "**Conclusion**" in answer or "## Conclusion" in answer:
                    parts = re.split(r"(\*\*Conclusion\*\*|## Conclusion)", answer, maxsplit=1)
                    answer = parts[0] + "\n\n" + "\n\n".join(repair_snippets) + "\n\n" + "".join(parts[1:])
                else:
                    answer = answer + "\n\n" + "\n\n".join(repair_snippets)

        # ------------------------------------------------------------------
        # Step 7: Resolve subject, module & extract/ground important keywords
        # ------------------------------------------------------------------
        resolved_subject = self._resolve_subject(
            question=question,
            analysis_subject=analysis.subject,
            retrieved_chunks=retrieved_chunks,
        )

        resolved_module = self._resolve_module(
            question=question,
            analysis_module=analysis.module,
            retrieved_chunks=retrieved_chunks,
        )

        keywords = self.generator.extract_keywords(
            answer=answer,
            context=context,
        )

        # Merge with concepts from QuestionAnalyzer (deduplicated)
        raw_merged_keywords = list(
            dict.fromkeys(
                analysis.important_concepts + keywords
            )
        )

        # Ground keywords: every keyword MUST be present in answer or context
        search_target = (answer + "\n" + context).lower()
        generic_words = {
            "image", "processing", "system", "method", "operation",
            "element", "binary", "data", "result", "value", "type",
            "function", "process", "concept", "topic", "using", "used",
            "role", "detail", "suitable", "step", "steps"
        }

        grounded_keywords: list[str] = []
        seen_lower: set[str] = set()

        # First pass: multi-word technical phrases and specific technical words
        for kw in raw_merged_keywords:
            if not kw or len(kw.strip()) < 2:
                continue
            kw_clean = kw.strip()
            kw_lower = kw_clean.lower()
            if kw_lower in seen_lower:
                continue
            # Filter generic single words
            if kw_lower in generic_words:
                continue

            if kw_lower in search_target:
                seen_lower.add(kw_lower)
                grounded_keywords.append(kw_clean)

        # Sort so multi-word technical terms come first
        grounded_keywords.sort(key=lambda k: (0 if " " in k else 1, k))
        merged_keywords = grounded_keywords[:10]

        # ------------------------------------------------------------------
        # Step 8: Build source references
        # ------------------------------------------------------------------
        sources = []
        for chunk in retrieved_chunks:
            meta = dict(chunk.get("metadata", {}))
            if "score" in chunk:
                meta["score"] = chunk["score"]
            sources.append(meta)

        # ------------------------------------------------------------------
        # Step 9: Build study intelligence metadata (Phase 18)
        # ------------------------------------------------------------------
        study_intel = {
            "requirement_coverage": validation.completeness_score,
            "missing_requirements": validation.missing_requirements,
            "quality_score": validation.overall_score,
            "covered_topics": reqs.requirements,
            "recommended_revision_topics": validation.missing_requirements,
        }

        return {
            "answer": answer,
            "marks": resolved_marks,
            "subject": resolved_subject,
            "module": resolved_module,
            "topic": analysis.topic,
            "question_type": analysis.question_type,
            "important_keywords": merged_keywords,
            "sources": sources,
            "diagrams": diagrams,
            "document_id": document_id,
            "study_intelligence": study_intel,
        }

    def _resolve_module(
        self,
        question: str,
        analysis_module: Optional[str],
        retrieved_chunks: list[dict],
    ) -> Optional[str]:
        """
        Resolve the module identifier (e.g. 'Module 5') from question analysis,
        retrieved chunk metadata, source filenames, or content.
        """
        if analysis_module:
            return analysis_module

        from app.ai.question_analyzer import extract_module_from_text

        # Check question first
        mod = extract_module_from_text(question)
        if mod:
            return mod

        # Check retrieved chunks metadata and source filenames
        for chunk in retrieved_chunks:
            meta = chunk.get("metadata", {})
            for key in ("source_filename", "filename", "source", "title", "original_name"):
                val = meta.get(key)
                if val:
                    mod = extract_module_from_text(str(val))
                    if mod:
                        return mod

            content = chunk.get("content", "")
            if content:
                mod = extract_module_from_text(content[:300])
                if mod:
                    return mod

        return None

    def _resolve_subject(
        self,
        question: str,
        analysis_subject: str,
        retrieved_chunks: list[dict],
    ) -> str:
        """
        Resolve the subject area by combining question analysis, retrieved chunk metadata,
        source filenames, and retrieved context.
        """
        if analysis_subject and analysis_subject != "Unknown":
            return analysis_subject

        from app.ai.question_analyzer import _SUBJECT_INDICATORS
        import re

        candidate_texts = [question.lower()]
        for chunk in retrieved_chunks:
            meta = chunk.get("metadata", {})
            for key in ("subject", "title", "source", "filename", "source_filename", "original_name"):
                val = meta.get(key)
                if val:
                    candidate_texts.append(str(val).lower())
            content = chunk.get("content", "")
            if content:
                candidate_texts.append(content[:500].lower())

        combined_meta = " ".join(candidate_texts)

        best_subject = "Unknown"
        best_count = 0

        for subject, keywords in _SUBJECT_INDICATORS.items():
            count = 0
            for kw in keywords:
                pattern = r"\b" + re.escape(kw.strip()) + r"\b"
                if re.search(pattern, combined_meta):
                    count += 3 if kw.lower() == subject.lower() else 1
            if count > best_count:
                best_count = count
                best_subject = subject

        # Fallback heuristic for known textbook codes/names (e.g. BAI151A -> Computer Vision)
        if best_subject == "Unknown":
            if any(term in combined_meta for term in ("bai151a", "computer vision", "szeliski", "gonzalez")):
                return "Computer Vision"

        return best_subject

    def _format_diagram_info(self, diagrams: list[dict]) -> str:
        """
        Format retrieved diagram metadata into a comprehensive string
        for inclusion in the LLM prompt. Includes caption, topic, and context_text.
        """
        if not diagrams:
            return ""

        lines = ["Retrieved textbook figures:"]
        for i, d in enumerate(diagrams, 1):
            caption = d.get("caption") or "(no caption)"
            page = d.get("page", "?")
            src = d.get("source_filename", "textbook")
            topic = d.get("topic") or ""
            context = d.get("context_text") or ""
            is_full = d.get("is_full_page", False)
            kind = "full-page render" if is_full else "extracted figure"

            combined_str = f"{caption} {topic} {context}"
            fig_match = re.search(r"\b(?:Figure|Fig\.?)\s*(\d+(?:\.\d+)?)\b", combined_str, re.IGNORECASE)
            if not fig_match:
                # Check for chapter 9 figure or leading number in topic
                num_match = re.search(r"^\s*(\d+)\b", caption) or re.search(r"^\s*(\d+)\b", topic)
                if num_match:
                    fig_label = f"Figure 9.{num_match.group(1)}"
                else:
                    fig_label = f"Figure {i}"
            else:
                fig_label = f"Figure {fig_match.group(1)}"

            info = f"  [{fig_label}] (Page {page} of '{src}', {kind}):\n" \
                   f"    Caption: {caption}"
            if topic:
                info += f"\n    Topic/Metadata: {topic}"
            if context:
                info += f"\n    Surrounding Context: {context[:300]}"
            lines.append(info)

        return "\n\n".join(lines)