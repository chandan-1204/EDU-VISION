"""
scripts/test_phase22_real_api.py
---------------------------------

Real end-to-end API validation script for Phase 22 — VTU Exam Prediction & Question Priority Intelligence.

Tests real documents:
- BAI151A-module-5-textbook.pdf
- SCH_BCS501.pdf

Queries tested:
1. "What is morphological erosion?"
2. "Explain erosion and dilation with suitable diagrams."
3. "Differentiate between erosion and dilation."
4. "Which Module 5 topics should I study first?"
5. "Which previous questions are most important?"
6. "Which topics have strong Scheme of Evaluation evidence?"
"""

import sys
import time
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ai.loader import load_pdf
from app.ai.splitter import DocumentSplitter
from app.ai.vector_store import VectorStore
from app.ai.embedder import Embedder
from app.ai.scheme_retriever import SchemeRetriever, analyze_scheme_chunks
from app.ai.rag_pipeline import RAGPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    print("=" * 75)
    print("  EDU-VISION — PHASE 22 REAL API TEST (VTU EXAM PREDICTION INTELLIGENCE)")
    print("=" * 75)

    pipeline = RAGPipeline()

    test_queries = [
        ("1. Basic Definition Query", "What is morphological erosion?", 5),
        ("2. Detailed Diagram Query", "Explain erosion and dilation with suitable diagrams.", 10),
        ("3. Comparison Query", "Differentiate between erosion and dilation.", 6),
        ("4. Module Priority Study Query", "Which Module 5 topics should I study first?", 10),
        ("5. Previous Question Importance", "Which previous questions are most important?", 10),
        ("6. Scheme Evidence Query", "Which topics have strong Scheme of Evaluation evidence?", 10),
    ]

    for label, q_text, marks in test_queries:
        print("\n" + "-" * 75)
        print(f"TEST: {label}")
        print(f"Question: '{q_text}' (Marks: {marks})")
        print("-" * 75)

        start_time = time.time()
        res = pipeline.ask_vtu(question=q_text, marks=marks)
        elapsed = time.time() - start_time

        print(f"Response Time: {elapsed:.2f}s")
        print(f"Resolved Subject: {res.get('subject')}")
        print(f"Resolved Module: {res.get('module')}")
        print(f"Question Type: {res.get('question_type')}")
        print(f"Sources Count: {len(res.get('sources', []))}")
        print(f"Diagrams Retrieved: {len(res.get('diagrams', []))}")

        pred = res.get("exam_prediction", {})
        print(f"\nEXAM PREDICTION METRICS:")
        print(f"  Priority: {pred.get('priority')}")
        print(f"  Priority Score: {pred.get('priority_score')}")
        print(f"  Confidence: {pred.get('confidence')}")
        print(f"  Recommended Marks: {pred.get('recommended_marks')}")
        print(f"  Evidence Summary: {pred.get('evidence')}")
        print(f"  Reasons: {pred.get('reasons')}")

        intel = res.get("study_intelligence", {})
        print(f"\nSTUDY INTELLIGENCE EXTENSIONS:")
        print(f"  Priority Topics: {intel.get('priority_topics')}")
        print(f"  High Priority Questions: {intel.get('high_priority_questions')}")
        print(f"  Recommended Preparation Order: {intel.get('recommended_preparation_order')}")
        print(f"  Scheme Available: {intel.get('scheme_available')}")
        print(f"  Scheme Coverage: {intel.get('scheme_coverage')}")

    print("\n" + "=" * 75)
    print("[OK] Phase 22 Real API test script executed successfully!")
    print("=" * 75)


if __name__ == "__main__":
    main()
