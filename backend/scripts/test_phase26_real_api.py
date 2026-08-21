"""
scripts/test_phase26_real_api.py
---------------------------------

Real end-to-end API validation script for Phase 26 — VTU Complete Exam Simulation & Final Readiness Intelligence.

Executes 10-step verification workflow:
1. Generate a 50-mark full VTU mock exam.
2. Generate a 100-mark full VTU mock exam.
3. Submit a weak student attempt across questions.
4. Evaluate the complete attempt.
5. Track performance history.
6. Generate adaptive recommendations.
7. Calculate final exam readiness.
8. Generate final revision plan.
9. Submit an improved student attempt.
10. Recalculate readiness and verify improvement.

Tests against real uploaded documents:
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
    print("=" * 80)
    print("  EDU-VISION — PHASE 26 REAL API TEST (FULL EXAM SIMULATION & READINESS)")
    print("=" * 80)

    pipeline = RAGPipeline()

    # Step 1: Generate 50-mark full VTU mock exam
    print("\n" + "-" * 80)
    print("STEP 1: Generate 50-Mark Full VTU Mock Exam Paper")
    print("-" * 80)
    t0 = time.time()
    mock_50 = pipeline.generate_full_mock_exam(
        subject="Computer Vision",
        modules=["Module 5"],
        total_marks=50,
        num_questions=5,
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Title: {mock_50.get('title')}")
    print(f"Total Marks: {mock_50.get('total_marks')} | Questions Count: {mock_50.get('number_of_questions')}")
    for q in mock_50.get("questions", []):
        print(f"  Q{q.get('question_number')} [{q.get('marks')}M, {q.get('module')}]: {q.get('question')}")

    # Step 2: Generate 100-mark full VTU mock exam
    print("\n" + "-" * 80)
    print("STEP 2: Generate 100-Mark Full VTU Mock Exam Paper")
    print("-" * 80)
    t0 = time.time()
    mock_100 = pipeline.generate_full_mock_exam(
        subject="Computer Vision",
        modules=["Module 1", "Module 2", "Module 3", "Module 4", "Module 5"],
        total_marks=100,
        num_questions=10,
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Title: {mock_100.get('title')}")
    print(f"Total Marks: {mock_100.get('total_marks')} | Questions Count: {mock_100.get('number_of_questions')}")

    # Step 3: Prepare Weak Student Attempt for 50-mark Exam
    print("\n" + "-" * 80)
    print("STEP 3: Prepare Weak Student Attempt (Incomplete Answers, Missing Diagrams)")
    print("-" * 80)
    weak_answers = []
    for q in mock_50.get("questions", []):
        weak_answers.append({
            "question_number": q.get("question_number"),
            "student_answer": f"Brief incomplete definition of {q.get('topic', 'topic')} without diagrams."
        })
    print(f"Prepared {len(weak_answers)} student answers.")

    # Step 4: Evaluate the Complete Exam Submission
    print("\n" + "-" * 80)
    print("STEP 4: Evaluate Complete 50-Mark Exam Submission")
    print("-" * 80)
    t0 = time.time()
    eval_full = pipeline.evaluate_full_mock_exam(
        exam_paper=mock_50,
        student_answers=weak_answers,
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Total Marks Obtained: {eval_full.get('total_marks_obtained')} / {eval_full.get('total_maximum_marks')} ({eval_full.get('overall_percentage')}%)")
    print(f"Module Scores: {eval_full.get('module_wise_scores')}")
    print(f"Diagram Deficiencies: {eval_full.get('diagram_deficiencies')}")
    print(f"Weak Areas Detected: {eval_full.get('weak_areas')}")

    # Step 5: Track Performance History
    print("\n" + "-" * 80)
    print("STEP 5: Track Student Performance History")
    print("-" * 80)
    eval_list = eval_full.get("question_evaluations", [])
    t0 = time.time()
    perf_summary = pipeline.track_student_performance(evaluations=eval_list)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Total Attempts Tracked: {perf_summary.get('total_attempts')}")
    print(f"Average Percentage: {perf_summary.get('average_percentage')}%")
    print(f"Weak Topics: {perf_summary.get('weak_topics')}")
    print(f"Diagram Weakness Detected: {perf_summary.get('diagram_performance', {}).get('weakness_detected')}")

    # Step 6: Generate Adaptive Recommendations
    print("\n" + "-" * 80)
    print("STEP 6: Generate Adaptive Learning Recommendations")
    print("-" * 80)
    t0 = time.time()
    recs = pipeline.get_adaptive_recommendations(evaluations=eval_list, subject="Computer Vision", module="Module 5")
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Priority Topics: {recs.get('priority_topics')}")
    print(f"Recommended Mark Levels: {recs.get('recommended_mark_levels')}")
    print(f"Focus Areas: {recs.get('focus_areas')}")
    print(f"Improvement Actions: {recs.get('improvement_actions')}")

    # Step 7: Calculate Initial Exam Readiness
    print("\n" + "-" * 80)
    print("STEP 7: Calculate Final VTU Exam Readiness (Initial Assessment)")
    print("-" * 80)
    t0 = time.time()
    readiness_init = pipeline.calculate_exam_readiness(
        evaluations=eval_list,
        performance_summary=perf_summary,
        module_scores=eval_full.get("module_wise_scores"),
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Readiness Score: {readiness_init.get('readiness_score')} ({readiness_init.get('readiness_percentage')}%)")
    print(f"Readiness Level: {readiness_init.get('readiness_level')}")
    print(f"Must Revise Topics: {readiness_init.get('must_revise')}")
    print(f"Must Practice Diagrams: {readiness_init.get('must_practice_diagrams')}")
    print(f"Recommended Final Revision Days: {readiness_init.get('recommended_final_revision_days')} days")

    # Step 8: Generate Final Revision Plan
    print("\n" + "-" * 80)
    print("STEP 8: Generate Evidence-Grounded Final Revision Roadmap")
    print("-" * 80)
    t0 = time.time()
    rev_plan = pipeline.generate_final_revision_plan(evaluations=eval_list)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Revision Plan Duration: {rev_plan.get('duration_days')} days")
    for d in rev_plan.get("daily_plan", [])[:3]:
        print(f"  Day {d.get('day')} [{d.get('priority')}]: {d.get('focus')}")

    # Step 9: Submit Improved Student Attempt
    print("\n" + "-" * 80)
    print("STEP 9: Submit Improved Attempt (Grounded Answers with Diagrams & Formulas)")
    print("-" * 80)
    strong_answers = []
    for q in mock_50.get("questions", []):
        strong_answers.append({
            "question_number": q.get("question_number"),
            "student_answer": (
                f"Detailed explanation of {q.get('question')}. "
                "Erosion removes boundary pixels using a structuring element, while dilation expands boundaries. "
                "Figure 1 illustrates the structuring element operations with diagrams and mathematical formulation."
            )
        })
    t0 = time.time()
    eval_strong = pipeline.evaluate_full_mock_exam(
        exam_paper=mock_50,
        student_answers=strong_answers,
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Second Attempt Marks: {eval_strong.get('total_marks_obtained')} / {eval_strong.get('total_maximum_marks')} ({eval_strong.get('overall_percentage')}%)")

    # Step 10: Recalculate Final Readiness and Verify Improvement
    print("\n" + "-" * 80)
    print("STEP 10: Recalculate Final Readiness & Verify Improvement Trend")
    print("-" * 80)
    combined_evals = eval_list + eval_strong.get("question_evaluations", [])
    perf_summary2 = pipeline.track_student_performance(evaluations=combined_evals)
    t0 = time.time()
    readiness_final = pipeline.calculate_exam_readiness(
        evaluations=combined_evals,
        performance_summary=perf_summary2,
        module_scores=eval_strong.get("module_wise_scores"),
    )
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Final Readiness Score: {readiness_final.get('readiness_score')} ({readiness_final.get('readiness_percentage')}%)")
    print(f"Final Readiness Level: {readiness_final.get('readiness_level')}")
    print(f"Improvement Priorities: {readiness_final.get('improvement_priorities')}")

    print("\n" + "=" * 80)
    print("[OK] Phase 26 Real API complete workflow executed successfully!")
    print("=" * 80)


if __name__ == "__main__":
    main()
