"""
scripts/test_phase23_real_api.py
---------------------------------

Real end-to-end API validation script for Phase 23 — VTU Personalized Study Planner & Roadmap Intelligence.

Tests real documents:
- BAI151A-module-5-textbook.pdf
- SCH_BCS501.pdf

Queries tested:
1. "I have 5 days before my VTU Computer Vision exam. What should I study?"
2. "Which Module 5 topics should I study first?"
3. "Give me a 3-day revision plan for Computer Vision."
4. "I am weak in morphological operations. What should I practice?"
5. "Give me a last-day revision plan."
6. "Give me a study plan focused on 10-mark questions."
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
    print("  EDU-VISION — PHASE 23 REAL API TEST (VTU STUDY PLANNER INTELLIGENCE)")
    print("=" * 75)

    pipeline = RAGPipeline()

    test_queries = [
        ("1. 5-Day Exam Study Plan", "I have 5 days before my VTU Computer Vision exam. What should I study?", 10),
        ("2. Module Priority Order", "Which Module 5 topics should I study first?", 10),
        ("3. 3-Day Revision Plan", "Give me a 3-day revision plan for Computer Vision.", 10),
        ("4. Weak Topic Focus", "I am weak in morphological operations. What should I practice?", 10),
        ("5. Last-Day Revision Plan", "Give me a last-day revision plan.", 10),
        ("6. 10-Mark Answer Focused Plan", "Give me a study plan focused on 10-mark questions.", 10),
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

        sp = res.get("study_plan") or res.get("study_intelligence", {}).get("study_plan", {})
        print(f"\nSTUDY PLAN ROADMAP METRICS:")
        print(f"  Duration Days: {sp.get('duration_days')}")
        print(f"  Total Days Planned: {len(sp.get('daily_plan', []))}")
        print(f"  Priority Order: {sp.get('priority_order')}")
        print(f"  Revision Strategy: {sp.get('revision_strategy')}")
        print(f"  Scheme Guidance Available: {sp.get('scheme_guidance', {}).get('available')}")
        print(f"  Diagram Practice Count: {len(sp.get('diagram_practice', []))}")
        print(f"  Previous Question Practice: {sp.get('previous_question_practice')}")

        if sp.get("daily_plan"):
            print("\n  DAILY BREAKDOWN:")
            for d in sp["daily_plan"]:
                print(f"    Day {d.get('day')} [{d.get('priority')}]: {d.get('focus')} | Topics: {d.get('topics')}")

    print("\n" + "=" * 75)
    print("[OK] Phase 23 Real API test script executed successfully!")
    print("=" * 75)


if __name__ == "__main__":
    main()
