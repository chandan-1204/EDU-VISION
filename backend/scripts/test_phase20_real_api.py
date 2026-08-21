"""
scripts/test_phase20_real_api.py
---------------------------------

Phase 20 — Real API Evaluation Script for VTU Previous Question Paper Intelligence.

Evaluates RAG Pipeline with previous question paper intelligence using:
  - BAI151A-module-5-textbook.pdf (Document ID: 6817563a-a02f-462f-8b06-f479e735403e)
  - System textbook fallback
  - Simulated question paper chunks / documents if loaded
"""

import sys
import time
from pathlib import Path
from uuid import UUID

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.database.database import SessionLocal
from app.ai.rag_pipeline import RAGPipeline
from app.ai.previous_question_retriever import PreviousQuestionRetriever, is_question_paper_document


DOC_ID = UUID("6817563a-a02f-462f-8b06-f479e735403e")
USER_ID = UUID("9956741e-4411-4820-b02c-a88116b0f0c7")

TEST_CASES = [
    {
        "label": "TEST A: User Query Asking for Previous Questions (Module 5)",
        "question": "Give previous VTU questions from Module 5.",
        "marks": 10,
        "doc_id": DOC_ID,
        "expect_prev_fields": True,
    },
    {
        "label": "TEST B: User Query Asking if Topic Appeared in Exams",
        "question": "Has erosion and dilation appeared in previous VTU exams?",
        "marks": 10,
        "doc_id": DOC_ID,
        "expect_prev_fields": True,
    },
    {
        "label": "TEST C: Standard 10-Mark Question with Previous Evidence Check",
        "question": "Explain erosion and dilation, describe the role of the structuring element, and explain their use in binary image processing with suitable diagrams.",
        "marks": 10,
        "doc_id": DOC_ID,
        "expect_prev_fields": True,
    },
    {
        "label": "TEST D: System Textbook Fallback (No Document ID)",
        "question": "Explain morphological erosion and dilation in detail.",
        "marks": 10,
        "doc_id": None,
        "expect_prev_fields": True,
    },
]


def run_eval():
    db = SessionLocal()
    pipeline = RAGPipeline()
    pq_retriever = PreviousQuestionRetriever()

    print("=" * 80)
    print("PHASE 20 — REAL API EVALUATION: VTU PREVIOUS QUESTION PAPER INTELLIGENCE")
    print(f"Document ID: {DOC_ID}")
    print("=" * 80)

    # First test document detection helper on sample filenames
    print("\n--- 1. Document Detection Helper Verification ---")
    sample_files = [
        ("VTU-question-paper-2024.pdf", True),
        ("previous_question_module5.pdf", True),
        ("BAI151A-module-5-textbook.pdf", False),
        ("lecture_notes_cv.pdf", False),
    ]
    for fname, expected in sample_files:
        detected = is_question_paper_document(fname)
        status = "PASSED" if detected == expected else "FAILED"
        print(f"  [{status}] Filename: '{fname}' -> Detected Question Paper: {detected} (Expected: {expected})")

    # Second test previous question retriever directly
    print("\n--- 2. Direct Previous Question Retriever Query ---")
    try:
        chunks = pq_retriever.retrieve(
            query="erosion and dilation previous questions",
            topic="Morphological Operations",
            user_id=USER_ID,
            db=db,
            top_k=5,
        )
        print(f"  Retrieved {len(chunks)} previous question paper chunk(s) directly.")
    except Exception as exc:
        print(f"  Retriever call warning: {exc}")

    # Evaluate all test cases via full RAG pipeline
    print("\n--- 3. Full RAG Pipeline Evaluation ---")
    for tc in TEST_CASES:
        print(f"\n--- {tc['label']} ---")
        print(f"Q: {tc['question']}")

        t0 = time.time()
        res = pipeline.ask_vtu(
            question=tc["question"],
            marks=tc["marks"],
            document_id=tc["doc_id"],
            user_id=USER_ID,
            db=db,
        )
        t1 = time.time()

        answer = res.get("answer", "")
        intel = res.get("study_intelligence", {})

        print(f"Time Taken: {t1 - t0:.2f}s")
        print(f"Question Type: {res.get('question_type')}")
        print(f"Subject: {res.get('subject')} | Module: {res.get('module')}")
        print(f"Diagrams Retrieved: {len(res.get('diagrams', []))}")

        print("\nStudy Intelligence (Phase 20 Fields):")
        print(f"  - Previous Question Count: {intel.get('previous_question_count')}")
        print(f"  - Similar Previous Questions: {intel.get('similar_previous_questions')}")
        print(f"  - Frequently Asked Topics: {intel.get('frequently_asked_topics')}")
        print(f"  - Frequently Asked Marks: {intel.get('frequently_asked_marks')}")
        print(f"  - Previous Exam Years: {intel.get('previous_exam_years')}")
        print(f"  - Covered Topics: {intel.get('covered_topics')}")
        print(f"  - Difficulty: {intel.get('difficulty')}")
        print(f"  - Recommended Mark Level: {intel.get('recommended_mark_level')}")

        print(f"\nAnswer Snippet (First 250 chars):\n{answer[:250]}...")
        print("-" * 80)

    db.close()
    print("\n[SUCCESS] Phase 20 Real API Evaluation Complete.")


if __name__ == "__main__":
    run_eval()
