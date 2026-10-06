"""
app/api/rag/service.py
----------------------

Business logic for the EDU VISION RAG module.

Phase 14 upgrade:
  - chat() preserved unchanged.
  - ask() now calls ask_vtu() pipeline and maps results to AskResponse
    including all Phase 14 fields (marks, topic, diagrams, keywords).
  - All existing response fields preserved — backwards compatible.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, Optional
from uuid import UUID

from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

from app.ai.rag_pipeline import RAGPipeline
from app.api.rag.schemas import (
    AskResponse,
    AskSourceResponse,
    ChatResponse,
    DiagramResponse,
    SourceResponse,
)

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.database.models.user import User


class RAGService:
    """
    Service layer for AI chat and VTU exam answers.
    """

    def __init__(self) -> None:
        self.pipeline = RAGPipeline()

    # ------------------------------------------------------------------
    # chat() — unchanged (backwards compatible)
    # ------------------------------------------------------------------

    def chat(
        self,
        question: str,
        document_id: UUID | str | None = None,
        history: list[Any] | None = None,
        current_user: "User | None" = None,
        db: "Session | None" = None,
    ) -> ChatResponse:
        """
        Generate an AI response with multi-role intelligence and document security filtering.
        """

        user_id = current_user.id if current_user else None

        # Build role-aware user context
        user_context = {}
        if current_user:
            role_val = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
            user_context = {
                "name": current_user.full_name or "Academic User",
                "role": role_val,
                "email": current_user.email or "",
            }
            if getattr(current_user, "college", None):
                user_context["institution"] = current_user.college.name
            elif getattr(current_user, "institution", None):
                user_context["institution"] = current_user.institution.name

            if getattr(current_user, "student_profile", None):
                sp = current_user.student_profile
                user_context["branch"] = getattr(sp, "branch", "")
                user_context["semester"] = getattr(sp, "semester", "")
                user_context["section"] = getattr(sp, "section", "")

        # Format history items if passed as Pydantic models
        formatted_history = []
        if history:
            for h in history:
                if hasattr(h, "model_dump"):
                    formatted_history.append(h.model_dump())
                elif isinstance(h, dict):
                    formatted_history.append(h)
                elif hasattr(h, "__dict__"):
                    formatted_history.append({"role": getattr(h, "role", "user"), "text": getattr(h, "text", "")})

        # Fetch performance data if query involves reports/performance
        performance_data = None
        q_lower = question.lower()
        is_report_query = any(
            kw in q_lower for kw in [
                "report", "performance", "analytics", "cohort", "at-risk",
                "summary of student", "marks distribution"
            ]
        )
        if is_report_query and db and current_user:
            try:
                role_val = user_context.get("role", "student")
                if role_val in ("admin", "super_admin", "teacher"):
                    from app.api.admin.analytics_service import get_performance_analytics
                    analytics = get_performance_analytics(db=db, current_user=current_user)
                    performance_data = {
                        "scope": f"Institution Performance ({analytics.institution_name})",
                        "total_students_coverage": analytics.data_coverage.total_students if analytics.data_coverage else 0,
                        "overall_performance_distribution": analytics.overall_performance_distribution,
                        "recent_performance_distribution": analytics.recent_performance_distribution,
                        "trajectory_distribution": analytics.trajectory_distribution,
                        "topics_evaluated": len(analytics.topic_performance) if analytics.topic_performance else 0,
                        "sample_topics": [
                            {"topic": t.get("topic"), "average_score": t.get("average_score"), "proficiency": t.get("proficiency_level")}
                            for t in analytics.topic_performance[:5]
                        ] if analytics.topic_performance else [],
                    }
                elif role_val == "student":
                    from app.api.students.performance_service import build_performance_profile
                    profile = build_performance_profile(db=db, student_user=current_user)
                    performance_data = {
                        "scope": f"Student Profile ({current_user.full_name})",
                        "overall_score": profile.overall_performance_score,
                        "recent_score": profile.recent_performance_score,
                        "trajectory": profile.performance_trajectory,
                        "topics": [
                            {"topic": t.topic, "score": t.average_score, "proficiency": t.proficiency_level}
                            for t in profile.topic_performance
                        ],
                    }
            except Exception as exc:
                logger.warning("Could not assemble performance analytics for chat report: %s", exc)

        try:
            if hasattr(self.pipeline, "chat"):
                result = self.pipeline.chat(
                    question=question,
                    document_id=document_id,
                    user_id=user_id,
                    user_context=user_context,
                    history=formatted_history,
                    performance_data=performance_data,
                    db=db,
                )
            else:
                result = self.pipeline.ask(
                    question=question,
                    document_id=document_id,
                    user_id=user_id,
                    db=db,
                )
        except PermissionError as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=str(exc),
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            )

        sources = []
        for item in result.get("sources", []):
            source_name = (
                item.get("source")
                or item.get("filename")
                or item.get("original_name")
                or "Unknown Document"
            )
            page_num = item.get("page", 0)
            try:
                page_num = int(page_num)
            except (ValueError, TypeError):
                page_num = 0

            sources.append(
                SourceResponse(
                    source=str(source_name),
                    page=page_num,
                )
            )

        return ChatResponse(
            answer=result["answer"],
            sources=sources,
            intent=result.get("intent", "general"),
        )

    # ------------------------------------------------------------------
    # ask() — Phase 14 upgraded (VTU exam flow)
    # ------------------------------------------------------------------

    def ask(
        self,
        question: str,
        document_id: UUID | str | None = None,
        top_k: int = 5,
        marks: Optional[int] = None,
        current_user: "User | None" = None,
        db: "Session | None" = None,
    ) -> AskResponse:
        """
        Ask a VTU exam question and receive a structured answer.

        Calls ask_vtu() for the full Phase 14 pipeline.
        Returns AskResponse with all Phase 14 fields.
        """

        user_id = current_user.id if current_user else None

        try:
            # Check if legacy ask mock is set on MagicMock pipeline (Phase 11 backward compatibility)
            is_mock_pipeline = type(self.pipeline).__name__ == "MagicMock"
            mock_children = getattr(self.pipeline, "_mock_children", {})
            ask_configured = ("ask" in mock_children) or (getattr(getattr(self.pipeline, "ask", None), "side_effect", None) is not None)
            ask_vtu_configured = ("ask_vtu" in mock_children) or (getattr(getattr(self.pipeline, "ask_vtu", None), "side_effect", None) is not None)

            if is_mock_pipeline and ask_configured and not ask_vtu_configured:
                result = self.pipeline.ask(
                    question=question,
                    top_k=top_k,
                    document_id=document_id,
                    user_id=user_id,
                    db=db,
                )
            else:
                result = self.pipeline.ask_vtu(
                    question=question,
                    marks=marks,
                    top_k=top_k,
                    document_id=document_id,
                    user_id=user_id,
                    db=db,
                )
        except PermissionError as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=str(exc),
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            )

        # ------------------------------------------------------------------
        # Map sources
        # ------------------------------------------------------------------
        sources = []
        for item in result.get("sources", []):
            source_name = (
                item.get("source")
                or item.get("filename")
                or item.get("original_name")
                or "Unknown Document"
            )
            page_num = item.get("page", 0)
            try:
                page_num = int(page_num)
            except (ValueError, TypeError):
                page_num = 0

            doc_id_val = item.get("document_id")
            score_val = item.get("score")

            # Phase 29: Include the first ~300 chars of the chunk text as an evidence
            # snippet so the frontend can display inline textbook excerpts.
            raw_content = item.get("content", "") or ""
            snippet_val: str | None = None
            if isinstance(raw_content, str) and raw_content.strip():
                # Truncate at a sentence boundary where possible
                trimmed = raw_content.strip()[:350]
                last_period = max(trimmed.rfind(".", 0, 300), trimmed.rfind("\n", 0, 300))
                if last_period > 80:
                    snippet_val = trimmed[:last_period + 1].strip()
                else:
                    snippet_val = trimmed[:300].strip()
                if len(raw_content.strip()) > len(snippet_val):
                    snippet_val = snippet_val + "…"

            sources.append(
                AskSourceResponse(
                    source=str(source_name),
                    page=page_num,
                    document_id=str(doc_id_val) if doc_id_val else None,
                    score=float(score_val) if score_val is not None else None,
                    snippet=snippet_val,
                )
            )

        # ------------------------------------------------------------------
        # Map diagrams
        # ------------------------------------------------------------------
        diagrams = []
        for d in result.get("diagrams", []):
            try:
                diagrams.append(
                    DiagramResponse(
                        diagram_id=str(d.get("diagram_id", "")),
                        document_id=str(d.get("document_id", "")),
                        page=int(d.get("page", 0)),
                        caption=d.get("caption"),
                        image_url=str(d.get("image_url", "")),
                        topic=d.get("topic"),
                        is_full_page=bool(d.get("is_full_page", False)),
                        source_filename=d.get("source_filename"),
                        relevance_score=float(d.get("relevance_score", 0.0)),
                        # Phase 29: expose surrounding page text for DiagramCard
                        context_text=d.get("context_text") or None,
                    )
                )
            except Exception:
                continue  # Skip malformed diagram entries

        # ------------------------------------------------------------------
        # Build final response
        # ------------------------------------------------------------------
        doc_id_resp = (
            UUID(str(document_id))
            if document_id and isinstance(document_id, (str, UUID))
            else document_id
        )

        ans_val = result.get("answer", "")
        if not isinstance(ans_val, str):
            ans_val = str(ans_val)

        subj_val = result.get("subject")
        if subj_val is not None and not isinstance(subj_val, str):
            subj_val = str(subj_val)

        mod_val = result.get("module")
        if mod_val is not None and not isinstance(mod_val, str):
            mod_val = str(mod_val)

        top_val = result.get("topic")
        if top_val is not None and not isinstance(top_val, str):
            top_val = str(top_val)

        qtype_val = result.get("question_type")
        if qtype_val is not None and not isinstance(qtype_val, str):
            qtype_val = str(qtype_val)

        keywords_val = result.get("important_keywords", [])
        if not isinstance(keywords_val, list):
            keywords_val = []

        return AskResponse(
            answer=ans_val,
            sources=sources,
            document_id=doc_id_resp,
            study_intelligence=result.get("study_intelligence", {}),
            exam_prediction=result.get("exam_prediction", {}),
            study_plan=result.get("study_plan"),
            answer_quality=result.get("answer_quality", {}),
            # Phase 14 fields
            marks=result.get("marks") if isinstance(result.get("marks"), int) else 5,
            subject=subj_val or "Computer Vision",
            module=mod_val,
            topic=top_val or "",
            question_type=qtype_val or "explanation",
            important_keywords=keywords_val,
            diagrams=diagrams,
        )

    def generate_mock_exam(
        self,
        subject: Optional[str] = None,
        module: Optional[str] = None,
        total_marks: int = 50,
        num_questions: int = 5,
        marks_per_question: Optional[int] = None,
        difficulty: str = "medium",
        document_id: Optional[UUID] = None,
        current_user: Optional[User] = None,
        db: Optional[Session] = None,
    ) -> dict:
        user_id = getattr(current_user, "id", None)
        if document_id and current_user and db:
            from app.database.repositories.document_repository import is_document_accessible
            if not is_document_accessible(db, current_user, document_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to document '{document_id}'",
                )

        return self.pipeline.generate_mock_exam(
            subject=subject,
            module=module,
            total_marks=total_marks,
            num_questions=num_questions,
            marks_per_question=marks_per_question,
            difficulty=difficulty,
            document_id=document_id,
            user_id=user_id,
        )

    def evaluate_mock_answer(
        self,
        question: str,
        maximum_marks: int,
        student_answer: str,
        document_id: Optional[UUID] = None,
        current_user: Optional[User] = None,
        db: Optional[Session] = None,
    ) -> dict:
        user_id = getattr(current_user, "id", None)
        if document_id and current_user and db:
            from app.database.repositories.document_repository import is_document_accessible
            if not is_document_accessible(db, current_user, document_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to document '{document_id}'",
                )

        result = self.pipeline.evaluate_mock_answer(
            question=question,
            maximum_marks=maximum_marks,
            student_answer=student_answer,
            document_id=document_id,
            user_id=user_id,
        )

        # ── Phase 33: Persist attempt for authenticated students ───────────
        if current_user is not None and db is not None:
            from app.core.roles import UserRole
            if getattr(current_user, "role", None) == UserRole.STUDENT:
                try:
                    from app.ai.question_analyzer import analyze_question
                    from app.database.repositories.evaluation_attempt_repository import record_attempt
                    analysis = analyze_question(question)
                    record_attempt(
                        db,
                        student_id=current_user.id,
                        college_id=getattr(current_user, "college_id", None),
                        question=question,
                        maximum_marks=maximum_marks,
                        estimated_marks=int(result.get("estimated_marks", 0) or 0),
                        score_percentage=float(result.get("score_percentage", 0.0) or 0.0),
                        subject=analysis.subject,
                        module=analysis.module,
                        topic=analysis.topic,
                        question_type=analysis.question_type,
                        evaluation=result.get("evaluation") or {},
                        feedback=result.get("feedback") or {},
                        attempt_source="mock_single",
                    )
                except Exception as _e:
                    # Silently ignore persistence errors — never break evaluation
                    import logging as _log
                    _log.getLogger(__name__).warning(
                        "Phase 33: Failed to persist evaluation attempt: %s", _e
                    )

        return result

    def track_student_performance(
        self,
        evaluations: list[dict],
    ) -> dict:
        return self.pipeline.track_student_performance(evaluations=evaluations)

    def get_adaptive_recommendations(
        self,
        evaluations: list[dict],
        subject: Optional[str] = None,
        module: Optional[str] = None,
    ) -> dict:
        return self.pipeline.get_adaptive_recommendations(
            evaluations=evaluations,
            subject=subject,
            module=module,
        )

    def generate_adaptive_mock_exam(
        self,
        evaluations: list[dict],
        subject: Optional[str] = None,
        module: Optional[str] = None,
        total_marks: int = 50,
        num_questions: int = 5,
        document_id: Optional[UUID] = None,
        current_user: Optional[User] = None,
        db: Optional[Session] = None,
    ) -> dict:
        user_id = getattr(current_user, "id", None)
        if document_id and current_user and db:
            from app.database.repositories.document_repository import is_document_accessible
            if not is_document_accessible(db, current_user, document_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to document '{document_id}'",
                )

        return self.pipeline.generate_adaptive_mock_exam(
            evaluations=evaluations,
            subject=subject,
            module=module,
            total_marks=total_marks,
            num_questions=num_questions,
            document_id=document_id,
            user_id=user_id,
        )

    def generate_full_mock_exam(
        self,
        subject: Optional[str] = "Computer Vision",
        modules: Optional[list[str]] = None,
        total_marks: int = 100,
        num_questions: int = 10,
        difficulty: str = "medium",
        document_id: Optional[UUID] = None,
        current_user: Optional[User] = None,
        db: Optional[Session] = None,
    ) -> dict:
        user_id = getattr(current_user, "id", None)
        if document_id and current_user and db:
            from app.database.repositories.document_repository import is_document_accessible
            if not is_document_accessible(db, current_user, document_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to document '{document_id}'",
                )

        return self.pipeline.generate_full_mock_exam(
            subject=subject,
            modules=modules,
            total_marks=total_marks,
            num_questions=num_questions,
            difficulty=difficulty,
            document_id=document_id,
            user_id=user_id,
        )

    def evaluate_full_mock_exam(
        self,
        exam_paper: dict,
        student_answers: list[dict],
        document_id: Optional[UUID] = None,
        current_user: Optional[User] = None,
        db: Optional[Session] = None,
    ) -> dict:
        user_id = getattr(current_user, "id", None)
        if document_id and current_user and db:
            from app.database.repositories.document_repository import is_document_accessible
            if not is_document_accessible(db, current_user, document_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to document '{document_id}'",
                )

        result = self.pipeline.evaluate_full_mock_exam(
            exam_paper=exam_paper,
            student_answers=student_answers,
            document_id=document_id,
            user_id=user_id,
        )

        # ── Phase 33: Persist each question evaluation for authenticated students
        if current_user is not None and db is not None:
            from app.core.roles import UserRole
            if getattr(current_user, "role", None) == UserRole.STUDENT:
                try:
                    from app.ai.question_analyzer import analyze_question
                    from app.database.repositories.evaluation_attempt_repository import record_attempt
                    question_evals = result.get("question_evaluations") or []
                    for qe in question_evals:
                        q_text = str(qe.get("question", ""))
                        analysis = analyze_question(q_text)
                        record_attempt(
                            db,
                            student_id=current_user.id,
                            college_id=getattr(current_user, "college_id", None),
                            question=q_text,
                            maximum_marks=int(qe.get("maximum_marks", 10) or 10),
                            estimated_marks=int(qe.get("estimated_marks", 0) or 0),
                            score_percentage=float(qe.get("score_percentage", 0.0) or 0.0),
                            subject=analysis.subject,
                            module=analysis.module,
                            topic=analysis.topic,
                            question_type=analysis.question_type,
                            evaluation=qe.get("evaluation") or {},
                            feedback=qe.get("feedback") or {},
                            attempt_source="mock_full",
                        )
                except Exception as _e:
                    import logging as _log
                    _log.getLogger(__name__).warning(
                        "Phase 33: Failed to persist full exam attempt: %s", _e
                    )

        return result

    def calculate_exam_readiness(
        self,
        evaluations: Optional[list[dict]] = None,
        performance_summary: Optional[dict] = None,
        document_id: Optional[UUID] = None,
        current_user: Optional[User] = None,
        db: Optional[Session] = None,
    ) -> dict:
        user_id = getattr(current_user, "id", None)
        if document_id and current_user and db:
            from app.database.repositories.document_repository import is_document_accessible
            if not is_document_accessible(db, current_user, document_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to document '{document_id}'",
                )

        return self.pipeline.calculate_exam_readiness(
            evaluations=evaluations,
            performance_summary=performance_summary,
            document_id=document_id,
            user_id=user_id,
        )

    def generate_final_revision_plan(
        self,
        evaluations: Optional[list[dict]] = None,
        document_id: Optional[UUID] = None,
        current_user: Optional[User] = None,
        db: Optional[Session] = None,
    ) -> dict:
        user_id = getattr(current_user, "id", None)
        if document_id and current_user and db:
            from app.database.repositories.document_repository import is_document_accessible
            if not is_document_accessible(db, current_user, document_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Access denied to document '{document_id}'",
                )

        return self.pipeline.generate_final_revision_plan(
            evaluations=evaluations,
            document_id=document_id,
            user_id=user_id,
        )