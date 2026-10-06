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
    PreviousQuestionRetriever → secure previous question paper retrieval (Phase 20)
      ↓
    DiagramRetriever   → secure diagram retrieval (same access rules)
      ↓
    Generator          → VTU exam-oriented answer generation
      ↓
    Structured Response (answer + keywords + sources + diagrams + study intelligence)
"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Optional, Any, Dict, List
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
        from app.ai.scheme_retriever import SchemeRetriever
        self.scheme_retriever = SchemeRetriever(retriever=self.retriever)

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
    # chat() — Phase 53 Super-Intelligence Conversational Assistant
    # ------------------------------------------------------------------

    def chat(
        self,
        question: str,
        top_k: int = 4,
        document_id: UUID | str | None = None,
        user_id: UUID | str | None = None,
        user_context: dict | None = None,
        history: list[dict] | None = None,
        performance_data: dict | None = None,
        db: "Session | None" = None,
        allowed_document_ids: list[UUID | str] | None = None,
    ) -> dict:
        """
        Universal Super-Intelligence chat for students, teachers, and administrators.

        - Instant, natural conversational responses for greetings ("hello", "good morning").
        - Comprehensive analytical reports when requested (student performance, cohort analytics).
        - Document-grounded answers with citations when study materials are uploaded.
        - Deep academic, technical, mathematical, coding, and administrative answers for any query.
        """
        q_clean = question.strip().lower()
        greetings = {
            "hello", "hi", "hey", "good morning", "good afternoon", "good evening",
            "howdy", "greetings", "how are you", "who are you", "what can you do", "help"
        }
        is_greeting = q_clean in greetings or any(
            q_clean.startswith(g + " ") or q_clean.startswith(g + "!") or q_clean.startswith(g + ",")
            for g in greetings
        )

        # 1. Greetings / casual conversation: Answer directly with role-tailored warmth
        if is_greeting:
            if hasattr(self.generator, "generate_super_intelligence"):
                answer = self.generator.generate_super_intelligence(
                    question=question,
                    user_context=user_context,
                    chat_history=history,
                    performance_metrics=None,
                    curriculum_context="",
                )
            elif hasattr(self.generator, "generate_conversational"):
                answer = self.generator.generate_conversational(question=question)
            else:
                answer = "Hello! I am your EDU VISION AI Academic Assistant. How can I help you today?"

            return {
                "answer": answer,
                "sources": [],
                "document_id": document_id,
                "intent": "greeting",
            }

        # 2. Performance / Analytics report intent
        report_keywords = [
            "report", "performance", "analytics", "cohort", "at-risk",
            "overall score", "summary of student", "marks distribution"
        ]
        is_report_request = bool(performance_data) or any(kw in q_clean for kw in report_keywords)

        if is_report_request and hasattr(self.generator, "generate_super_intelligence"):
            answer = self.generator.generate_super_intelligence(
                question=question,
                user_context=user_context,
                chat_history=history,
                performance_metrics=performance_data,
                curriculum_context="",
            )
            return {
                "answer": answer,
                "sources": [],
                "document_id": document_id,
                "intent": "report",
            }

        # 3. Curriculum retrieval + Universal Intelligence
        retrieved_chunks = []
        try:
            retrieved_chunks = self.retriever.retrieve(
                query=question,
                top_k=top_k,
                document_id=document_id,
                user_id=user_id,
                db=db,
                allowed_document_ids=allowed_document_ids,
            )
        except Exception as exc:
            logger.warning("RAGPipeline.chat: Document retrieval failed (falling back to general intelligence): %s", exc)
            retrieved_chunks = []

        curriculum_context = ""
        sources = []
        if retrieved_chunks:
            context_chunks = [c["content"] for c in retrieved_chunks if c.get("content")]
            if context_chunks:
                curriculum_context = "\n\n".join(context_chunks)
                for chunk in retrieved_chunks:
                    meta = dict(chunk.get("metadata", {}))
                    if "score" in chunk:
                        meta["score"] = chunk["score"]
                    sources.append(meta)

        if hasattr(self.generator, "generate_super_intelligence"):
            answer = self.generator.generate_super_intelligence(
                question=question,
                user_context=user_context,
                chat_history=history,
                performance_metrics=performance_data,
                curriculum_context=curriculum_context,
            )
        elif hasattr(self.generator, "generate_conversational"):
            answer = self.generator.generate_conversational(question=question)
        else:
            answer = self.generator.generate(
                question=question,
                context=curriculum_context or "General Academic Knowledge Base",
            )

        return {
            "answer": answer,
            "sources": sources if curriculum_context else [],
            "document_id": document_id,
            "intent": "academic" if curriculum_context else "general",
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
            from app.ai.study_intelligence import generate_study_intelligence
            fallback_intel = generate_study_intelligence(
                question=question,
                question_type=analysis.question_type,
                marks=resolved_marks,
                module=analysis.module,
                topic=analysis.topic,
                retrieved_context="",
                important_keywords=analysis.important_concepts,
                requirement_coverage=0.0,
            )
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
                "study_intelligence": fallback_intel,
                "answer_quality": fallback_intel.get("answer_quality", {
                    "overall_score": 0.0,
                    "requirement_coverage": 0.0,
                    "scheme_coverage": 0.0,
                    "grounding_score": 0.0,
                    "structure_score": 0.0,
                    "diagram_score": 0.0,
                    "equation_score": 0.0,
                    "depth_score": 0.0,
                    "mark_coverage": {},
                }),
            }

        context = "\n\n".join(
            chunk["content"]
            for chunk in retrieved_chunks
        )

        # ------------------------------------------------------------------
        # Step 3b: Retrieve relevant previous question paper chunks (Phase 20)
        # ------------------------------------------------------------------
        previous_question_analysis = None
        prev_questions_info = ""
        try:
            from app.ai.previous_question_retriever import (
                PreviousQuestionRetriever,
                analyze_previous_questions,
            )
            pq_retriever = PreviousQuestionRetriever()
            pq_chunks = pq_retriever.retrieve(
                query=question,
                topic=analysis.topic,
                important_keywords=analysis.important_concepts,
                marks=resolved_marks,
                module=analysis.module,
                document_id=document_id,
                user_id=user_id,
                db=db,
                allowed_document_ids=allowed_document_ids,
                top_k=6,
            )
            if pq_chunks:
                previous_question_analysis = analyze_previous_questions(
                    chunks=pq_chunks,
                    query=question,
                    topic_keywords=analysis.important_concepts,
                )
                prev_questions_info = self._format_prev_questions_info(previous_question_analysis)
                logger.info(
                    "RAGPipeline: Previous question retrieval returned %d chunk(s), %d similar questions.",
                    previous_question_analysis.question_count,
                    len(previous_question_analysis.similar_questions),
                )
        except (PermissionError, ValueError):
            raise
        except Exception as exc:
            logger.warning("RAGPipeline: Previous question retrieval error (non-critical): %s", exc)
            previous_question_analysis = None
            prev_questions_info = ""

        # ------------------------------------------------------------------
        # Step 3c: Secure Scheme Retrieval (Phase 21)
        # ------------------------------------------------------------------
        scheme_analysis = None
        scheme_info = ""
        try:
            from app.ai.scheme_retriever import (
                SchemeRetriever,
                analyze_scheme_chunks,
            )
            scheme_retriever = SchemeRetriever()
            scheme_chunks = scheme_retriever.retrieve(
                query=question,
                topic=analysis.topic,
                important_keywords=analysis.important_concepts,
                marks=resolved_marks,
                module=analysis.module,
                document_id=document_id,
                user_id=user_id,
                db=db,
                allowed_document_ids=allowed_document_ids,
                top_k=5,
            )
            if scheme_chunks:
                scheme_analysis = analyze_scheme_chunks(
                    chunks=scheme_chunks,
                    query=question,
                )
                scheme_info = self._format_scheme_info(scheme_analysis)
                logger.info(
                    "RAGPipeline: Scheme retrieval returned %d chunk(s), %d expected points.",
                    scheme_analysis.retrieved_chunks_count,
                    len(scheme_analysis.expected_points),
                )
                # Re-plan answer structure with Scheme evaluation guidance
                plan = plan_answer(
                    marks=resolved_marks,
                    question_type=analysis.question_type,
                    topic=analysis.topic,
                    diagram_likely=analysis.diagram_likely,
                    scheme_analysis=scheme_analysis,
                )
                plan_instructions = plan.to_prompt_instructions()
        except (PermissionError, ValueError):
            raise
        except Exception as exc:
            logger.warning("RAGPipeline: Scheme retrieval error (non-critical): %s", exc)
            scheme_analysis = None
            scheme_info = ""

        # ------------------------------------------------------------------
        # Step 4: Retrieve relevant textbook diagrams
        # ------------------------------------------------------------------
        diagrams: list[dict] = []
        if analysis.diagram_likely:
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
        # Step 6: Extract requirements & Generate initial VTU answer (Phase 17 + 20 + 21)
        # ------------------------------------------------------------------
        from app.ai.question_requirements import extract_requirements
        from app.ai.answer_validator import AnswerValidator

        reqs = extract_requirements(
            question=question,
            marks=resolved_marks,
            question_type=analysis.question_type,
        )

        # Use Scheme-aware generation if Scheme data was found
        if scheme_info:
            answer = self.generator.generate_vtu_answer_with_scheme(
                question=question,
                context=context,
                answer_plan_instructions=plan_instructions,
                diagram_info=diagram_info,
                diagrams=diagrams,
                prev_questions_info=prev_questions_info,
                scheme_info=scheme_info,
            )
        # Use prev-question-aware generation if previous question data was found
        elif prev_questions_info:
            answer = self.generator.generate_vtu_answer_with_prev_questions(
                question=question,
                context=context,
                answer_plan_instructions=plan_instructions,
                diagram_info=diagram_info,
                diagrams=diagrams,
                prev_questions_info=prev_questions_info,
            )
        else:
            answer = self.generator.generate_vtu_answer(
                question=question,
                context=context,
                answer_plan_instructions=plan_instructions,
                diagram_info=diagram_info,
                diagrams=diagrams,
            )

        if not isinstance(answer, str):
            answer = str(answer)

        # ------------------------------------------------------------------
        # Step 6b: Answer Completeness Validation & Targeted Repair (Phase 17 + 21)
        # ------------------------------------------------------------------
        validator = AnswerValidator()
        validation = validator.validate(
            requirements=reqs,
            retrieved_context=context,
            generated_answer=answer,
            retrieved_diagrams=diagrams,
            scheme_analysis=scheme_analysis,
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
        # Step 9: Build study intelligence & personalized study plan metadata (Phase 19-23)
        # ------------------------------------------------------------------
        from app.ai.study_intelligence import generate_study_intelligence
        from app.ai.exam_predictor import ExamPredictionEngine
        from app.ai.study_planner import StudyPlanner

        predictor = ExamPredictionEngine()
        exam_pred = predictor.predict(
            question=question,
            topic=analysis.topic,
            module=resolved_module,
            marks=resolved_marks,
            question_type=analysis.question_type,
            previous_analysis=previous_question_analysis,
            scheme_analysis=scheme_analysis,
            retrieved_context=context,
        )

        planner = StudyPlanner()
        extracted_days = planner.parse_duration_from_text(question)

        study_intel = generate_study_intelligence(
            question=question,
            question_type=analysis.question_type,
            marks=resolved_marks,
            module=resolved_module,
            topic=analysis.topic,
            retrieved_context=context,
            important_keywords=merged_keywords,
            requirement_coverage=validation.completeness_score,
            requirements=reqs,
            validation=validation,
            generated_answer=answer,
            previous_question_analysis=previous_question_analysis,
            scheme_analysis=scheme_analysis,
            exam_prediction=exam_pred,
            duration_days=extracted_days or 5,
        )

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
            "exam_prediction": exam_pred.to_dict(),
            "study_plan": study_intel.get("study_plan"),
            "answer_quality": validation.to_quality_dict() if hasattr(validation, "to_quality_dict") else study_intel.get("answer_quality", {}),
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

    def _format_prev_questions_info(self, analysis: object) -> str:
        """
        Format PreviousQuestionAnalysis into a compact string for the LLM prompt.

        The output clearly labels all content as EXAM EVIDENCE ONLY.

        Args:
            analysis: PreviousQuestionAnalysis object from previous_question_retriever.

        Returns:
            Formatted string or empty string if no evidence available.
        """
        if analysis is None:
            return ""

        question_count = getattr(analysis, "question_count", 0)
        if question_count == 0:
            return ""

        lines = [f"[EXAM PATTERN EVIDENCE — {question_count} previous question paper chunk(s) retrieved]"]

        similar = getattr(analysis, "similar_questions", [])
        if similar:
            lines.append("\nSimilar questions found in previous papers (evidence only):")
            for i, sq in enumerate(similar[:3], 1):
                snippet = sq[:150].strip()
                if snippet:
                    lines.append(f"  {i}. {snippet}")

        freq_marks = getattr(analysis, "frequently_asked_marks", [])
        if freq_marks:
            lines.append(f"\nFrequently asked marks in retrieved papers: {freq_marks}")

        freq_topics = getattr(analysis, "frequently_asked_topics", [])
        if freq_topics:
            lines.append(f"Frequently referenced topics: {', '.join(freq_topics[:5])}")

        years = getattr(analysis, "exam_years", [])
        if years:
            lines.append(f"Exam years found in retrieved papers: {', '.join(years)}")

        lines.append("\n[END EXAM PATTERN EVIDENCE — use textbook context for factual content]")
        return "\n".join(lines)

    def _format_scheme_info(self, analysis: object) -> str:
        """
        Format SchemeAnalysis into a clean evaluation guidance string for the LLM prompt.

        Args:
            analysis: SchemeAnalysis object from scheme_retriever.

        Returns:
            Formatted string or empty string if no scheme criteria available.
        """
        if analysis is None or not getattr(analysis, "scheme_available", False):
            return ""

        exp_pts = getattr(analysis, "expected_points", [])
        if not exp_pts:
            return ""

        lines = [f"[VTU SCHEME OF EVALUATION GUIDANCE — {len(exp_pts)} expected evaluation point(s)]"]

        alloc = getattr(analysis, "mark_distribution", {})
        lines.append("Expected answer components & mark distribution:")
        for pt in exp_pts:
            m = alloc.get(pt)
            if m is not None:
                lines.append(f"  - {pt}: {m} marks")
            else:
                lines.append(f"  - {pt}")

        if getattr(analysis, "diagram_required", False):
            lines.append("Note: Scheme explicitly requires a diagram.")
        if getattr(analysis, "equation_required", False):
            lines.append("Note: Scheme explicitly requires mathematical equations.")

        lines.append("[END SCHEME GUIDANCE — state factual content using textbook context]")
        return "\n".join(lines)

    def generate_mock_exam(
        self,
        subject: Optional[str] = None,
        module: Optional[str] = None,
        total_marks: int = 50,
        num_questions: int = 5,
        marks_per_question: Optional[int] = None,
        difficulty: str = "medium",
        document_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        allowed_document_ids: Optional[list[UUID]] = None,
    ) -> dict[str, Any]:
        """
        Generate a VTU Mock Examination paper using evidence from authorized documents.
        """
        search_query = f"{subject or ''} {module or ''}".strip() or "Computer Vision"
        chunks = self.retriever.retrieve(
            query=search_query,
            document_id=document_id,
            user_id=user_id,
            allowed_document_ids=allowed_document_ids,
        )

        from app.ai.previous_question_retriever import PreviousQuestionRetriever
        pq_retriever = PreviousQuestionRetriever(retriever=self.retriever)
        prev_analysis = None
        try:
            prev_analysis = pq_retriever.retrieve(
                query=search_query,
                document_id=document_id,
                user_id=user_id,
                allowed_document_ids=allowed_document_ids,
            )
        except Exception as e:
            logger.info("RAGPipeline.generate_mock_exam: Previous question retrieval skipped: %s", e)

        from app.ai.scheme_retriever import SchemeRetriever
        scheme_retriever = SchemeRetriever(retriever=self.retriever)
        scheme_analysis = None
        try:
            scheme_analysis = scheme_retriever.retrieve(
                query=search_query,
                document_id=document_id,
                user_id=user_id,
                allowed_document_ids=allowed_document_ids,
            )
        except Exception as e:
            logger.info("RAGPipeline.generate_mock_exam: Scheme retrieval skipped: %s", e)

        from app.ai.mock_exam_generator import MockExamGenerator
        generator = MockExamGenerator()
        return generator.generate_mock_paper(
            subject=subject,
            module=module,
            total_marks=total_marks,
            num_questions=num_questions,
            marks_per_question=marks_per_question,
            difficulty=difficulty,
            retrieved_chunks=chunks,
            previous_question_analysis=prev_analysis,
            scheme_analysis=scheme_analysis,
        )

    def evaluate_mock_answer(
        self,
        question: str,
        maximum_marks: int,
        student_answer: str,
        document_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        allowed_document_ids: Optional[list[UUID]] = None,
    ) -> dict[str, Any]:
        """
        Evaluate a student submitted answer against retrieved textbook ground truth & scheme allocation.
        """
        chunks = self.retriever.retrieve(
            query=question,
            document_id=document_id,
            user_id=user_id,
            allowed_document_ids=allowed_document_ids,
        )
        context = "\n\n".join([c.get("page_content", "") for c in chunks if c.get("page_content")])

        from app.ai.scheme_retriever import SchemeRetriever
        scheme_retriever = SchemeRetriever(retriever=self.retriever)
        scheme_analysis = None
        try:
            scheme_analysis = scheme_retriever.retrieve(
                query=question,
                document_id=document_id,
                user_id=user_id,
                allowed_document_ids=allowed_document_ids,
            )
        except Exception as e:
            logger.info("RAGPipeline.evaluate_mock_answer: Scheme retrieval skipped: %s", e)

        from app.ai.diagram_retriever import DiagramRetriever
        diagrams = []
        try:
            dr = DiagramRetriever()
            diagrams = dr.retrieve(
                question=question,
                user_id=user_id,
                allowed_document_ids=allowed_document_ids,
            )
        except Exception as e:
            logger.info("RAGPipeline.evaluate_mock_answer: Diagram retrieval skipped: %s", e)

        from app.ai.question_requirements import extract_requirements
        reqs = extract_requirements(question=question, marks=maximum_marks)

        from app.ai.mock_answer_evaluator import MockAnswerEvaluator
        evaluator = MockAnswerEvaluator()
        return evaluator.evaluate_student_answer(
            question=question,
            maximum_marks=maximum_marks,
            student_answer=student_answer,
            retrieved_context=context,
            scheme_analysis=scheme_analysis,
            retrieved_diagrams=diagrams,
            requirements=reqs,
        )

    def track_student_performance(
        self,
        evaluations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Compute performance metrics, topic mastery levels, and trends from student evaluation history.
        """
        from app.ai.performance_tracker import StudentPerformanceTracker
        tracker = StudentPerformanceTracker()
        return tracker.track_performance(evaluations=evaluations)

    def get_adaptive_recommendations(
        self,
        evaluations: List[Dict[str, Any]],
        subject: Optional[str] = None,
        module: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate personalized adaptive recommendations from student evaluation history.
        """
        summary = self.track_student_performance(evaluations=evaluations)
        from app.ai.adaptive_learning import AdaptiveLearningEngine
        engine = AdaptiveLearningEngine()
        return engine.generate_recommendations(
            performance_summary=summary,
            subject=subject,
            module=module,
        )

    def generate_adaptive_mock_exam(
        self,
        evaluations: List[Dict[str, Any]],
        subject: Optional[str] = None,
        module: Optional[str] = None,
        total_marks: int = 50,
        num_questions: int = 5,
        document_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        allowed_document_ids: Optional[list[UUID]] = None,
    ) -> Dict[str, Any]:
        """
        Generate an adaptive VTU Mock Exam tailored to student strengths and weaknesses.
        """
        summary = self.track_student_performance(evaluations=evaluations)
        from app.ai.adaptive_learning import AdaptiveLearningEngine
        engine = AdaptiveLearningEngine()
        params = engine.build_adaptive_mock_exam_params(
            performance_summary=summary,
            subject=subject,
            module=module,
            total_marks=total_marks,
            num_questions=num_questions,
        )
        return self.generate_mock_exam(
            subject=params.get("subject"),
            module=params.get("module"),
            total_marks=params.get("total_marks", 50),
            num_questions=params.get("num_questions", 5),
            marks_per_question=params.get("marks_per_question"),
            difficulty=params.get("difficulty", "medium"),
            document_id=document_id,
            user_id=user_id,
            allowed_document_ids=allowed_document_ids,
        )

    def generate_adaptive_study_plan(
        self,
        evaluations: List[Dict[str, Any]],
        question: str,
        duration_days: Optional[int] = 5,
        document_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        allowed_document_ids: Optional[list[UUID]] = None,
    ) -> Dict[str, Any]:
        """
        Generate a personalized study roadmap targeting identified weak topics.
        """
        summary = self.track_student_performance(evaluations=evaluations)
        from app.ai.adaptive_learning import AdaptiveLearningEngine
        engine = AdaptiveLearningEngine()
        params = engine.build_adaptive_study_plan_params(
            performance_summary=summary,
            question=question,
            duration_days=duration_days,
        )

        # Retrieve textbook chunks & evidence for study plan
        search_query = question or "Computer Vision Module 5"
        chunks = self.retriever.retrieve(
            query=search_query,
            document_id=document_id,
            user_id=user_id,
            allowed_document_ids=allowed_document_ids,
        )
        context = "\n\n".join([c.get("page_content", "") for c in chunks if c.get("page_content")])

        from app.ai.study_planner import StudyPlanner
        planner = StudyPlanner()
        return planner.generate_study_plan(
            question=params["question"],
            duration_days=params["duration_days"],
            weak_topics=params.get("weak_topics"),
            priority_topics=params.get("priority_topics"),
            target_marks=params.get("target_marks"),
            retrieved_context=context,
        )

    def generate_full_mock_exam(
        self,
        subject: Optional[str] = "Computer Vision",
        modules: Optional[List[str]] = None,
        total_marks: int = 100,
        num_questions: Optional[int] = 10,
        difficulty: Optional[str] = "medium",
        document_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        allowed_document_ids: Optional[list[UUID]] = None,
    ) -> Dict[str, Any]:
        """
        Generate a comprehensive multi-module VTU mock exam paper (50 or 100 marks).
        """
        mod_list = modules or ["Module 1", "Module 2", "Module 3", "Module 4", "Module 5"]
        primary_module = mod_list[0] if mod_list else "Module 5"

        # Delegate to MockExamGenerator
        return self.generate_mock_exam(
            subject=subject or "Computer Vision",
            module=primary_module,
            total_marks=total_marks,
            num_questions=num_questions or (10 if total_marks >= 100 else 5),
            difficulty=difficulty or "medium",
            document_id=document_id,
            user_id=user_id,
            allowed_document_ids=allowed_document_ids,
        )

    def evaluate_full_mock_exam(
        self,
        exam_paper: Dict[str, Any],
        student_answers: List[Dict[str, Any]],
        document_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        allowed_document_ids: Optional[list[UUID]] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate an entire submitted mock examination paper with module-wise and question-wise scores.
        """
        from app.ai.mock_answer_evaluator import MockAnswerEvaluator
        evaluator = MockAnswerEvaluator()

        # Retrieve relevant contexts for each question in the paper
        contexts: Dict[int, str] = {}
        schemes: Dict[int, Any] = {}
        diagrams_map: Dict[int, List[Dict[str, Any]]] = {}

        from app.ai.scheme_retriever import SchemeRetriever
        from app.ai.diagram_retriever import DiagramRetriever
        scheme_retriever = SchemeRetriever(retriever=self.retriever)
        dr = DiagramRetriever()

        for q in exam_paper.get("questions", []):
            q_num = int(q.get("question_number", 1))
            q_text = q.get("question", "")
            try:
                chunks = self.retriever.retrieve(
                    query=q_text,
                    document_id=document_id,
                    user_id=user_id,
                    allowed_document_ids=allowed_document_ids,
                )
                contexts[q_num] = "\n\n".join([c.get("page_content", "") for c in chunks if c.get("page_content")])
            except Exception as e:
                logger.info("RAGPipeline.evaluate_full_mock_exam: context retrieval error: %s", e)
                contexts[q_num] = ""

            try:
                schemes[q_num] = scheme_retriever.retrieve(
                    query=q_text,
                    document_id=document_id,
                    user_id=user_id,
                    allowed_document_ids=allowed_document_ids,
                )
            except Exception:
                schemes[q_num] = None

            try:
                diagrams_map[q_num] = dr.retrieve(
                    question=q_text,
                    user_id=user_id,
                    allowed_document_ids=allowed_document_ids,
                )
            except Exception:
                diagrams_map[q_num] = []

        return evaluator.evaluate_full_exam(
            exam_paper=exam_paper,
            student_answers=student_answers,
            retrieved_contexts=contexts,
            scheme_analyses=schemes,
            retrieved_diagrams=diagrams_map,
        )

    def calculate_exam_readiness(
        self,
        evaluations: Optional[List[Dict[str, Any]]] = None,
        performance_summary: Optional[Dict[str, Any]] = None,
        module_scores: Optional[Dict[str, Dict[str, Any]]] = None,
        document_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        allowed_document_ids: Optional[list[UUID]] = None,
    ) -> Dict[str, Any]:
        """
        Calculate holistic exam readiness metrics from student performance and retrieved document evidence.
        """
        from app.ai.previous_question_retriever import PreviousQuestionRetriever
        from app.ai.scheme_retriever import SchemeRetriever

        prev_analysis = None
        scheme_analysis = None
        exam_prediction = None

        try:
            pqr = PreviousQuestionRetriever(retriever=self.retriever)
            prev_analysis = pqr.retrieve(
                query="Computer Vision VTU Questions",
                document_id=document_id,
                user_id=user_id,
                allowed_document_ids=allowed_document_ids,
            )
        except Exception:
            pass

        try:
            sr = SchemeRetriever(retriever=self.retriever)
            scheme_analysis = sr.retrieve(
                query="Computer Vision VTU Scheme of Evaluation",
                document_id=document_id,
                user_id=user_id,
                allowed_document_ids=allowed_document_ids,
            )
        except Exception:
            pass

        try:
            from app.ai.exam_predictor import ExamPredictionEngine
            ep = ExamPredictionEngine()
            exam_prediction = ep.predict_priorities(
                subject="Computer Vision",
                previous_question_analysis=prev_analysis,
                scheme_analysis=scheme_analysis,
            )
        except Exception:
            pass

        from app.ai.exam_readiness import ExamReadinessEngine
        engine = ExamReadinessEngine()
        return engine.calculate_readiness(
            performance_summary=performance_summary,
            evaluations=evaluations,
            previous_analysis=prev_analysis.to_dict() if prev_analysis and hasattr(prev_analysis, "to_dict") else prev_analysis,
            scheme_analysis=scheme_analysis.to_dict() if scheme_analysis and hasattr(scheme_analysis, "to_dict") else scheme_analysis,
            exam_prediction=exam_prediction.to_dict() if exam_prediction and hasattr(exam_prediction, "to_dict") else exam_prediction,
            module_scores=module_scores,
        )

    def generate_final_revision_plan(
        self,
        evaluations: Optional[List[Dict[str, Any]]] = None,
        document_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        allowed_document_ids: Optional[list[UUID]] = None,
    ) -> Dict[str, Any]:
        """
        Generate an evidence-based final revision plan targeting readiness gaps and weak topics.
        """
        readiness = self.calculate_exam_readiness(
            evaluations=evaluations,
            document_id=document_id,
            user_id=user_id,
            allowed_document_ids=allowed_document_ids,
        )
        final_days = readiness.get("recommended_final_revision_days", 3)
        must_revise = readiness.get("must_revise", [])

        # Generate a personalized study plan for final days
        return self.generate_adaptive_study_plan(
            evaluations=evaluations or [],
            question="Final VTU Exam Revision",
            duration_days=final_days,
            document_id=document_id,
            user_id=user_id,
            allowed_document_ids=allowed_document_ids,
        )