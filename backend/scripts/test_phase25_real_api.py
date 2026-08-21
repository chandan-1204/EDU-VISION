"""
scripts/test_phase25_real_api.py
---------------------------------

Real end-to-end API validation script for Phase 25 — Student Performance Tracking & Adaptive Learning Intelligence.

Demonstrates closed-loop workflow:
Phase 24 Mock Exam
→ Student Answer
→ VTU Evaluation
→ Performance Tracking
→ Weak Topic Detection
→ Adaptive Recommendations
→ Personalized Study Plan
→ Next Adaptive Mock Exam

Tests real documents:
- BAI151A-module-5-textbook.pdf
- SCH_BCS501.pdf
"""

import sys
import time
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ai.rag_pipeline import RAGPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    print("=" * 75)
    print("  EDU-VISION — PHASE 25 REAL API TEST (PERFORMANCE & ADAPTIVE LEARNING)")
    print("=" * 75)

    pipeline = RAGPipeline()

    # Step 1: Initial Mock Exam Generation
    print("\n" + "-" * 75)
    print("STEP 1: Generate Initial VTU Mock Question")
    print("-" * 75)
    t0 = time.time()
    mock_init = pipeline.generate_mock_exam(subject="Computer Vision", module="Module 5", num_questions=1, marks_per_question=10)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    q_init = mock_init["questions"][0]
    print(f"Generated Question: {q_init.get('question')} ({q_init.get('marks')} Marks)")

    # Step 2: Student Submits Weak / Partial Answer
    print("\n" + "-" * 75)
    print("STEP 2: Evaluate Student Answer (Weak Attempt Without Diagram)")
    print("-" * 75)
    weak_ans = "Erosion removes pixels on object boundaries."
    t0 = time.time()
    eval1 = pipeline.evaluate_mock_answer(
        question=q_init.get("question"),
        maximum_marks=10,
        student_answer=weak_ans,
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Marks Obtained: {eval1.get('estimated_marks')} / 10 ({eval1.get('score_percentage')}%)")
    print(f"Missing Requirements: {eval1.get('evaluation', {}).get('scheme_points_missing')}")

    # Step 3: Track Performance
    print("\n" + "-" * 75)
    print("STEP 3: Track Student Performance History")
    print("-" * 75)
    history = [eval1]
    t0 = time.time()
    perf_summary = pipeline.track_student_performance(evaluations=history)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Total Attempts: {perf_summary.get('total_attempts')}")
    print(f"Average Percentage: {perf_summary.get('average_percentage')}%")
    print(f"Weak Topics Detected: {perf_summary.get('weak_topics')}")
    print(f"Diagram Weakness Detected: {perf_summary.get('diagram_performance', {}).get('weakness_detected')}")

    # Step 4: Get Adaptive Recommendations
    print("\n" + "-" * 75)
    print("STEP 4: Generate Adaptive Learning Recommendations")
    print("-" * 75)
    t0 = time.time()
    recs = pipeline.get_adaptive_recommendations(evaluations=history, subject="Computer Vision", module="Module 5")
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Priority Topics: {recs.get('priority_topics')}")
    print(f"Recommended Mark Levels: {recs.get('recommended_mark_levels')}")
    print(f"Focus Areas: {recs.get('focus_areas')}")
    print(f"Improvement Actions: {recs.get('improvement_actions')}")

    # Step 5: Generate Adaptive Study Plan Roadmap
    print("\n" + "-" * 75)
    print("STEP 5: Generate Adaptive 5-Day Study Plan Targeting Weak Topics")
    print("-" * 75)
    t0 = time.time()
    study_plan = pipeline.generate_adaptive_study_plan(
        evaluations=history,
        question="Give me an adaptive 5-day study plan",
        duration_days=5,
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Study Plan Duration: {study_plan.get('duration_days')} days")
    if study_plan.get("daily_plan"):
        for d in study_plan["daily_plan"]:
            print(f"  Day {d.get('day')} [{d.get('priority')}]: {d.get('focus')} | Topics: {d.get('topics')}")

    # Step 6: Generate Adaptive Next Mock Exam
    print("\n" + "-" * 75)
    print("STEP 6: Generate Adaptive Next Mock Examination")
    print("-" * 75)
    t0 = time.time()
    mock_adaptive = pipeline.generate_adaptive_mock_exam(
        evaluations=history,
        subject="Computer Vision",
        module="Module 5",
        num_questions=3,
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Difficulty Level: {mock_adaptive.get('difficulty')}")
    for q in mock_adaptive.get("questions", []):
        print(f"  Q{q.get('question_number')} [{q.get('marks')}M, {q.get('priority')}]: {q.get('question')}")

    # Step 7: Second Attempt (Stronger Answer with Diagram)
    print("\n" + "-" * 75)
    print("STEP 7: Second Attempt (Comprehensive Student Answer with Diagram)")
    print("-" * 75)
    strong_ans = (
        "Erosion is a morphological operation that shrinks binary objects by removing boundary pixels based on a structuring element. "
        "Dilation expands binary objects by adding boundary pixels. "
        "Figure 1 illustrates the structuring element sliding over the binary image during erosion and dilation."
    )
    t0 = time.time()
    eval2 = pipeline.evaluate_mock_answer(
        question=q_init.get("question"),
        maximum_marks=10,
        student_answer=strong_ans,
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Second Attempt Marks: {eval2.get('estimated_marks')} / 10 ({eval2.get('score_percentage')}%)")

    # Step 8: Final Performance Tracking Verification (Demonstrating Improvement Trend)
    print("\n" + "-" * 75)
    print("STEP 8: Final Performance History & Trend Analysis")
    print("-" * 75)
    history2 = [eval1, eval2]
    t0 = time.time()
    perf_summary2 = pipeline.track_student_performance(evaluations=history2)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Total Attempts: {perf_summary2.get('total_attempts')}")
    print(f"Overall Average: {perf_summary2.get('average_percentage')}%")
    print(f"Improvement Trend: {perf_summary2.get('improvement_trend').upper()}")

    print("\n" + "=" * 75)
    print("[OK] Phase 25 Real API closed-loop test script executed successfully!")
    print("=" * 75)


if __name__ == "__main__":
    main()
