"""
scripts/test_phase19_real_api.py
---------------------------------

Phase 19 Real API Evaluation Script.
Tests real RAG pipeline with Study Intelligence generation on BAI151A-module-5-textbook.pdf
and system textbook fallback.
"""

import json
import logging
import time
from uuid import UUID
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.database.database import SessionLocal
from app.ai.rag_pipeline import RAGPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("phase19_real_api")

DOC_ID = UUID("6817563a-a02f-462f-8b06-f479e735403e")
USER_ID = UUID("9956741e-4411-4820-b02c-a88116b0f0c7")

TEST_QUESTIONS = [
    {
        "id": "A",
        "question": "What is morphological erosion?",
        "marks": 5,
        "document_id": DOC_ID,
        "description": "5-mark definition question",
    },
    {
        "id": "B",
        "question": "Explain erosion and dilation, describe the role of the structuring element, and explain their use in binary image processing with suitable diagrams.",
        "marks": 10,
        "document_id": DOC_ID,
        "description": "10-mark multi-requirement question with diagrams",
    },
    {
        "id": "C",
        "question": "Differentiate between erosion and dilation and explain their applications.",
        "marks": 7,
        "document_id": DOC_ID,
        "description": "7-mark comparison + applications question",
    },
    {
        "id": "D",
        "question": "Explain morphological erosion and dilation in detail.",
        "marks": 10,
        "document_id": None,  # No document_id -> System textbook fallback
        "description": "System textbook fallback question (no document_id)",
    },
]


def run_phase19_evaluation():
    db = SessionLocal()
    pipeline = RAGPipeline()

    print("=" * 80)
    print("PHASE 19 — REAL API EVALUATION: STUDENT STUDY INTELLIGENCE")
    print(f"Document ID: {DOC_ID}")
    print("=" * 80)

    try:
        for item in TEST_QUESTIONS:
            qid = item["id"]
            q = item["question"]
            m = item["marks"]
            doc_id = item["document_id"]
            desc = item["description"]

            print(f"\n--- TEST {qid} ({m} MARKS, {desc}) ---")
            print(f"Q: {q}")

            start_t = time.time()
            res = pipeline.ask_vtu(
                question=q,
                marks=m,
                document_id=doc_id,
                user_id=USER_ID,
                db=db,
            )
            elapsed = time.time() - start_t

            answer = res.get("answer", "")
            diagrams = res.get("diagrams", [])
            intel = res.get("study_intelligence", {})

            print(f"Time Taken: {elapsed:.2f}s")
            print(f"Question Type: {res.get('question_type')}")
            print(f"Subject: {res.get('subject')} | Module: {res.get('module')}")
            print(f"Diagrams Retrieved ({len(diagrams)}):")
            for d in diagrams:
                print(f"  - {d.get('caption', 'Figure')[:60]} | Page {d.get('page')}")

            print("\nStudy Intelligence:")
            print(f"  - Covered Topics: {intel.get('covered_topics')}")
            print(f"  - Related Topics: {intel.get('related_topics')}")
            print(f"  - Revision Topics: {intel.get('revision_topics')}")
            print(f"  - Recommended Questions: {intel.get('recommended_questions')}")
            print(f"  - Difficulty: {intel.get('difficulty')}")
            print(f"  - Recommended Mark Level: {intel.get('recommended_mark_level')}")
            print(f"  - Requirement Coverage: {intel.get('requirement_coverage')}")
            print(f"  - Quality Score: {intel.get('quality_score')}")

            print(f"\nAnswer Snippet (First 250 chars):\n{answer[:250]}...")
            print("-" * 80)

    finally:
        db.close()


if __name__ == "__main__":
    run_phase19_evaluation()
