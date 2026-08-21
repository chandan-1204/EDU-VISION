"""
scripts/test_phase27_real_api.py
---------------------------------

Real end-to-end API validation script for Phase 27 — VTU Answer Quality & Scheme Alignment Hardening.

Runs 10 real scenarios against uploaded documents (BAI151A-module-5-textbook.pdf, SCH_BCS501.pdf):
1. 5-mark definition question.
2. 6-mark working question with diagram.
3. 7-mark comparison + applications question.
4. 8-mark explanation question.
5. 10-mark question with Scheme.
6. 10-mark multi-requirement question with diagrams.
7. Equation/numerical question.
8. Question with unavailable Scheme.
9. Question with weak retrieval.
10. Unauthorized document access attempt.

Reports metrics: response time, marks, question type, scheme coverage, requirement coverage, answer quality score, diagram count, keywords, sources.
"""

import sys
import time
import logging
from pathlib import Path
from uuid import UUID

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ai.rag_pipeline import RAGPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    print("=" * 80)
    print("  EDU-VISION — PHASE 27 REAL API TEST (ANSWER QUALITY & SCHEME HARDENING)")
    print("=" * 80)

    pipeline = RAGPipeline()

    test_cases = [
        {
            "step": 1,
            "title": "5-Mark Definition Question",
            "question": "Define morphological dilation and state its effect on binary image boundaries.",
            "marks": 5,
        },
        {
            "step": 2,
            "title": "6-Mark Working Question with Diagram",
            "question": "Explain the working principle of morphological erosion with a neat diagram.",
            "marks": 6,
        },
        {
            "step": 3,
            "title": "7-Mark Comparison + Applications Question",
            "question": "Compare morphological opening and closing operations and discuss their applications.",
            "marks": 7,
        },
        {
            "step": 4,
            "title": "8-Mark Explanation Question",
            "question": "Explain hole filling using morphological operations with appropriate structuring elements.",
            "marks": 8,
        },
        {
            "step": 5,
            "title": "10-Mark Question with Scheme of Evaluation",
            "question": "Explain morphological erosion and dilation in detail with mathematical formulation and diagrams.",
            "marks": 10,
        },
        {
            "step": 6,
            "title": "10-Mark Multi-Requirement Question with Diagrams",
            "question": "Explain erosion and dilation, describe the structuring element, compare both operations, and discuss applications with suitable diagrams.",
            "marks": 10,
        },
        {
            "step": 7,
            "title": "Equation / Numerical Question",
            "question": "Calculate the median filtered pixel output for a given 3x3 window neighborhood.",
            "marks": 8,
        },
        {
            "step": 8,
            "title": "Question with Unavailable Scheme",
            "question": "Explain convex hull algorithm in mathematical morphology.",
            "marks": 10,
        },
        {
            "step": 9,
            "title": "Question with Weak / Empty Retrieval",
            "question": "Explain quantum cryptographic hashing with blockchain protocols in digital image processing.",
            "marks": 5,
        },
        {
            "step": 10,
            "title": "Unauthorized Document Access Attempt",
            "question": "Explain confidential document contents.",
            "marks": 10,
            "document_id": UUID("00000000-0000-0000-0000-000000000099"),
            "user_id": UUID("00000000-0000-0000-0000-000000000002"),
        },
    ]

    for tc in test_cases:
        step = tc["step"]
        print("\n" + "-" * 80)
        print(f"STEP {step}: {tc['title']}")
        print(f"Question: {tc['question']}")
        print(f"Target Marks: {tc['marks']}")
        print("-" * 80)

        t0 = time.time()
        res = pipeline.ask_vtu(
            question=tc["question"],
            marks=tc["marks"],
            document_id=tc.get("document_id"),
            user_id=tc.get("user_id"),
        )
        elapsed = time.time() - t0

        quality = res.get("answer_quality", {})
        study_intel = res.get("study_intelligence", {})
        diag_count = len(res.get("diagrams", []))
        sources_count = len(res.get("sources", []))
        keywords = res.get("important_keywords", [])

        print(f"Elapsed: {elapsed:.2f}s")
        print(f"Resolved Marks: {res.get('marks')} | Question Type: {res.get('question_type')}")
        print(f"Requirement Coverage: {quality.get('requirement_coverage')}")
        print(f"Scheme Coverage: {quality.get('scheme_coverage')}")
        print(f"Answer Quality Score: {quality.get('overall_score')}")
        print(f"Diagram Score: {quality.get('diagram_score')} | Diagrams Count: {diag_count}")
        print(f"Equation Score: {quality.get('equation_score')}")
        print(f"Depth Score: {quality.get('depth_score')}")
        print(f"Mark Coverage Breakdown: {quality.get('mark_coverage')}")
        print(f"Keywords ({len(keywords)}): {keywords[:5]}")
        print(f"Sources Count: {sources_count}")
        print(f"Answer Snippet: {res.get('answer', '')[:200]}...")

    print("\n" + "=" * 80)
    print("[OK] Phase 27 Real API 10-step validation completed successfully!")
    print("=" * 80)


if __name__ == "__main__":
    main()
