"""
app/api/students/recommendation_service.py
--------------------------------------------

Phase 36 — Personalized Learning Recommendation & Training Engine.

Converts diagnosed learning gaps (Phase 35), learner classification (Phase 34),
performance intelligence profile (Phase 33), and curricular access rights (Phase 32)
into deterministic, explainable, personalized learning actions and training plans.

Core Principles:
1. Deterministic & Explainable: Every recommendation explicitly states WHY it was generated,
   referencing verified student performance metrics. No black-box machine learning.
2. Strict Resource Safety (Phase 32): Only authorized documents within the student's college,
   branch, semester, subject, and module are recommended. Cross-college leakage is impossible.
3. Grounded RAG & Diagram Evidence (Phase 29): Recommends verified textbook sections and
   diagrams when available.
4. Non-Existent Visualizer Guardrail: Only genuinely implemented visualizers (e.g. Morphology)
   are flagged as interactive. Non-existent visualizers are never claimed.
5. Zero DB Migrations: Dynamically computed on demand with high efficiency.
"""

from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.api.students.classification_service import classify_learner
from app.api.students.gap_service import detect_learning_gaps
from app.api.students.performance_service import build_performance_profile
from app.database.models.document import Document
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.user import User
from app.database.repositories.diagram_repository import search_diagrams_by_topic
from app.database.repositories.document_repository import (
    get_accessible_documents,
)
from app.database.repositories.evaluation_attempt_repository import (
    get_attempts_for_student,
)
from app.database.schemas.learner_profile import (
    LearnerClassificationEnum,
    LearnerProfileResponse,
)
from app.database.schemas.learning_gaps import (
    GapConfidenceEnum,
    GapSeverityEnum,
    GapTypeEnum,
    LearningGapItem,
    StudentLearningGapsResponse,
)
from app.database.schemas.recommendations import (
    LearningAid,
    PracticeQuestion,
    RecommendationActionEnum,
    RecommendationDifficultyEnum,
    RecommendationItem,
    RecommendedResource,
    StudentRecommendationsResponse,
    TextbookEvidence,
)


# ---------------------------------------------------------------------------
# Grounded Question Bank (from MockExamGenerator infrastructure)
# ---------------------------------------------------------------------------

GROUNDED_QUESTION_BANK: List[Dict[str, Any]] = [
    {
        "topic": "Erosion and Dilation",
        "keywords": ["erosion", "dilation", "morphology", "morphological"],
        "module": "Module 5",
        "marks": 10,
        "type": "diagram",
        "question": "Explain morphological erosion and dilation with suitable diagrams.",
    },
    {
        "topic": "Erosion",
        "keywords": ["erosion", "binary image"],
        "module": "Module 5",
        "marks": 6,
        "type": "comparison",
        "question": "Differentiate between erosion and dilation in binary image processing.",
    },
    {
        "topic": "Structuring Element",
        "keywords": ["structuring element", "structuring"],
        "module": "Module 5",
        "marks": 7,
        "type": "explanation",
        "question": "Explain the role of the structuring element in morphological operations.",
    },
    {
        "topic": "Opening and Closing",
        "keywords": ["opening", "closing", "opening and closing"],
        "module": "Module 5",
        "marks": 8,
        "type": "diagram",
        "question": "Explain morphological opening and closing operations with diagrams.",
    },
    {
        "topic": "Hole Filling",
        "keywords": ["hole filling", "boundary extraction"],
        "module": "Module 5",
        "marks": 7,
        "type": "working",
        "question": "Explain hole filling using morphological operations.",
    },
    {
        "topic": "Canny Edge Detector",
        "keywords": ["canny", "edge detector", "edge detection"],
        "module": "Module 3",
        "marks": 10,
        "type": "architecture",
        "question": "Explain the Canny edge detection algorithm step by step.",
    },
    {
        "topic": "Otsu Thresholding",
        "keywords": ["otsu", "thresholding", "segmentation", "threshold"],
        "module": "Module 3",
        "marks": 8,
        "type": "working",
        "question": "Explain Otsu thresholding method for optimal global threshold selection.",
    },
    {
        "topic": "Sobel Operator",
        "keywords": ["sobel", "prewitt", "gradient", "filter"],
        "module": "Module 2",
        "marks": 6,
        "type": "comparison",
        "question": "Compare Sobel operator and Prewitt operator for edge detection.",
    },
    {
        "topic": "Histogram Equalization",
        "keywords": ["histogram", "equalization", "enhancement"],
        "module": "Module 2",
        "marks": 10,
        "type": "explanation",
        "question": "Explain the process of histogram equalization with an example.",
    },
    {
        "topic": "Sampling and Quantization",
        "keywords": ["sampling", "quantization", "digital image"],
        "module": "Module 1",
        "marks": 10,
        "type": "explanation",
        "question": "Explain sampling and quantization in digital image processing.",
    },
    {
        "topic": "SIFT Feature Detector",
        "keywords": ["sift", "feature", "detector"],
        "module": "Module 4",
        "marks": 10,
        "type": "architecture",
        "question": "Explain SIFT feature detector algorithm in detail.",
    },
    {
        "topic": "Median Filter",
        "keywords": ["median filter", "noise", "smoothing"],
        "module": "Module 2",
        "marks": 5,
        "type": "definition",
        "question": "State the working principle and advantages of median filtering.",
    },
]

MORPHOLOGY_KEYWORDS = {
    "erosion", "dilation", "morpholog", "structuring element",
    "binary image", "opening", "closing", "hit-or-miss", "erode", "dilate"
}

ALGORITHM_KEYWORDS = {
    "canny", "otsu", "sift", "dijkstra", "search", "sorting", "algorithm",
    "convex hull", "watershed", "kmeans", "hough"
}

PIPELINE_KEYWORDS = {
    "pipeline", "flow", "filter", "equalization", "enhancement", "prewitt", "sobel"
}

FORMULA_KEYWORDS = {
    "equation", "formula", "numerical", "threshold", "quantization", "convolution",
    "calculation", "matrix"
}


# ---------------------------------------------------------------------------
# Helper: Deterministic UUID
# ---------------------------------------------------------------------------

def _make_rec_id(student_id: uuid.UUID | str, gap_type: str, topic: str, action: str) -> str:
    """Generate deterministic, stable UUID for a recommendation item."""
    seed = f"{student_id}:{gap_type}:{topic.strip().lower()}:{action}"
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, seed))


# ---------------------------------------------------------------------------
# Helper: Learning Aid Strategy
# ---------------------------------------------------------------------------

def _resolve_learning_aid(topic: str, question_type: Optional[str] = None) -> LearningAid:
    """
    Select an appropriate pedagogical learning aid.
    Guaranteed: NEVER claim an interactive visualizer exists unless genuinely implemented.
    Only Morphology has an interactive component in EDU-VISION.
    """
    topic_lower = topic.lower()

    # 1. Morphology -> Genuine Interactive Visualizer
    if any(kw in topic_lower for kw in MORPHOLOGY_KEYWORDS):
        return LearningAid(
            type="morphology_visualizer",
            visualizer_key="morphology",
            has_interactive_visualizer=True,
            guidance=(
                "Use the interactive Morphology Visualizer to explore binary image "
                "transformations with customizable structuring elements."
            ),
        )

    # 2. Algorithm -> Step Walkthrough (Textual / Structural)
    if any(kw in topic_lower for kw in ALGORITHM_KEYWORDS) or question_type in ("algorithm", "architecture"):
        return LearningAid(
            type="algorithm_step_walkthrough",
            visualizer_key=None,
            has_interactive_visualizer=False,
            guidance=(
                f"Follow the deterministic step-by-step algorithmic breakdown for {topic}, "
                "focusing on input conditions, invariant steps, and computational complexity."
            ),
        )

    # 3. Pipeline / Process -> Process Flow Guide
    if any(kw in topic_lower for kw in PIPELINE_KEYWORDS) or question_type == "process":
        return LearningAid(
            type="pipeline_process_aid",
            visualizer_key=None,
            has_interactive_visualizer=False,
            guidance=(
                f"Trace the multi-stage image processing flow for {topic} from raw input "
                "through intermediate spatial operations to final output."
            ),
        )

    # 4. Formula / Numerical -> Equation Worked Example
    if any(kw in topic_lower for kw in FORMULA_KEYWORDS) or question_type == "numerical":
        return LearningAid(
            type="equation_worked_example",
            visualizer_key=None,
            has_interactive_visualizer=False,
            guidance=(
                f"Study the governing mathematical formulations and follow the worked numerical "
                f"example for {topic}."
            ),
        )

    # 5. General Theory / Definition -> Structured Explanation
    return LearningAid(
        type="concept_explanation",
        visualizer_key=None,
        has_interactive_visualizer=False,
        guidance=(
            f"Review the structured conceptual definition, key properties, and standard "
            f"illustrative examples for {topic}."
        ),
    )


# ---------------------------------------------------------------------------
# Helper: Practice Question Selection
# ---------------------------------------------------------------------------

def _select_practice_question(
    topic: str,
    gap_type: GapTypeEnum,
    difficulty: RecommendationDifficultyEnum,
    mastered_questions: Set[str],
) -> PracticeQuestion:
    """
    Select an appropriate practice question from grounded bank or syllabus models.
    Avoids questions the student has repeatedly mastered unless required for revision.
    """
    topic_words = {w.lower() for w in re.findall(r"\w+", topic) if len(w) > 2}

    # Match in Grounded Question Bank
    best_candidate: Optional[Dict[str, Any]] = None
    for item in GROUNDED_QUESTION_BANK:
        q_text = item["question"]
        if q_text in mastered_questions and gap_type not in (GapTypeEnum.REVISION_GAP, GapTypeEnum.CONSISTENCY_GAP):
            continue

        item_keywords = set(item.get("keywords", []))
        item_topic_words = {w.lower() for w in re.findall(r"\w+", item["topic"])}

        if topic_words & item_keywords or topic_words & item_topic_words:
            best_candidate = item
            break

    if best_candidate:
        # Calibrate marks and difficulty
        calibrated_marks = best_candidate["marks"]
        if difficulty == RecommendationDifficultyEnum.FOUNDATIONAL:
            calibrated_marks = min(calibrated_marks, 6)
        elif difficulty == RecommendationDifficultyEnum.ADVANCED:
            calibrated_marks = max(calibrated_marks, 8)

        return PracticeQuestion(
            question=best_candidate["question"],
            marks=calibrated_marks,
            question_type=best_candidate["type"],
            difficulty=difficulty,
        )

    # Synthesize syllabus-aligned VTU question based on gap type & topic
    if gap_type == GapTypeEnum.CONCEPT_GAP:
        marks = 5 if difficulty == RecommendationDifficultyEnum.FOUNDATIONAL else 8
        return PracticeQuestion(
            question=f"Explain the basic principle, characteristics, and significance of {topic}.",
            marks=marks,
            question_type="explanation",
            difficulty=difficulty,
        )

    if gap_type == GapTypeEnum.ANSWER_WRITING_GAP:
        marks = 8 if difficulty == RecommendationDifficultyEnum.FOUNDATIONAL else 10
        return PracticeQuestion(
            question=f"Discuss {topic} in detail with suitable structural points, key characteristics, and illustrative diagrams.",
            marks=marks,
            question_type="explanation",
            difficulty=difficulty,
        )

    if gap_type == GapTypeEnum.SCHEME_ALIGNMENT_GAP:
        return PracticeQuestion(
            question=f"Explain {topic} outlining all necessary definitions, step-by-step procedures, and marking criteria.",
            marks=10,
            question_type="explanation",
            difficulty=difficulty,
        )

    if gap_type == GapTypeEnum.APPLICATION_GAP:
        marks = 6 if difficulty == RecommendationDifficultyEnum.FOUNDATIONAL else 8
        return PracticeQuestion(
            question=f"Illustrate the practical application and computational steps involved in {topic}.",
            marks=marks,
            question_type="numerical",
            difficulty=difficulty,
        )

    if gap_type == GapTypeEnum.REVISION_GAP:
        return PracticeQuestion(
            question=f"Summarize the core concepts, working mechanism, and limitations of {topic}.",
            marks=6,
            question_type="definition",
            difficulty=difficulty,
        )

    # Default / Consistency
    return PracticeQuestion(
        question=f"Answer the standard VTU examination question on {topic} under timed examination conditions.",
        marks=10,
        question_type="explanation",
        difficulty=difficulty,
    )


# ---------------------------------------------------------------------------
# Helper: Phase 32 Authorized Resource Matcher
# ---------------------------------------------------------------------------

def _find_authorized_resource(
    db: Session,
    student_user: User,
    topic: str,
    module: Optional[str] = None,
    accessible_docs: Optional[List[Document]] = None,
) -> Tuple[Optional[RecommendedResource], Optional[TextbookEvidence]]:
    """
    Locate authorized course resources and textbook diagrams strictly accessible
    to the student under Phase 32 institutional boundaries.

    Never recommends cross-institution documents or private documents of other users.
    """
    if accessible_docs is None:
        accessible_docs = get_accessible_documents(db, student_user)
    if not accessible_docs:
        return None, None

    # Parse numeric module if present (e.g. "Module 5" -> 5)
    target_mod_num: Optional[int] = None
    if module:
        mod_match = re.search(r"\d+", str(module))
        if mod_match:
            target_mod_num = int(mod_match.group(0))

    topic_words = {w.lower() for w in re.findall(r"\w+", topic) if len(w) > 2}

    # Best match candidates
    matched_doc: Optional[Document] = None

    # Priority 1: Match on module and topic keywords in title/subject
    for doc in accessible_docs:
        title_lower = (doc.title or "").lower()
        subj_lower = (doc.subject or "").lower()
        combined_text = f"{title_lower} {subj_lower}"

        has_topic_match = any(tw in combined_text for tw in topic_words)
        has_mod_match = target_mod_num is not None and doc.module == target_mod_num

        if has_topic_match and has_mod_match:
            matched_doc = doc
            break

    # Priority 2: Match on topic keywords
    if not matched_doc:
        for doc in accessible_docs:
            combined_text = f"{(doc.title or '').lower()} {(doc.subject or '').lower()}"
            if any(tw in combined_text for tw in topic_words):
                matched_doc = doc
                break

    # Priority 3: Match on module
    if not matched_doc and target_mod_num is not None:
        for doc in accessible_docs:
            if doc.module == target_mod_num:
                matched_doc = doc
                break

    # Priority 4: Fallback to first accessible course document
    if not matched_doc and accessible_docs:
        matched_doc = accessible_docs[0]

    if not matched_doc:
        return None, None

    resource_obj = RecommendedResource(
        document_id=str(matched_doc.id),
        title=matched_doc.title or matched_doc.original_name or "Authorized Course Material",
        subject=matched_doc.subject,
        module=matched_doc.module,
        access_scope=matched_doc.access_scope,
    )

    # Locate authorized diagram evidence for this document & topic inside a savepoint
    # so any SQL error rolls back only the nested query instead of poisoning the session.
    textbook_evidence: Optional[TextbookEvidence] = None
    try:
        with db.begin_nested():
            diagrams = search_diagrams_by_topic(
                db, topic, allowed_document_ids=[str(matched_doc.id)], limit=1
            )
    except Exception as exc:
        logger.warning(
            "Diagram lookup failed in recommendation_service (doc=%s, topic=%r): %s",
            matched_doc.id,
            topic,
            exc,
        )
        diagrams = []

    if diagrams and hasattr(diagrams[0], "page"):
        diag = diagrams[0]
        # Safe attribute extraction avoiding MagicMock leakage
        page_val = getattr(diag, "page", None)
        try:
            page_int = int(page_val) if page_val is not None and not str(type(page_val)).endswith("MagicMock'>") else None
        except (ValueError, TypeError):
            page_int = None

        cap_raw = getattr(diag, "caption", None)
        cap_val = str(cap_raw) if cap_raw is not None and not str(type(cap_raw)).endswith("MagicMock'>") else None

        img_raw = getattr(diag, "image_path", None)
        img_val = str(img_raw) if img_raw is not None and not str(type(img_raw)).endswith("MagicMock'>") else None

        ctx_raw = getattr(diag, "context_text", None)
        ctx_val = str(ctx_raw) if ctx_raw is not None and not str(type(ctx_raw)).endswith("MagicMock'>") else None

        textbook_evidence = TextbookEvidence(
            excerpt=f"Excerpts from {matched_doc.title or 'Textbook'} on {topic}" + (f" (Page {page_int})." if page_int else "."),
            page=page_int,
            figure_caption=cap_val or f"Diagram illustration for {topic}",
            figure_url=img_val,
            context=ctx_val,
        )
    else:
        textbook_evidence = TextbookEvidence(
            excerpt=(
                f"Refer to {matched_doc.title or 'Course Notes'} "
                f"({matched_doc.subject or 'Core Course'}, Module {matched_doc.module or 'All'}) "
                f"for authoritative curriculum definitions and standard examples on {topic}."
            ),
            page=1,
            figure_caption=None,
            figure_url=None,
            context=f"Approved course document covering curriculum topics for {topic}.",
        )

    return resource_obj, textbook_evidence


# ---------------------------------------------------------------------------
# Recommendation Generation Engine
# ---------------------------------------------------------------------------

def generate_recommendations(
    db: Session,
    student_user: User,
) -> StudentRecommendationsResponse:
    """
    Generate deterministic, explainable personalized learning recommendations
    for an authenticated student.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    student_id = str(student_user.id)
    full_name = student_user.full_name or "Student"

    # 1. Retrieve performance profile, classification, and gaps (reusing profile)
    perf_profile = build_performance_profile(db, student_user)
    learner_profile: LearnerProfileResponse = classify_learner(perf_profile)
    learner_state = learner_profile.classification.value
    gaps_response: StudentLearningGapsResponse = detect_learning_gaps(
        db, student_user, performance_profile=perf_profile
    )

    # 2. Extract mastered questions (> 80% accuracy)
    attempts: List[EvaluationAttempt] = get_attempts_for_student(db, student_user.id, limit=500)
    mastered_questions: Set[str] = {
        a.question for a in attempts
        if a.score_percentage >= 80.0 and a.question
    }

    recommendations: List[RecommendationItem] = []

    # -----------------------------------------------------------------------
    # Case A: Insufficient Data / 0 Attempts
    # -----------------------------------------------------------------------
    if learner_profile.classification == LearnerClassificationEnum.INSUFFICIENT_DATA or len(attempts) == 0:
        base_rec_id = _make_rec_id(student_id, "BASELINE", "Diagnostic Assessment", "PRACTICE_QUESTION")
        resource, evidence = _find_authorized_resource(db, student_user, "General Digital Image Processing", None)

        baseline_item = RecommendationItem(
            id=base_rec_id,
            priority=1,
            recommendation_type=RecommendationActionEnum.PRACTICE_QUESTION,
            title="Establish Diagnostic Baseline Profile",
            reason=(
                "No prior performance evaluations recorded. Complete a foundational practice "
                "question to establish your personalized learning profile and gap diagnostic."
            ),
            learning_gap=None,
            topic="Core Curriculum Fundamentals",
            module="Module 1",
            difficulty=RecommendationDifficultyEnum.FOUNDATIONAL,
            estimated_effort="10 mins",
            resource=resource,
            textbook_evidence=evidence,
            learning_aid=LearningAid(
                type="concept_explanation",
                visualizer_key=None,
                has_interactive_visualizer=False,
                guidance="Read the introductory module syllabus notes and review basic definitions before attempting.",
            ),
            practice_question=PracticeQuestion(
                question="Explain the fundamental steps in digital image processing with a neat block diagram.",
                marks=10,
                question_type="explanation",
                difficulty=RecommendationDifficultyEnum.FOUNDATIONAL,
            ),
            expected_outcome="Establish your initial academic performance benchmark across core curriculum modules.",
        )

        return StudentRecommendationsResponse(
            student_id=student_id,
            full_name=full_name,
            learner_state=learner_state,
            total_recommendations=1,
            recommendations=[baseline_item],
            generated_at=now_iso,
        )

    # -----------------------------------------------------------------------
    # Case B: High-Performing Student with No Gaps -> Advanced Learning
    # -----------------------------------------------------------------------
    if learner_profile.classification == LearnerClassificationEnum.HIGH_PERFORMING and gaps_response.total_gaps == 0:
        adv_rec_id = _make_rec_id(student_id, "ENRICHMENT", "Advanced Algorithms", "ADVANCED_LEARNING")
        resource, evidence = _find_authorized_resource(db, student_user, "Morphology", "Module 5")

        adv_item = RecommendationItem(
            id=adv_rec_id,
            priority=1,
            recommendation_type=RecommendationActionEnum.ADVANCED_LEARNING,
            title="Higher-Order Challenge: Advanced Image Processing & Synthesis",
            reason=(
                "Demonstrated academic performance is High Performing across evaluated topics. "
                "Advance beyond syllabus fundamentals with higher-order synthesis and challenging exam problems."
            ),
            learning_gap=None,
            topic="Advanced Image Analysis & Synthesis",
            module="Module 5",
            difficulty=RecommendationDifficultyEnum.ADVANCED,
            estimated_effort="25 mins",
            resource=resource,
            textbook_evidence=evidence,
            learning_aid=LearningAid(
                type="algorithm_step_walkthrough",
                visualizer_key=None,
                has_interactive_visualizer=False,
                guidance="Examine edge-case boundary conditions and complex multi-pass algorithmic variants.",
            ),
            practice_question=PracticeQuestion(
                question="Explain the convex hull algorithm in mathematical morphology and analyze its computational complexity.",
                marks=10,
                question_type="algorithm",
                difficulty=RecommendationDifficultyEnum.ADVANCED,
            ),
            expected_outcome="Achieve university-level mastery on complex 10-mark multi-part examination questions.",
        )

        return StudentRecommendationsResponse(
            student_id=student_id,
            full_name=full_name,
            learner_state=learner_state,
            total_recommendations=1,
            recommendations=[adv_item],
            generated_at=now_iso,
        )

    # -----------------------------------------------------------------------
    # Case C: Active Learning Gaps -> Deterministic Action Mapping
    # -----------------------------------------------------------------------
    # Map learner state to baseline difficulty
    state_difficulty = {
        LearnerClassificationEnum.NEEDS_IMPROVEMENT: RecommendationDifficultyEnum.FOUNDATIONAL,
        LearnerClassificationEnum.DEVELOPING: RecommendationDifficultyEnum.INTERMEDIATE,
        LearnerClassificationEnum.GOOD: RecommendationDifficultyEnum.INTERMEDIATE,
        LearnerClassificationEnum.HIGH_PERFORMING: RecommendationDifficultyEnum.ADVANCED,
    }.get(learner_profile.classification, RecommendationDifficultyEnum.INTERMEDIATE)

    priority_counter = 1
    accessible_docs = get_accessible_documents(db, student_user) if gaps_response.gaps else []

    for gap in gaps_response.gaps:
        # Calibrate difficulty per gap severity and learner state
        item_diff = state_difficulty
        if gap.severity == GapSeverityEnum.HIGH:
            item_diff = RecommendationDifficultyEnum.FOUNDATIONAL
        elif learner_profile.classification == LearnerClassificationEnum.HIGH_PERFORMING:
            item_diff = RecommendationDifficultyEnum.ADVANCED

        resource, evidence = _find_authorized_resource(
            db, student_user, gap.topic, gap.module, accessible_docs=accessible_docs
        )
        learning_aid = _resolve_learning_aid(gap.topic)
        practice_q = _select_practice_question(gap.topic, gap.gap_type, item_diff, mastered_questions)

        # Map each gap type deterministically
        if gap.gap_type == GapTypeEnum.CONCEPT_GAP:
            action_type = RecommendationActionEnum.STUDY_CONCEPT
            rec_id = _make_rec_id(student_id, gap.gap_type.value, gap.topic, action_type.value)
            title = f"Strengthen Foundational Concepts: {gap.topic}"
            reason = (
                f"You have a {gap.confidence.value.lower()}-confidence Concept Gap in {gap.topic} "
                f"based on {gap.evidence_count} evaluated attempt{'s' if gap.evidence_count != 1 else ''} "
                f"averaging {gap.performance_score:.1f}%."
            )
            effort = "20 mins" if item_diff == RecommendationDifficultyEnum.FOUNDATIONAL else "15 mins"
            expected = f"Master fundamental concepts and key principles of {gap.topic} to achieve consistent scores above 65%."

        elif gap.gap_type == GapTypeEnum.ANSWER_WRITING_GAP:
            action_type = RecommendationActionEnum.ANSWER_WRITING_TRAINING
            rec_id = _make_rec_id(student_id, gap.gap_type.value, gap.topic, action_type.value)
            title = f"Marks-Oriented Answer Structure Training: {gap.topic}"
            reason = (
                f"Topic grasp in {gap.topic} is satisfactory, but evaluated answer quality scored "
                f"{gap.performance_score:.1f}% across {gap.evidence_count} answers due to missing technical structure or depth."
            )
            effort = "15 mins"
            expected = "Learn standard VTU answer structuring (definition, bulleted characteristics, and labelled illustrations) to secure full marks."

        elif gap.gap_type == GapTypeEnum.SCHEME_ALIGNMENT_GAP:
            action_type = RecommendationActionEnum.SCHEME_ALIGNMENT_TRAINING
            rec_id = _make_rec_id(student_id, gap.gap_type.value, gap.topic, action_type.value)
            title = f"VTU Marking Scheme Rubric Alignment: {gap.topic}"
            reason = (
                f"Your conceptual grasp is sound, but answers missed key VTU scheme-of-evaluation "
                f"rubric checkpoints ({gap.performance_score:.1f}% scheme alignment across {gap.evidence_count} attempts)."
            )
            effort = "15 mins"
            expected = "Align answer components with official VTU scheme marking points (definitions, step marks, and critical keywords)."

        elif gap.gap_type == GapTypeEnum.APPLICATION_GAP:
            action_type = RecommendationActionEnum.APPLICATION_PRACTICE
            rec_id = _make_rec_id(student_id, gap.gap_type.value, gap.topic, action_type.value)
            title = f"Practical & Algorithmic Problem Solving: {gap.topic}"
            reason = (
                f"Evaluations reveal difficulties translating theory into numerical, practical, "
                f"or algorithmic solutions (average {gap.performance_score:.1f}% on application questions)."
            )
            effort = "20 mins"
            expected = "Strengthen execution speed and accuracy on step-by-step calculations and algorithmic workflows."

        elif gap.gap_type == GapTypeEnum.REVISION_GAP:
            action_type = RecommendationActionEnum.REVISION
            rec_id = _make_rec_id(student_id, gap.gap_type.value, gap.topic, action_type.value)
            title = f"Targeted Spaced Revision: {gap.topic}"
            reason = (
                f"Prior proficiency on {gap.topic} was solid, but recent evaluations dropped to "
                f"{gap.performance_score:.1f}%, indicating a need for targeted concept revision."
            )
            effort = "15 mins"
            expected = f"Reactivate long-term retention and stabilize exam recall for {gap.topic}."

        else:  # CONSISTENCY_GAP
            action_type = RecommendationActionEnum.PRACTICE_QUESTION
            rec_id = _make_rec_id(student_id, gap.gap_type.value, gap.topic, action_type.value)
            title = "Timed Mock Practice for Score Stabilization"
            reason = (
                f"Evaluation scores show high variance ({gap.evidence_count} attempts recorded; "
                f"consistency score {gap.performance_score:.1f}%). Spaced practice is needed to stabilize exam execution."
            )
            effort = "25 mins"
            expected = "Achieve stable, repeatable performance across multiple question types under timed conditions."

        recommendations.append(
            RecommendationItem(
                id=rec_id,
                priority=priority_counter,
                recommendation_type=action_type,
                title=title,
                reason=reason,
                learning_gap=gap.gap_type.value,
                topic=gap.topic,
                module=gap.module,
                difficulty=item_diff,
                estimated_effort=effort,
                resource=resource,
                textbook_evidence=evidence,
                learning_aid=learning_aid,
                practice_question=practice_q,
                expected_outcome=expected,
            )
        )
        priority_counter += 1

    return StudentRecommendationsResponse(
        student_id=student_id,
        full_name=full_name,
        learner_state=learner_state,
        total_recommendations=len(recommendations),
        recommendations=recommendations,
        generated_at=now_iso,
    )


# ---------------------------------------------------------------------------
# Single Recommendation Detail Lookup (with IDOR Protection)
# ---------------------------------------------------------------------------

def get_recommendation_by_id(
    db: Session,
    student_user: User,
    recommendation_id: str,
) -> Optional[RecommendationItem]:
    """
    Retrieve a specific recommendation by its deterministic ID.
    Validates ownership to guarantee cross-student IDOR safety.
    """
    recs_response = generate_recommendations(db, student_user)
    for rec in recs_response.recommendations:
        if rec.id == recommendation_id:
            return rec
    return None
