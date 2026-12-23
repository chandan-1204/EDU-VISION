import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import {
  getPerformanceProfile,
  getLearnerProfile,
  getLearningGaps,
  getPersonalizedRecommendations,
  getTeacherStudentDetail,
  getTeacherDashboardSummary,
  getAdminAcademicOverview,
  type StudentPerformanceProfile,
  type LearnerProfile,
  type StudentLearningGapsResponse,
  type StudentRecommendationsResponse,
  type TeacherStudentDetailResponse,
  type TeacherDashboardSummaryResponse,
  type AdminAcademicOverview,
} from '../services/api'
import { loadEvaluations } from '../services/evalStore'

type NavFn = (p: string) => void

export default function PerformancePage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const { studentId } = useParams<{ studentId?: string }>()
  const role = user?.role || 'student'

  const [studentProfile, setStudentProfile] = useState<StudentPerformanceProfile | null>(null)
  const [learnerProfile, setLearnerProfile] = useState<LearnerProfile | null>(null)
  const [learningGaps, setLearningGaps] = useState<StudentLearningGapsResponse | null>(null)
  const [recommendations, setRecommendations] = useState<StudentRecommendationsResponse | null>(null)
  const [teacherStudentDetail, setTeacherStudentDetail] = useState<TeacherStudentDetailResponse | null>(null)
  const [teacherSummary, setTeacherSummary] = useState<TeacherDashboardSummaryResponse | null>(null)
  const [adminOverview, setAdminOverview] = useState<AdminAcademicOverview | null>(null)
  const [detailError, setDetailError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    let active = true
    setDetailError(null)
    if (role === 'student') {
      setLoading(true)
      Promise.allSettled([
        getPerformanceProfile(),
        getLearnerProfile(),
        getLearningGaps(),
        getPersonalizedRecommendations(),
      ])
        .then(([perfRes, lrnRes, gapRes, recRes]) => {
          if (!active) return
          if (perfRes.status === 'fulfilled') setStudentProfile(perfRes.value)
          if (lrnRes.status === 'fulfilled') setLearnerProfile(lrnRes.value)
          if (gapRes.status === 'fulfilled') setLearningGaps(gapRes.value)
          if (recRes.status === 'fulfilled') setRecommendations(recRes.value)
        })
        .finally(() => { if (active) setLoading(false) })
    } else if (studentId) {
      setLoading(true)
      getTeacherStudentDetail(studentId)
        .then(detail => { if (active) setTeacherStudentDetail(detail) })
        .catch(err => {
          if (!active) return
          setTeacherStudentDetail(null)
          setDetailError(err instanceof Error && err.message === '__403__'
            ? 'You are not authorized to view this student report.'
            : 'Unable to load the requested student report.')
        })
        .finally(() => { if (active) setLoading(false) })
    } else if (role === 'teacher') {
      setLoading(true)
      getTeacherDashboardSummary()
        .then(sum => { if (active) setTeacherSummary(sum) })
        .catch(() => { if (active) setTeacherSummary(null) })
        .finally(() => { if (active) setLoading(false) })
    } else {
      setLoading(true)
      getAdminAcademicOverview()
        .then(ov => { if (active) setAdminOverview(ov) })
        .catch(() => { if (active) setAdminOverview(null) })
        .finally(() => { if (active) setLoading(false) })
    }
    return () => { active = false }
  }, [role, studentId])

  // Check if evaluation data exists on server or in active local store
  const localEvals = loadEvaluations()
  const hasServerAttempts = (studentProfile?.total_attempts ?? 0) > 0 || (studentProfile?.total_questions_attempted ?? 0) > 0
  const hasEvaluations = hasServerAttempts || localEvals.length > 0

  // Derived metrics with fallback to local store if server hasn't aggregated yet
  const overallScore = studentProfile?.overall_performance_score ?? studentProfile?.average_mock_score ?? (
    localEvals.length > 0
      ? (localEvals.reduce((s, e) => s + (e.estimated_marks || 0), 0) / Math.max(1, localEvals.reduce((s, e) => s + (e.maximum_marks || 10), 0))) * 100
      : null
  )

  const recentScore = studentProfile?.recent_performance_score ?? (
    localEvals.length > 0 ? (localEvals[0]?.score_percentage ?? overallScore) : null
  )

  const attemptsCount = studentProfile?.total_attempts || localEvals.length || 0

  return (
    <AppShell active="performance" onNav={onNav} title="Academic Performance Intelligence">
      <div style={{ position: 'relative' }}>

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 1. STUDENT VIEW: Personalized USN & Curriculum Performance Profile */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {role === 'student' && (
          <div>
            {/* Student Identity Banner */}
            <div style={{
              background: 'linear-gradient(135deg,#0f172a 0%,#1e1b4b 50%,#0c4a6e 100%)',
              borderRadius: 20, padding: '24px 28px', color: '#fff', marginBottom: 22,
              display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 16,
              boxShadow: '0 8px 30px rgba(15,23,42,.25)',
            }}>
              <div>
                <div style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 9999, background: 'rgba(6,182,212,.2)', border: '1px solid rgba(6,182,212,.4)', fontSize: 11, fontWeight: 700, letterSpacing: '0.8px', color: '#38bdf8', textTransform: 'uppercase', marginBottom: 8 }}>
                  VTU Enrolled Student Identity
                </div>
                <h2 style={{ fontSize: 24, fontWeight: 800, margin: 0, letterSpacing: '-0.4px' }}>
                  {user?.full_name || 'Enrolled Student'}
                </h2>
                <div style={{ display: 'flex', gap: 16, marginTop: 8, fontSize: 13, color: '#94a3b8' }}>
                  <span>USN: <strong style={{ color: '#f1f5f9' }}>{user?.usn || 'Not assigned'}</strong></span>
                  <span>Branch: <strong style={{ color: '#f1f5f9' }}>{user?.branch || 'Computer Science & Engineering'}</strong></span>
                  <span>Semester: <strong style={{ color: '#f1f5f9' }}>{user?.semester || '—'}{user?.section ? ` (${user.section})` : ''}</strong></span>
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: 11, color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>Affiliated Institution</div>
                <div style={{ fontSize: 14, fontWeight: 700, color: '#38bdf8', marginTop: 2 }}>{user?.college_name || 'Affiliated Institution'}</div>
                <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>{user?.college_code ? `College Code: ${user.college_code} • ` : ''}VTU Scheme 2022</div>
              </div>
            </div>

            {/* Profile State Check */}
            {loading ? (
              <div style={{ padding: '60px 20px', textAlign: 'center', background: '#fff', borderRadius: 20, border: '1px solid #e2e8f0', boxShadow: '0 4px 16px rgba(0,0,0,.04)' }}>
                <div style={{ fontSize: 28, marginBottom: 10 }}>⚡</div>
                <div style={{ fontSize: 15, fontWeight: 700, color: '#0f172a' }}>Analyzing Academic Performance Data...</div>
                <div style={{ fontSize: 13, color: '#64748b', marginTop: 4 }}>Calculating diagnostic curves, topic mastery, and exam improvement recommendations.</div>
              </div>
            ) : hasEvaluations ? (
              <div>
                {/* ── Key Performance Metrics Grid ── */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 22 }}>
                  <div style={{ background: '#fff', borderRadius: 18, padding: '20px', border: '1px solid #e2e8f0', boxShadow: '0 4px 16px rgba(0,0,0,.04)' }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', marginBottom: 8 }}>Overall Performance Score</div>
                    <div style={{ fontSize: 34, fontWeight: 800, color: (overallScore ?? 0) >= 60 ? '#16a34a' : (overallScore ?? 0) >= 40 ? '#f59e0b' : '#ef4444' }}>
                      {overallScore !== null ? `${overallScore.toFixed(1)}%` : '—'}
                    </div>
                    <div style={{ fontSize: 11.5, color: '#475569', marginTop: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
                      <span style={{ padding: '2px 6px', borderRadius: 6, background: '#f1f5f9', fontWeight: 600 }}>
                        {studentProfile?.improvement_trend === 'improving' ? '📈 Improving' : studentProfile?.improvement_trend === 'declining' ? '📉 Needs Focus' : '📊 Baseline Set'}
                      </span>
                    </div>
                  </div>

                  <div style={{ background: '#fff', borderRadius: 18, padding: '20px', border: '1px solid #e2e8f0', boxShadow: '0 4px 16px rgba(0,0,0,.04)' }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', marginBottom: 8 }}>Recent Assessment Score</div>
                    <div style={{ fontSize: 34, fontWeight: 800, color: '#2563eb' }}>
                      {recentScore !== null ? `${recentScore.toFixed(1)}%` : '—'}
                    </div>
                    <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 6 }}>
                      Evaluated attempts: <strong>{attemptsCount} questions</strong>
                    </div>
                  </div>

                  <div style={{ background: '#fff', borderRadius: 18, padding: '20px', border: '1px solid #e2e8f0', boxShadow: '0 4px 16px rgba(0,0,0,.04)' }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', marginBottom: 8 }}>Learner Diagnostic Status</div>
                    <div style={{ fontSize: 20, fontWeight: 800, color: '#7c3aed', marginTop: 8, lineHeight: 1.3 }}>
                      {learnerProfile?.display_label || (attemptsCount > 0 ? 'Diagnostic In Progress' : 'Initial Phase')}
                    </div>
                    <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 6 }}>
                      Confidence: <strong>{learnerProfile?.confidence || 'Insufficient Data'}</strong>
                    </div>
                  </div>

                  <div style={{ background: '#fff', borderRadius: 18, padding: '20px', border: '1px solid #e2e8f0', boxShadow: '0 4px 16px rgba(0,0,0,.04)' }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', marginBottom: 8 }}>Scheme Alignment</div>
                    <div style={{ fontSize: 20, fontWeight: 800, color: '#059669', marginTop: 8 }}>
                      VTU 2022 Scheme
                    </div>
                    <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 6 }}>
                      Evaluated attempts: <strong>{attemptsCount}</strong>
                    </div>
                  </div>
                </div>

                {/* ── Section: How to Improve for VTU Exams ── */}
                <div style={{
                  background: 'linear-gradient(135deg,rgba(99,102,241,.04),rgba(6,182,212,.04))',
                  borderRadius: 20, border: '1.5px solid rgba(99,102,241,.2)',
                  padding: '24px 26px', marginBottom: 24, boxShadow: '0 4px 20px rgba(99,102,241,.06)'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12, marginBottom: 18 }}>
                    <div>
                      <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '3px 10px', borderRadius: 999, background: 'rgba(99,102,241,.12)', color: '#4f46e5', fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '.5px' }}>
                        🎯 Targeted Action Plan
                      </div>
                      <h3 style={{ fontSize: 19, fontWeight: 800, color: '#0f172a', margin: '6px 0 2px' }}>
                        How to Improve Your Scores for Upcoming VTU Exams
                      </h3>
                      <p style={{ fontSize: 13, color: '#64748b', margin: 0 }}>
                        Data-grounded exam preparation techniques and personalized AI recommendations based on your evaluated answer sheets.
                      </p>
                    </div>

                    <div style={{ display: 'flex', gap: 10 }}>
                      <button
                        onClick={() => onNav('testgen')}
                        style={{
                          padding: '9px 18px', borderRadius: 10, border: 'none',
                          background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff',
                          fontSize: 12.5, fontWeight: 700, cursor: 'pointer',
                          boxShadow: '0 3px 12px rgba(99,102,241,.25)',
                        }}
                      >
                        Practice Next Test &rarr;
                      </button>
                      <button
                        onClick={() => onNav('chatbot')}
                        style={{
                          padding: '9px 16px', borderRadius: 10, border: '1px solid #cbd5e1',
                          background: '#fff', color: '#334155', fontSize: 12.5, fontWeight: 600, cursor: 'pointer',
                        }}
                      >
                        Ask AI Companion
                      </button>
                    </div>
                  </div>

                  {/* 1. Personalized Recommendations Cards */}
                  {recommendations && recommendations.recommendations && recommendations.recommendations.length > 0 && (
                    <div style={{ marginBottom: 22 }}>
                      <div style={{ fontSize: 12.5, fontWeight: 700, color: '#4338ca', marginBottom: 12, textTransform: 'uppercase', letterSpacing: '.4px' }}>
                        📌 AI Diagnostic Priorities (Tailored to Your Mistakes)
                      </div>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 14 }}>
                        {recommendations.recommendations.slice(0, 4).map((rec, idx) => (
                          <div key={rec.id || idx} style={{
                            background: '#fff', borderRadius: 14, padding: '16px 18px',
                            border: '1px solid rgba(226,232,240,.9)', boxShadow: '0 2px 10px rgba(0,0,0,.03)',
                            display: 'flex', flexDirection: 'column', justifyContent: 'space-between',
                          }}>
                            <div>
                              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                                <span style={{
                                  fontSize: 10.5, fontWeight: 700, padding: '2px 8px', borderRadius: 999,
                                  background: idx === 0 ? '#fee2e2' : '#e0e7ff',
                                  color: idx === 0 ? '#b91c1c' : '#4338ca',
                                  textTransform: 'uppercase',
                                }}>
                                  Priority #{rec.priority || idx + 1} &bull; {rec.difficulty || 'FOUNDATIONAL'}
                                </span>
                                <span style={{ fontSize: 11, color: '#94a3b8' }}>{rec.estimated_effort || '30 mins'}</span>
                              </div>
                              <h4 style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', margin: '0 0 6px', lineHeight: 1.4 }}>
                                {rec.title}
                              </h4>
                              <p style={{ fontSize: 12.5, color: '#475569', margin: '0 0 10px', lineHeight: 1.55 }}>
                                {rec.reason}
                              </p>
                              {rec.expected_outcome && (
                                <div style={{ fontSize: 11.5, color: '#047857', background: '#ecfdf5', padding: '6px 10px', borderRadius: 8, marginBottom: 10, fontWeight: 500 }}>
                                  ✓ Goal: {rec.expected_outcome}
                                </div>
                              )}
                            </div>
                            <div style={{ display: 'flex', gap: 8, marginTop: 6 }}>
                              <button
                                onClick={() => onNav('chatbot')}
                                style={{
                                  flex: 1, padding: '7px 12px', borderRadius: 8, border: '1px solid #e0e7ff',
                                  background: '#eef2ff', color: '#4f46e5', fontSize: 11.5, fontWeight: 600, cursor: 'pointer',
                                }}
                              >
                                Study Topic in Chatbot
                              </button>
                              <button
                                onClick={() => onNav('testgen')}
                                style={{
                                  padding: '7px 12px', borderRadius: 8, border: '1px solid #e2e8f0',
                                  background: '#f8fafc', color: '#334155', fontSize: 11.5, fontWeight: 600, cursor: 'pointer',
                                }}
                              >
                                Practice
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* 2. Core VTU Engineering Exam-Scoring Strategies */}
                  <div>
                    <div style={{ fontSize: 12.5, fontWeight: 700, color: '#0f172a', marginBottom: 12, textTransform: 'uppercase', letterSpacing: '.4px' }}>
                      💡 4 Golden Exam Strategies for Scoring High in VTU Evaluations
                    </div>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 14 }}>
                      <div style={{ background: '#fff', borderRadius: 14, padding: '16px', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 22, marginBottom: 8 }}>📝</div>
                        <div style={{ fontSize: 13.5, fontWeight: 700, color: '#0f172a', marginBottom: 4 }}>1. Keyword-Centric Writing</div>
                        <div style={{ fontSize: 12, color: '#64748b', lineHeight: 1.6 }}>
                          VTU evaluators look for specific syllabus terminology. Underline key technical terms (e.g. <em>Mutual Exclusion</em>, <em>Resource-Allocation Graph</em>) and avoid long paragraphs.
                        </div>
                      </div>

                      <div style={{ background: '#fff', borderRadius: 14, padding: '16px', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 22, marginBottom: 8 }}>📐</div>
                        <div style={{ fontSize: 13.5, fontWeight: 700, color: '#0f172a', marginBottom: 4 }}>2. Draw Labeled Diagrams</div>
                        <div style={{ fontSize: 12, color: '#64748b', lineHeight: 1.6 }}>
                          In 8–10 mark questions, 30–40% marks are strictly reserved for neat, labeled architectural schematics and flowcharts. Always draw them neatly using pencil and ruler.
                        </div>
                      </div>

                      <div style={{ background: '#fff', borderRadius: 14, padding: '16px', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 22, marginBottom: 8 }}>⚡</div>
                        <div style={{ fontSize: 13.5, fontWeight: 700, color: '#0f172a', marginBottom: 4 }}>3. State Algorithms & Big-O</div>
                        <div style={{ fontSize: 12, color: '#64748b', lineHeight: 1.6 }}>
                          For design questions, state: 1. Input/Output, 2. Step-by-step pseudo-code, 3. Time Complexity (e.g. <em>O(N log N)</em>) and Space Complexity to secure full step marks.
                        </div>
                      </div>

                      <div style={{ background: '#fff', borderRadius: 14, padding: '16px', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 22, marginBottom: 8 }}>⏱️</div>
                        <div style={{ fontSize: 13.5, fontWeight: 700, color: '#0f172a', marginBottom: 4 }}>4. Strategic Question Selection</div>
                        <div style={{ fontSize: 12, color: '#64748b', lineHeight: 1.6 }}>
                          In the VTU "Either/Or" choice, prefer subdivided questions (e.g. 5m + 5m) over a single 10m descriptive question. Subdivided questions have more predictable marking keys.
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* 3. Diagnosed Learning Gaps (if present) */}
                  {learningGaps && learningGaps.gaps && learningGaps.gaps.length > 0 && (
                    <div style={{ marginTop: 22, paddingTop: 18, borderTop: '1px solid rgba(226,232,240,.8)' }}>
                      <div style={{ fontSize: 12.5, fontWeight: 700, color: '#dc2626', marginBottom: 12, textTransform: 'uppercase', letterSpacing: '.4px' }}>
                        ⚠️ Diagnosed Knowledge & Answer-Writing Gaps ({learningGaps.total_gaps} Detected)
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                        {learningGaps.gaps.slice(0, 3).map((gap, i) => (
                          <div key={i} style={{ padding: '12px 16px', borderRadius: 12, background: '#fff', border: '1px solid #fecaca', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10 }}>
                            <div style={{ maxWidth: '80%' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                <span style={{ fontSize: 10.5, fontWeight: 700, padding: '2px 8px', borderRadius: 6, background: '#fee2e2', color: '#991b1b', textTransform: 'uppercase' }}>
                                  {gap.gap_type_label || gap.gap_type}
                                </span>
                                <strong style={{ fontSize: 13, color: '#0f172a' }}>{gap.topic}</strong>
                              </div>
                              <div style={{ fontSize: 12, color: '#475569', marginTop: 4 }}>
                                {gap.explanation || 'Answer lacked expected VTU marking scheme points.'}
                              </div>
                            </div>
                            <button
                              onClick={() => onNav('chatbot')}
                              style={{
                                padding: '6px 14px', borderRadius: 8, border: 'none',
                                background: '#fee2e2', color: '#991b1b', fontSize: 11.5, fontWeight: 700, cursor: 'pointer',
                              }}
                            >
                              Revise in AI &rarr;
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* ── Topic Mastery Matrix / Core Subjects ── */}
                <div style={{ background: '#fff', borderRadius: 18, border: '1px solid #e2e8f0', padding: '22px 24px', boxShadow: '0 4px 16px rgba(0,0,0,.03)' }}>
                  <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', marginBottom: 14 }}>
                    Semester {user?.semester || 4} Curriculum Topic Proficiency & Exam Readiness
                  </h3>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 14 }}>
                    {[
                      { code: '21CS42', title: 'Design & Analysis of Algorithms', credits: 4, focus: 'Dynamic Programming, Graph Traversal' },
                      { code: '21CS43', title: 'Operating Systems', credits: 4, focus: 'Deadlocks, Concurrency, Virtual Memory' },
                      { code: '21CS44', title: 'Database Management Systems', credits: 3, focus: 'Normalization, ACID, Transactions' },
                      { code: '21CS45', title: 'Computer Networks', credits: 3, focus: 'TCP/IP, Routing Protocols, Congestion' },
                    ].map((sub, idx) => (
                      <div key={idx} style={{ padding: '16px', borderRadius: 14, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontSize: 11, fontWeight: 700, color: '#6366f1' }}>{sub.code}</span>
                          <span style={{ fontSize: 11, color: '#10b981', fontWeight: 600 }}>Enrolled</span>
                        </div>
                        <div style={{ fontSize: 13.5, fontWeight: 700, color: '#1e293b', marginTop: 4 }}>{sub.title}</div>
                        <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 6 }}>
                          High-Yield Topics: <span style={{ color: '#334155', fontWeight: 500 }}>{sub.focus}</span>
                        </div>
                        <button
                          onClick={() => onNav('testgen')}
                          style={{
                            marginTop: 12, width: '100%', padding: '6px 10px', borderRadius: 8,
                            border: '1px solid #cbd5e1', background: '#fff', fontSize: 11.5, fontWeight: 600, color: '#475569', cursor: 'pointer',
                          }}
                        >
                          Generate Practice Test &rarr;
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              /* Honest Initialized State */
              <div style={{ background: '#fff', borderRadius: 20, padding: '36px 32px', border: '1px solid #e2e8f0', textAlign: 'center', boxShadow: '0 4px 20px rgba(0,0,0,.04)' }}>
                <div style={{ width: 64, height: 64, borderRadius: '50%', background: 'linear-gradient(135deg,rgba(6,182,212,.15),rgba(99,102,241,.15))', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 16px', fontSize: 26 }}>
                  📊
                </div>
                <h3 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a', marginBottom: 8 }}>
                  No Evaluation Records for USN {user?.usn || 'Registered Student'}
                </h3>
                <p style={{ fontSize: 14, color: '#64748b', maxWidth: 540, margin: '0 auto 24px', lineHeight: 1.6 }}>
                  Your account is registered and verified. As you take mock exams and practice tests generated from your VTU curriculum documents, your performance curves, topic proficiencies, and learning gaps will be calculated here.
                </p>

                <div style={{ display: 'flex', justifyContent: 'center', gap: 12, marginBottom: 30 }}>
                  <button
                    onClick={() => onNav('testgen')}
                    style={{
                      padding: '12px 24px', borderRadius: 12, border: 'none',
                      background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff',
                      fontSize: 14, fontWeight: 700, cursor: 'pointer',
                    }}
                  >
                    Launch Practice Test Generator &rarr;
                  </button>
                  <button
                    onClick={() => onNav('chatbot')}
                    style={{
                      padding: '12px 24px', borderRadius: 12, border: '1.5px solid #e2e8f0',
                      background: '#f8fafc', color: '#334155', fontSize: 14, fontWeight: 600, cursor: 'pointer',
                    }}
                  >
                    Ask AI Study Companion
                  </button>
                </div>

                {/* 4 Golden Exam Strategies for Students (shown even before first test) */}
                <div style={{ borderTop: '1px solid #f1f5f9', paddingTop: 24, textAlign: 'left', marginBottom: 24 }}>
                  <div style={{ fontSize: 12, fontWeight: 700, color: '#4338ca', textTransform: 'uppercase', letterSpacing: '0.6px', marginBottom: 12 }}>
                    💡 Pro Tips: How to Score High in VTU Engineering Exams
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12 }}>
                    {[
                      { icon: '📝', title: 'Keywords & Scheme', desc: 'Examiners look for exact textbook keywords and definitions. Highlight them clearly.' },
                      { icon: '📐', title: 'Neat Diagrams', desc: '8–10 mark questions reserve 30–40% marks for labeled block schematics.' },
                      { icon: '⚡', title: 'Algorithm & Big-O', desc: 'Always state input/output, step-by-step algorithms, and time/space complexity.' },
                      { icon: '⏱️', title: 'Choice & Timing', desc: 'Pick subdivided questions (5m + 5m) over single 10m essays for predictable scoring.' },
                    ].map((tip, idx) => (
                      <div key={idx} style={{ padding: '14px', borderRadius: 12, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 20, marginBottom: 6 }}>{tip.icon}</div>
                        <div style={{ fontSize: 13, fontWeight: 700, color: '#1e293b' }}>{tip.title}</div>
                        <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 4, lineHeight: 1.5 }}>{tip.desc}</div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Enrolled Curriculum Subjects */}
                <div style={{ borderTop: '1px solid #f1f5f9', paddingTop: 20, textAlign: 'left' }}>
                  <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.6px', marginBottom: 12 }}>
                    Enrolled Semester {user?.semester || 4} Core Subjects
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12 }}>
                    {[
                      { code: '21CS42', title: 'Design & Analysis of Algorithms', credits: 4 },
                      { code: '21CS43', title: 'Operating Systems', credits: 4 },
                      { code: '21CS44', title: 'Database Management Systems', credits: 3 },
                      { code: '21CS45', title: 'Computer Networks', credits: 3 },
                    ].map((sub, idx) => (
                      <div key={idx} style={{ padding: '14px', borderRadius: 12, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, fontWeight: 700, color: '#6366f1' }}>{sub.code}</div>
                        <div style={{ fontSize: 13, fontWeight: 700, color: '#1e293b', marginTop: 4 }}>{sub.title}</div>
                        <div style={{ fontSize: 11, color: '#64748b', marginTop: 6 }}>Credits: {sub.credits} &bull; Theory & Lab</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 2. DEEP-LINKED STUDENT REPORT VIEW (TEACHER / ADMIN)                */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {role !== 'student' && studentId && (
          <div style={{ background: '#fff', borderRadius: 20, border: '1px solid #e2e8f0', padding: '26px', boxShadow: '0 4px 16px rgba(0,0,0,.04)' }}>
            {loading ? (
              <div style={{ textAlign: 'center', padding: '40px 20px', color: '#64748b' }}>Loading authorized student report...</div>
            ) : detailError ? (
              <div role="alert" style={{ padding: '20px', borderRadius: 12, background: '#fef2f2', border: '1px solid #fecaca', color: '#b91c1c' }}>
                {detailError}
              </div>
            ) : teacherStudentDetail ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div>
                  <h2 style={{ margin: 0, fontSize: 22, fontWeight: 800, color: '#0f172a' }}>
                    {teacherStudentDetail.academic_profile.full_name}
                  </h2>
                  <div style={{ fontSize: 13, color: '#64748b', marginTop: 4 }}>
                    USN: <strong>{teacherStudentDetail.academic_profile.usn}</strong> &bull; {teacherStudentDetail.academic_profile.branch || 'General'} &bull; Sem {teacherStudentDetail.academic_profile.semester ?? '—'}
                  </div>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 14 }}>
                  <div style={{ padding: 16, borderRadius: 14, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>Overall Score</div>
                    <div style={{ fontSize: 26, fontWeight: 800, color: '#2563eb' }}>
                      {teacherStudentDetail.performance_profile.overall_performance_score != null
                        ? `${teacherStudentDetail.performance_profile.overall_performance_score.toFixed(1)}%`
                        : '—'}
                    </div>
                  </div>
                  <div style={{ padding: 16, borderRadius: 14, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>Classification</div>
                    <div style={{ fontSize: 18, fontWeight: 800, color: '#7c3aed', marginTop: 4 }}>
                      {teacherStudentDetail.learner_profile.display_label}
                    </div>
                  </div>
                  <div style={{ padding: 16, borderRadius: 14, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>Active Learning Gaps</div>
                    <div style={{ fontSize: 26, fontWeight: 800, color: '#d97706' }}>
                      {teacherStudentDetail.learning_gaps.total_gaps}
                    </div>
                  </div>
                  <div style={{ padding: 16, borderRadius: 14, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>Evaluations</div>
                    <div style={{ fontSize: 26, fontWeight: 800, color: '#0f172a' }}>
                      {teacherStudentDetail.performance_profile.total_attempts}
                    </div>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => onNav(role === 'teacher' ? 'teacher-dashboard' : 'admin-dashboard')}
                  style={{ alignSelf: 'flex-start', padding: '9px 16px', borderRadius: 10, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  ← Back to Dashboard
                </button>
              </div>
            ) : null}
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 3. TEACHER VIEW: Live Summary from Assigned Cohort                  */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {role === 'teacher' && !studentId && (
          <div>
            <div style={{
              background: 'linear-gradient(135deg,#064e3b 0%,#065f46 50%,#0f172a 100%)',
              borderRadius: 20, padding: '24px 28px', color: '#fff', marginBottom: 22,
              display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 14,
              boxShadow: '0 8px 30px rgba(6,95,70,.25)',
            }}>
              <div>
                <div style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 9999, background: 'rgba(52,211,153,.2)', border: '1px solid rgba(52,211,153,.4)', fontSize: 11, fontWeight: 700, letterSpacing: '0.8px', color: '#a7f3d0', textTransform: 'uppercase', marginBottom: 8 }}>
                  Faculty Academic Intelligence Dashboard
                </div>
                <h2 style={{ fontSize: 24, fontWeight: 800, margin: 0 }}>
                  {user?.full_name || 'Faculty'} &bull; Academic Performance
                </h2>
                <div style={{ fontSize: 13, color: '#a7f3d0', marginTop: 6 }}>
                  Department: <strong>{user?.branch || 'General'}</strong> &bull; Institution: {user?.college_name || 'Affiliated Institution'}
                </div>
              </div>
              <button
                onClick={() => onNav('teacher-dashboard')}
                style={{
                  padding: '10px 18px', borderRadius: 10, border: 'none',
                  background: '#ffffff', color: '#065f46', fontSize: 13, fontWeight: 700, cursor: 'pointer',
                }}
              >
                Open Full Faculty Console &rarr;
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16, marginBottom: 22 }}>
              {[
                { label: 'Assigned Students', val: teacherSummary ? String(teacherSummary.total_students) : '—', sub: 'Within authorized offerings', icon: '👥', color: '#2563eb' },
                { label: 'Sufficient Data', val: teacherSummary ? String(teacherSummary.students_with_sufficient_data) : '—', sub: '3+ evaluated attempts', icon: '📈', color: '#16a34a' },
                { label: 'Active Learning Gaps', val: teacherSummary ? String(teacherSummary.learning_gaps_distribution.total_active_gaps) : '—', sub: 'Live diagnostic count', icon: '🎯', color: '#d97706' },
                { label: 'Needing Attention', val: teacherSummary ? String(teacherSummary.students_needing_attention.length) : '—', sub: 'Flagged for follow-up', icon: '📚', color: '#dc2626' },
              ].map((c, i) => (
                <div key={i} style={{ background: '#fff', borderRadius: 16, padding: '20px', border: '1px solid #e2e8f0', boxShadow: '0 4px 14px rgba(0,0,0,.03)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                    <span style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>{c.label}</span>
                    <span style={{ fontSize: 18 }}>{c.icon}</span>
                  </div>
                  <div style={{ fontSize: 28, fontWeight: 800, color: c.color }}>{loading ? '…' : c.val}</div>
                  <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>{c.sub}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 4. ADMIN / SUPER ADMIN VIEW: Live Institution Academic Overview     */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {(role === 'admin' || role === 'super_admin') && !studentId && (
          <div>
            <div style={{
              background: 'linear-gradient(135deg,#1e1b4b 0%,#0f172a 100%)',
              borderRadius: 20, padding: '24px 28px', color: '#fff', marginBottom: 22,
              display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 14,
              boxShadow: '0 8px 30px rgba(30,27,75,.35)',
            }}>
              <div>
                <div style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 9999, background: 'rgba(129,140,248,.2)', border: '1px solid rgba(129,140,248,.4)', fontSize: 11, fontWeight: 700, letterSpacing: '0.8px', color: '#c7d2fe', textTransform: 'uppercase', marginBottom: 8 }}>
                  {role === 'super_admin' ? 'Global Institutional Governance' : 'College Administration Portal'}
                </div>
                <h2 style={{ fontSize: 24, fontWeight: 800, margin: 0 }}>
                  Institutional Academic Performance &amp; Overview
                </h2>
                <div style={{ fontSize: 13, color: '#94a3b8', marginTop: 6 }}>
                  Institution: <strong style={{ color: '#fff' }}>{user?.college_name || 'Affiliated Institution'}{user?.college_code ? ` (${user.college_code})` : ''}</strong>
                </div>
              </div>
              <button
                onClick={() => onNav('admin-dashboard')}
                style={{
                  padding: '10px 18px', borderRadius: 10, border: 'none',
                  background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff', fontSize: 13, fontWeight: 700, cursor: 'pointer',
                }}
              >
                Administration Dashboard &rarr;
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16, marginBottom: 22 }}>
              {[
                { label: 'Total Students', val: adminOverview ? String(adminOverview.total_students) : '—', sub: 'Registered in scope', icon: '🏛️', color: '#2563eb' },
                { label: 'Active Accounts', val: adminOverview ? String(adminOverview.total_active_users) : '—', sub: 'Verified & active', icon: '✅', color: '#16a34a' },
                { label: 'Total Faculty', val: adminOverview ? String(adminOverview.total_teachers) : '—', sub: 'Registered faculty', icon: '📊', color: '#7c3aed' },
                { label: 'Pending Verification', val: adminOverview ? String(adminOverview.pending_verification_accounts) : '—', sub: 'Awaiting review', icon: '⏳', color: '#d97706' },
              ].map((kpi, idx) => (
                <div key={idx} style={{ background: '#fff', borderRadius: 16, padding: '20px', border: '1px solid #e2e8f0', boxShadow: '0 4px 14px rgba(0,0,0,.03)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                    <span style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>{kpi.label}</span>
                    <span style={{ fontSize: 18 }}>{kpi.icon}</span>
                  </div>
                  <div style={{ fontSize: 26, fontWeight: 800, color: kpi.color }}>{loading ? '…' : kpi.val}</div>
                  <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>{kpi.sub}</div>
                </div>
              ))}
            </div>
          </div>
        )}

      </div>
    </AppShell>
  )
}
