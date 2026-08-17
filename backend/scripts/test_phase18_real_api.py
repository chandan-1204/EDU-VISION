"""
scripts/test_phase18_real_api.py
---------------------------------

Real API testing script for Phase 18 VTU RAG system.
Queries BAI151A-module-5-textbook.pdf (document_id: 6817563a-a02f-462f-8b06-f479e735403e).
"""

import sys
import time
from pathlib import Path

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from app.database.database import SessionLocal
from app.ai.rag_pipeline import RAGPipeline

DOC_ID = "6817563a-a02f-462f-8b06-f479e735403e"

TEST_QUESTIONS = [
    {
        "num": 1,
        "question": "Explain morphological erosion and dilation in detail.",
        "marks": 10,
    },
    {
        "num": 2,
        "question": "Explain erosion and dilation, describe the role of the structuring element, and discuss how erosion and dilation are used in binary image processing with suitable diagrams.",
        "marks": 10,
    },
    {
        "num": 3,
        "question": "Differentiate between erosion and dilation and explain their applications.",
        "marks": 7,
    },
    {
        "num": 4,
        "question": "Explain the working of morphological erosion with a suitable diagram.",
        "marks": 6,
    },
    {
        "num": 5,
        "question": "What is morphological erosion?",
        "marks": 5,
    },
    {
        "num": 6,
        "question": "Explain erosion, dilation, structuring element, comparison, and applications with suitable diagrams.",
        "marks": 10,
    },
]


def run_real_api_tests() -> None:
    db = SessionLocal()
    pipeline = RAGPipeline()

    print("=" * 80)
    print("PHASE 18 — REAL API EVALUATION & QUALITY TEST RUN")
    print(f"Document ID: {DOC_ID}")
    print("=" * 80)

    try:
        for item in TEST_QUESTIONS:
            print(f"\n--- QUESTION {item['num']} ({item['marks']} MARKS) ---")
            print(f"Q: {item['question']}")

            t0 = time.time()
            res = pipeline.ask_vtu(
                question=item["question"],
                marks=item["marks"],
                document_id=DOC_ID,
                user_id="9956741e-4411-4820-b02c-a88116b0f0c7",
                db=db,
            )
            elapsed = time.time() - t0

            print(f"Time Taken: {elapsed:.2f}s")
            print(f"Question Type: {res.get('question_type')}")
            print(f"Subject: {res.get('subject')} | Module: {res.get('module')}")
            print(f"Keywords: {res.get('important_keywords')}")

            diagrams = res.get("diagrams", [])
            print(f"Retrieved Diagrams ({len(diagrams)}):")
            for d in diagrams:
                print(f"  - Fig / ID: {d.get('diagram_id')} | Topic: {d.get('topic')} | File: {d.get('source_filename')} | Rel: {d.get('relevance_score')}")

            study_intel = res.get("study_intelligence", {})
            print("Study Intelligence:")
            print(f"  - Requirement Coverage: {study_intel.get('requirement_coverage')}")
            print(f"  - Missing Requirements: {study_intel.get('missing_requirements')}")
            print(f"  - Quality Score: {study_intel.get('quality_score')}")
            print(f"  - Covered Topics: {study_intel.get('covered_topics')}")

            print("\nAnswer Snippet (First 400 chars):")
            ans = res.get("answer", "")
            print(ans[:400] + ("..." if len(ans) > 400 else ""))
            print("-" * 80)

    finally:
        db.close()


if __name__ == "__main__":
    run_real_api_tests()
