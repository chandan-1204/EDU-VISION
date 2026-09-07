/**
 * src/pages/TeacherDashboardPage.tsx
 * ------------------------------------
 * Phase 37 — Faculty & Teacher Intelligence Dashboard.
 *
 * Provides institution-scoped visibility into student academic progress,
 * performance profiles, learner classifications, learning gaps, and
 * personalized recommendations.
 *
 * Scoped strictly to the authenticated teacher's / admin's institution.
 * All data derived dynamically from verified Phase 33–36 intelligence engines.
 */

import React, { useCallback, useEffect, useState } from 'react'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import {
  getTeacherDashboardSummary,
  getTeacherStudents,
  getTeacherStudentDetail,
  type TeacherDashboardSummaryResponse,
  type TeacherStudentListResponse,
  type TeacherStudentListItem,
  type TeacherStudentDetailResponse,
} from '../services/api'

type NavFn = (p: string) => void

// ─── Helpers & Color Tokens ──────────────────────────────────────────────────

function getClassificationBadge(state: string) {
  switch (state) {
    case 'HIGH_PERFORMING':
      return { label: 'High Performing', bg: 'rgba(16, 185, 129, 0.12)', color: '#059669', border: 'rgba(16, 185, 129, 0.25)' }
    case 'GOOD':
      return { label: 'Good', bg: 'rgba(59, 130, 246, 0.12)', color: '#2563eb', border: 'rgba(59, 130, 246, 0.25)' }
    case 'DEVELOPING':
      return { label: 'Developing', bg: 'rgba(245, 158, 11, 0.12)', color: '#d97706', border: 'rgba(245, 158, 11, 0.25)' }
    case 'NEEDS_IMPROVEMENT':
      return { label: 'Needs Support', bg: 'rgba(239, 68, 68, 0.12)', color: '#dc2626', border: 'rgba(239, 68, 68, 0.25)' }
    default:
      return { label: 'Insufficient Data', bg: 'rgba(148, 163, 184, 0.12)', color: '#64748b', border: 'rgba(148, 163, 184, 0.25)' }
  }
}

function getTrendBadge(trend: string) {
  switch (trend) {
    case 'improving':
      return { label: '↑ Improving', bg: 'rgba(16, 185, 129, 0.12)', color: '#059669' }
    case 'declining':
      return { label: '↓ Declining', bg: 'rgba(239, 68, 68, 0.12)', color: '#dc2626' }
    case 'stable':
      return { label: '→ Stable', bg: 'rgba(59, 130, 246, 0.12)', color: '#2563eb' }
    default:
      return { label: '• Insufficient Data', bg: 'rgba(148, 163, 184, 0.12)', color: '#64748b' }
  }
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function TeacherDashboardPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()

  // Summary state
  const [summary, setSummary] = useState<TeacherDashboardSummaryResponse | null>(null)
  const [summaryLoading, setSummaryLoading] = useState(true)
  const [summaryError, setSummaryError] = useState<string | null>(null)

  // Students list state
  const [studentsData, setStudentsData] = useState<TeacherStudentListResponse | null>(null)
  const [studentsLoading, setStudentsLoading] = useState(true)
  const [studentsError, setStudentsError] = useState<string | null>(null)

  // Filter & search state
  const [search, setSearch] = useState('')
  const [branch, setBranch] = useState('')
  const [classification, setClassification] = useState('')
  const [hasGaps, setHasGaps] = useState<string>('')
  const [page, setPage] = useState(1)
  const pageSize = 10

  // 360 Modal state
  const [selectedStudentId, setSelectedStudentId] = useState<string | null>(null)
  const [studentDetail, setStudentDetail] = useState<TeacherStudentDetailResponse | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [detailError, setDetailError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'overview' | 'performance' | 'gaps' | 'recommendations'>('overview')

  // ── Fetch Summary ──────────────────────────────────────────────────────────
  const fetchSummary = useCallback(async () => {
    setSummaryLoading(true)
    setSummaryError(null)
    try {
      const data = await getTeacherDashboardSummary()
      setSummary(data)
    } catch (err) {
      setSummaryError(err instanceof Error ? err.message : 'Failed to load dashboard summary')
    } finally {
      setSummaryLoading(false)
    }
  }, [])

  // ── Fetch Students List ────────────────────────────────────────────────────
  const fetchStudents = useCallback(async () => {
    setStudentsLoading(true)
    setStudentsError(null)
    try {
      const params: Record<string, any> = {
        page,
        page_size: pageSize,
      }
      if (search.trim()) params.search = search.trim()
      if (branch.trim()) params.branch = branch.trim()
      if (classification.trim()) params.classification = classification.trim()
      if (hasGaps === 'true') params.has_gaps = true
      if (hasGaps === 'false') params.has_gaps = false

      const data = await getTeacherStudents(params)
      setStudentsData(data)
    } catch (err) {
      setStudentsError(err instanceof Error ? err.message : 'Failed to load students')
    } finally {
      setStudentsLoading(false)
    }
  }, [page, search, branch, classification, hasGaps])

  // ── Initial Load ───────────────────────────────────────────────────────────
  useEffect(() => {
    fetchSummary()
  }, [fetchSummary])

  useEffect(() => {
    fetchStudents()
  }, [fetchStudents])

  // ── Fetch Single Student 360 Detail ────────────────────────────────────────
  const openStudentDetail = async (studentId: string) => {
    setSelectedStudentId(studentId)
    setDetailLoading(true)
    setDetailError(null)
    setActiveTab('overview')
    try {
      const data = await getTeacherStudentDetail(studentId)
      setStudentDetail(data)
    } catch (err) {
      setDetailError(err instanceof Error ? err.message : 'Failed to load student intelligence profile')
    } finally {
      setDetailLoading(false)
    }
  }

  const closeStudentDetail = () => {
    setSelectedStudentId(null)
    setStudentDetail(null)
    setDetailError(null)
  }

  // Authorization check
  const isFaculty = user?.role === 'teacher' || user?.role === 'admin' || user?.role === 'super_admin'

  if (!isFaculty) {
    return (
      <AppShell active="dashboard" onNav={onNav} title="Faculty Intelligence">
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '60vh' }}>
          <div style={{ textAlign: 'center', maxWidth: 420 }}>
            <div style={{ fontSize: 44, marginBottom: 12 }}>🔒</div>
            <div style={{ fontSize: 18, fontWeight: 700, color: '#0f172a' }}>Faculty Authorization Required</div>
            <div style={{ fontSize: 14, color: '#64748b', marginTop: 8, lineHeight: 1.5 }}>
              This intelligence dashboard is strictly reserved for verified teachers and institution administrators.
            </div>
          </div>
        </div>
      </AppShell>
    )
  }

  return (
    <AppShell active="dashboard" onNav={onNav} title="Teacher Intelligence Dashboard">
      {/* Background ambient lighting */}
      <div style={{ position: 'fixed', top: 40, right: -80, width: 500, height: 500, background: 'radial-gradient(circle, rgba(99,102,241,0.08), transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />
      <div style={{ position: 'fixed', bottom: -50, left: 60, width: 450, height: 450, background: 'radial-gradient(circle, rgba(6,182,212,0.06), transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />

      <div style={{ position: 'relative', zIndex: 1, display: 'flex', flexDirection: 'column', gap: 24, paddingBottom: 60 }}>

        {/* ─── Hero Header ───────────────────────────────────────────────── */}
        <div style={{
          background: 'linear-gradient(135deg, rgba(255,255,255,0.95), rgba(248,250,252,0.9))',
          backdropFilter: 'blur(20px)',
          borderRadius: 24,
          padding: '28px 32px',
          border: '1px solid rgba(226,232,240,0.8)',
          boxShadow: '0 8px 32px rgba(15,23,42,0.04)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: 20,
        }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
              <span style={{ fontSize: 24 }}>🎓</span>
              <h1 style={{ margin: 0, fontSize: 24, fontWeight: 800, color: '#0f172a', letterSpacing: '-0.5px' }}>
                Cohort Academic Intelligence
              </h1>
              <span style={{
                background: 'rgba(99,102,241,0.1)',
                color: '#4f46e5',
                fontSize: 12,
                fontWeight: 700,
                padding: '4px 10px',
                borderRadius: 20,
                textTransform: 'uppercase',
                letterSpacing: '0.5px'
              }}>
                {user?.role?.replace('_', ' ')}
              </span>
            </div>
            <p style={{ margin: 0, fontSize: 14, color: '#64748b' }}>
              Institution: <strong style={{ color: '#1e293b' }}>{summary?.institution_name || 'Loading institution...'}</strong>
              {summary && ` • ${summary.total_students} registered students • Real-time VTU evaluation insights`}
            </p>
          </div>

          <div style={{ display: 'flex', gap: 12 }}>
            <button
              onClick={() => { fetchSummary(); fetchStudents(); }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '10px 18px',
                borderRadius: 12,
                border: '1px solid #e2e8f0',
                background: 'white',
                color: '#334155',
                fontSize: 13,
                fontWeight: 600,
                cursor: 'pointer',
                boxShadow: '0 2px 8px rgba(0,0,0,0.03)',
                transition: 'all 0.2s',
              }}
            >
              🔄 Refresh Intelligence
            </button>
          </div>
        </div>

        {/* ─── Cohort KPI Cards ───────────────────────────────────────────── */}
        {summaryLoading ? (
          <div style={{ padding: 40, textAlign: 'center', color: '#64748b' }}>Analyzing cohort performance signals...</div>
        ) : summaryError ? (
          <div style={{ padding: 24, background: '#fef2f2', border: '1px solid #fecaca', borderRadius: 16, color: '#dc2626' }}>
            ⚠️ {summaryError}
          </div>
        ) : summary ? (
          <>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16 }}>
              {/* Card 1: Total Students */}
              <div style={{ background: 'white', borderRadius: 20, padding: 20, border: '1px solid #e2e8f0', boxShadow: '0 4px 16px rgba(0,0,0,0.03)' }}>
                <div style={{ fontSize: 13, color: '#64748b', fontWeight: 600, marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.4px' }}>Total Enrolled</div>
                <div style={{ fontSize: 32, fontWeight: 800, color: '#0f172a' }}>{summary.total_students}</div>
                <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>Institution cohort roster</div>
              </div>

              {/* Card 2: Students with Sufficient Data */}
              <div style={{ background: 'white', borderRadius: 20, padding: 20, border: '1px solid #e2e8f0', boxShadow: '0 4px 16px rgba(0,0,0,0.03)' }}>
                <div style={{ fontSize: 13, color: '#64748b', fontWeight: 600, marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.4px' }}>Sufficient Data</div>
                <div style={{ fontSize: 32, fontWeight: 800, color: '#0284c7' }}>{summary.students_with_sufficient_data}</div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  {summary.total_students > 0 ? Math.round((summary.students_with_sufficient_data / summary.total_students) * 100) : 0}% sufficient evaluations
                </div>
              </div>

              {/* Card 3: Insufficient Data */}
              <div style={{ background: 'white', borderRadius: 20, padding: 20, border: '1px solid #e2e8f0', boxShadow: '0 4px 16px rgba(0,0,0,0.03)' }}>
                <div style={{ fontSize: 13, color: '#64748b', fontWeight: 600, marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.4px' }}>Insufficient Data</div>
                <div style={{ fontSize: 32, fontWeight: 800, color: '#64748b' }}>
                  {summary.students_with_insufficient_data}
                </div>
                <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>Need more assessments</div>
              </div>

              {/* Card 4: Support Recommended */}
              <div style={{ background: 'white', borderRadius: 20, padding: 20, border: '1px solid #fee2e2', boxShadow: '0 4px 16px rgba(239,68,68,0.04)' }}>
                <div style={{ fontSize: 13, color: '#dc2626', fontWeight: 600, marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.4px' }}>Support Recommended</div>
                <div style={{ fontSize: 32, fontWeight: 800, color: '#dc2626' }}>{summary.students_needing_attention.length}</div>
                <div style={{ fontSize: 12, color: '#ef4444', marginTop: 4 }}>Students needing academic guidance</div>
              </div>

              {/* Card 5: High Performing */}
              <div style={{ background: 'white', borderRadius: 20, padding: 20, border: '1px solid #d1fae5', boxShadow: '0 4px 16px rgba(16,185,129,0.04)' }}>
                <div style={{ fontSize: 13, color: '#059669', fontWeight: 600, marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.4px' }}>High Performing</div>
                <div style={{ fontSize: 32, fontWeight: 800, color: '#059669' }}>{summary.high_performing_students.length}</div>
                <div style={{ fontSize: 12, color: '#10b981', marginTop: 4 }}>Demonstrated conceptual mastery</div>
              </div>
            </div>

            {/* ─── Distribution & Analytics Panels ─────────────────────────── */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 20 }}>

              {/* Panel 1: Learner Classification Breakdown */}
              <div style={{ background: 'white', borderRadius: 24, padding: 24, border: '1px solid #e2e8f0', boxShadow: '0 4px 20px rgba(0,0,0,0.02)' }}>
                <h3 style={{ margin: '0 0 16px 0', fontSize: 16, fontWeight: 700, color: '#0f172a' }}>
                  📊 Learner State Distribution
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {[
                    { label: 'High Performing', count: summary.learner_distribution.high_performing, color: '#10b981' },
                    { label: 'Good', count: summary.learner_distribution.good, color: '#3b82f6' },
                    { label: 'Developing', count: summary.learner_distribution.developing, color: '#f59e0b' },
                    { label: 'Needs Support', count: summary.learner_distribution.needs_improvement, color: '#ef4444' },
                    { label: 'Insufficient Data', count: summary.learner_distribution.insufficient_data, color: '#94a3b8' },
                  ].map((item) => {
                    const total = summary.total_students || 1
                    const pct = Math.round((item.count / total) * 100)
                    return (
                      <div key={item.label}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 4 }}>
                          <span style={{ fontWeight: 600, color: '#334155' }}>{item.label}</span>
                          <span style={{ color: '#64748b' }}>{item.count} ({pct}%)</span>
                        </div>
                        <div style={{ width: '100%', height: 8, background: '#f1f5f9', borderRadius: 4, overflow: 'hidden' }}>
                          <div style={{ width: `${pct}%`, height: '100%', background: item.color, borderRadius: 4, transition: 'width 0.4s' }} />
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>

              {/* Panel 2: Learning Gaps Distribution */}
              <div style={{ background: 'white', borderRadius: 24, padding: 24, border: '1px solid #e2e8f0', boxShadow: '0 4px 20px rgba(0,0,0,0.02)' }}>
                <h3 style={{ margin: '0 0 16px 0', fontSize: 16, fontWeight: 700, color: '#0f172a' }}>
                  🎯 Diagnosed Learning Needs
                </h3>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                  {[
                    { label: 'Concept Gaps', count: summary.learning_gaps_distribution.concept_gaps, icon: '💡', bg: '#eff6ff', color: '#1d4ed8' },
                    { label: 'Answer Writing', count: summary.learning_gaps_distribution.answer_writing_gaps, icon: '✍️', bg: '#fdf4ff', color: '#a21caf' },
                    { label: 'Scheme Alignment', count: summary.learning_gaps_distribution.scheme_alignment_gaps, icon: '📐', bg: '#fef3c7', color: '#b45309' },
                    { label: 'Application Gaps', count: summary.learning_gaps_distribution.application_gaps, icon: '⚙️', bg: '#ecfdf5', color: '#047857' },
                    { label: 'Revision Gaps', count: summary.learning_gaps_distribution.revision_gaps, icon: '🔄', bg: '#fef2f2', color: '#b91c1c' },
                    { label: 'Consistency Gaps', count: summary.learning_gaps_distribution.consistency_gaps, icon: '⏱️', bg: '#f8fafc', color: '#475569' },
                  ].map((gap) => (
                    <div key={gap.label} style={{ background: gap.bg, padding: '12px 14px', borderRadius: 14, border: '1px solid rgba(0,0,0,0.04)' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: gap.color, fontWeight: 600 }}>
                        <span>{gap.icon}</span>
                        <span>{gap.label}</span>
                      </div>
                      <div style={{ fontSize: 20, fontWeight: 800, color: gap.color, marginTop: 4 }}>{gap.count}</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Panel 3: Performance Trajectories */}
              <div style={{ background: 'white', borderRadius: 24, padding: 24, border: '1px solid #e2e8f0', boxShadow: '0 4px 20px rgba(0,0,0,0.02)' }}>
                <h3 style={{ margin: '0 0 16px 0', fontSize: 16, fontWeight: 700, color: '#0f172a' }}>
                  📈 Longitudinal Trends
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', background: '#ecfdf5', borderRadius: 14 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <span style={{ fontSize: 18 }}>🚀</span>
                      <div>
                        <div style={{ fontWeight: 700, fontSize: 14, color: '#065f46' }}>Improving Trajectory</div>
                        <div style={{ fontSize: 12, color: '#047857' }}>Consistent score progression</div>
                      </div>
                    </div>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#065f46' }}>{summary.performance_trends.improving}</div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', background: '#eff6ff', borderRadius: 14 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <span style={{ fontSize: 18 }}>⚖️</span>
                      <div>
                        <div style={{ fontWeight: 700, fontSize: 14, color: '#1e40af' }}>Stable Trajectory</div>
                        <div style={{ fontSize: 12, color: '#2563eb' }}>Consistent baseline results</div>
                      </div>
                    </div>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#1e40af' }}>{summary.performance_trends.stable}</div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', background: '#fff1f2', borderRadius: 14 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <span style={{ fontSize: 18 }}>📉</span>
                      <div>
                        <div style={{ fontWeight: 700, fontSize: 14, color: '#9f1239' }}>Declining Trajectory</div>
                        <div style={{ fontSize: 12, color: '#be123c' }}>Scores dropping across attempts</div>
                      </div>
                    </div>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#9f1239' }}>{summary.performance_trends.declining}</div>
                  </div>
                </div>
              </div>

            </div>

            {/* ─── Highlights: Attention & High-Performing Lists ─────────────── */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: 20 }}>

              {/* Highlight Card A: Students Needing Attention */}
              <div style={{ background: 'white', borderRadius: 24, padding: 24, border: '1px solid #fee2e2', boxShadow: '0 4px 20px rgba(239,68,68,0.03)' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span style={{ fontSize: 18 }}>💡</span>
                    <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700, color: '#991b1b' }}>
                      Students Recommended for Support
                    </h3>
                  </div>
                  <span style={{ fontSize: 12, background: '#fee2e2', color: '#b91c1c', padding: '3px 10px', borderRadius: 12, fontWeight: 600 }}>
                    {summary.students_needing_attention.length} flagged
                  </span>
                </div>

                {summary.students_needing_attention.length === 0 ? (
                  <div style={{ padding: '30px 20px', textAlign: 'center', color: '#64748b', fontSize: 13, background: '#f8fafc', borderRadius: 14 }}>
                    ✅ No students currently flagged as needing immediate academic intervention.
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxHeight: 380, overflowY: 'auto' }}>
                    {summary.students_needing_attention.map((item) => {
                      const badge = getClassificationBadge(item.classification)
                      return (
                        <div
                          key={item.id}
                          onClick={() => openStudentDetail(item.id)}
                          style={{
                            padding: '12px 14px',
                            background: '#fffaf0',
                            border: '1px solid #feebc8',
                            borderRadius: 14,
                            cursor: 'pointer',
                            transition: 'transform 0.15s, box-shadow 0.15s',
                          }}
                          onMouseEnter={(e) => (e.currentTarget.style.transform = 'translateY(-1px)')}
                          onMouseLeave={(e) => (e.currentTarget.style.transform = 'translateY(0)')}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                            <div>
                              <div style={{ fontWeight: 700, fontSize: 14, color: '#1e293b' }}>{item.full_name}</div>
                              <div style={{ fontSize: 12, color: '#64748b' }}>
                                USN: {item.usn || 'N/A'} • {item.branch || 'General'} (Sem {item.semester || 1})
                              </div>
                            </div>
                            <div style={{ textAlign: 'right' }}>
                              <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 10, background: badge.bg, color: badge.color, fontWeight: 700 }}>
                                {badge.label}
                              </span>
                              <div style={{ fontSize: 13, fontWeight: 800, color: '#b45309', marginTop: 2 }}>
                                {item.recent_score !== null ? `${item.recent_score}%` : 'No scores'}
                              </div>
                            </div>
                          </div>
                          {item.support_reason && (
                            <div style={{ marginTop: 8, fontSize: 12, color: '#c2410c' }}>
                              ⚠️ {item.support_reason}
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>

              {/* Highlight Card B: High-Performing Students */}
              <div style={{ background: 'white', borderRadius: 24, padding: 24, border: '1px solid #d1fae5', boxShadow: '0 4px 20px rgba(16,185,129,0.03)' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span style={{ fontSize: 18 }}>⭐</span>
                    <h3 style={{ margin: 0, fontSize: 16, fontWeight: 700, color: '#065f46' }}>
                      High-Performing Students
                    </h3>
                  </div>
                  <span style={{ fontSize: 12, background: '#d1fae5', color: '#047857', padding: '3px 10px', borderRadius: 12, fontWeight: 600 }}>
                    {summary.high_performing_students.length} excelling
                  </span>
                </div>

                {summary.high_performing_students.length === 0 ? (
                  <div style={{ padding: '30px 20px', textAlign: 'center', color: '#64748b', fontSize: 13, background: '#f8fafc', borderRadius: 14 }}>
                    ℹ️ No students currently meeting high-performing threshold (≥75% with sufficient evidence).
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxHeight: 380, overflowY: 'auto' }}>
                    {summary.high_performing_students.map((item) => (
                      <div
                        key={item.id}
                        onClick={() => openStudentDetail(item.id)}
                        style={{
                          padding: '12px 14px',
                          background: '#f0fdf4',
                          border: '1px solid #bbf7d0',
                          borderRadius: 14,
                          cursor: 'pointer',
                          transition: 'transform 0.15s, box-shadow 0.15s',
                        }}
                        onMouseEnter={(e) => (e.currentTarget.style.transform = 'translateY(-1px)')}
                        onMouseLeave={(e) => (e.currentTarget.style.transform = 'translateY(0)')}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                          <div>
                            <div style={{ fontWeight: 700, fontSize: 14, color: '#1e293b' }}>{item.full_name}</div>
                            <div style={{ fontSize: 12, color: '#64748b' }}>
                              USN: {item.usn || 'N/A'} • {item.branch || 'General'} (Sem {item.semester || 1})
                            </div>
                          </div>
                          <div style={{ textAlign: 'right' }}>
                            <span style={{ fontSize: 11, padding: '2px 8px', borderRadius: 10, background: 'rgba(16, 185, 129, 0.15)', color: '#059669', fontWeight: 700 }}>
                              High Performing
                            </span>
                            <div style={{ fontSize: 13, fontWeight: 800, color: '#059669', marginTop: 2 }}>
                              {item.overall_score ?? '—'}%
                            </div>
                          </div>
                        </div>
                        {item.strength_summary && (
                          <div style={{ marginTop: 8, fontSize: 12, color: '#15803d' }}>
                            ✓ {item.strength_summary}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

            </div>
          </>
        ) : null}

        {/* ─── Searchable & Filterable Student Directory ────────────────────── */}
        <div style={{
          background: 'white',
          borderRadius: 24,
          padding: 28,
          border: '1px solid #e2e8f0',
          boxShadow: '0 6px 24px rgba(0,0,0,0.02)',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 16, marginBottom: 20 }}>
            <div>
              <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800, color: '#0f172a' }}>
                Student Directory & Performance Matrix
              </h2>
              <p style={{ margin: '4px 0 0 0', fontSize: 13, color: '#64748b' }}>
                Search, filter, and inspect student intelligence profiles across your institution.
              </p>
            </div>
            <div style={{ fontSize: 13, color: '#64748b', fontWeight: 600 }}>
              Showing {studentsData?.students.length || 0} of {studentsData?.total_count || 0} students
            </div>
          </div>

          {/* Filter Bar */}
          <div style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: 12,
            marginBottom: 20,
            padding: 16,
            background: '#f8fafc',
            borderRadius: 16,
            border: '1px solid #e2e8f0',
          }}>
            {/* Search input */}
            <div style={{ flex: '1 1 200px' }}>
              <input
                type="text"
                placeholder="Search student by name or USN..."
                value={search}
                onChange={(e) => { setSearch(e.target.value); setPage(1); }}
                style={{
                  width: '100%',
                  padding: '9px 14px',
                  borderRadius: 10,
                  border: '1px solid #cbd5e1',
                  fontSize: 13,
                  outline: 'none',
                }}
              />
            </div>

            {/* Branch Filter */}
            <div style={{ flex: '0 1 150px' }}>
              <select
                value={branch}
                onChange={(e) => { setBranch(e.target.value); setPage(1); }}
                style={{
                  width: '100%',
                  padding: '9px 12px',
                  borderRadius: 10,
                  border: '1px solid #cbd5e1',
                  fontSize: 13,
                  outline: 'none',
                  background: 'white',
                }}
              >
                <option value="">All Branches</option>
                <option value="CSE">CSE</option>
                <option value="ISE">ISE</option>
                <option value="ECE">ECE</option>
                <option value="ME">ME</option>
                <option value="CV">CV</option>
              </select>
            </div>

            {/* Classification Filter */}
            <div style={{ flex: '0 1 180px' }}>
              <select
                value={classification}
                onChange={(e) => { setClassification(e.target.value); setPage(1); }}
                style={{
                  width: '100%',
                  padding: '9px 12px',
                  borderRadius: 10,
                  border: '1px solid #cbd5e1',
                  fontSize: 13,
                  outline: 'none',
                  background: 'white',
                }}
              >
                <option value="">All Classifications</option>
                <option value="NEEDS_IMPROVEMENT">Needs Support</option>
                <option value="DEVELOPING">Developing</option>
                <option value="GOOD">Good</option>
                <option value="HIGH_PERFORMING">High Performing</option>
                <option value="INSUFFICIENT_DATA">Insufficient Data</option>
              </select>
            </div>

            {/* Gaps Filter */}
            <div style={{ flex: '0 1 160px' }}>
              <select
                value={hasGaps}
                onChange={(e) => { setHasGaps(e.target.value); setPage(1); }}
                style={{
                  width: '100%',
                  padding: '9px 12px',
                  borderRadius: 10,
                  border: '1px solid #cbd5e1',
                  fontSize: 13,
                  outline: 'none',
                  background: 'white',
                }}
              >
                <option value="">All Gap States</option>
                <option value="true">Has Diagnosed Gaps</option>
                <option value="false">No Gaps Diagnosed</option>
              </select>
            </div>

            {/* Reset Button */}
            <button
              onClick={() => {
                setSearch('')
                setBranch('')
                setClassification('')
                setHasGaps('')
                setPage(1)
              }}
              style={{
                padding: '9px 14px',
                borderRadius: 10,
                border: '1px solid #cbd5e1',
                background: 'white',
                fontSize: 13,
                color: '#64748b',
                cursor: 'pointer',
              }}
            >
              Clear Filters
            </button>
          </div>

          {/* Directory Table */}
          {studentsLoading ? (
            <div style={{ padding: 40, textAlign: 'center', color: '#64748b' }}>Loading student records...</div>
          ) : studentsError ? (
            <div style={{ padding: 20, background: '#fef2f2', color: '#dc2626', borderRadius: 12 }}>⚠️ {studentsError}</div>
          ) : !studentsData || studentsData.students.length === 0 ? (
            <div style={{ padding: 40, textAlign: 'center', color: '#94a3b8' }}>
              No students match the current filters or search query.
            </div>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: 13 }}>
                <thead>
                  <tr style={{ borderBottom: '2px solid #e2e8f0', color: '#64748b', textTransform: 'uppercase', fontSize: 11, letterSpacing: '0.5px' }}>
                    <th style={{ padding: '12px 16px' }}>Student</th>
                    <th style={{ padding: '12px 16px' }}>Branch / Sem</th>
                    <th style={{ padding: '12px 16px' }}>Evaluations</th>
                    <th style={{ padding: '12px 16px' }}>Performance</th>
                    <th style={{ padding: '12px 16px' }}>Learner State</th>
                    <th style={{ padding: '12px 16px' }}>Identified Gaps</th>
                    <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {studentsData.students.map((st) => {
                    const badge = getClassificationBadge(st.learner_classification)
                    return (
                      <tr
                        key={st.id}
                        style={{ borderBottom: '1px solid #f1f5f9', transition: 'background 0.15s' }}
                        onMouseEnter={(e) => (e.currentTarget.style.background = '#f8fafc')}
                        onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
                      >
                        <td style={{ padding: '14px 16px' }}>
                          <div style={{ fontWeight: 700, color: '#0f172a' }}>{st.full_name}</div>
                          <div style={{ fontSize: 12, color: '#64748b' }}>
                            {st.usn ? `USN: ${st.usn}` : st.email}
                          </div>
                        </td>

                        <td style={{ padding: '14px 16px', color: '#334155' }}>
                          {st.branch || '—'} {st.semester ? `(Sem ${st.semester})` : ''}
                        </td>

                        <td style={{ padding: '14px 16px', color: '#334155' }}>
                          <span style={{ fontWeight: 600 }}>{st.total_attempts}</span>
                          <span style={{ color: '#94a3b8', fontSize: 11, marginLeft: 4 }}>tests</span>
                        </td>

                        <td style={{ padding: '14px 16px' }}>
                          {st.overall_performance !== null ? (
                            <span style={{
                              fontWeight: 700,
                              color: st.overall_performance >= 70 ? '#059669' : st.overall_performance >= 50 ? '#d97706' : '#dc2626'
                            }}>
                              {st.overall_performance}%
                            </span>
                          ) : (
                            <span style={{ color: '#94a3b8' }}>—</span>
                          )}
                        </td>

                        <td style={{ padding: '14px 16px' }}>
                          <span style={{
                            fontSize: 11,
                            fontWeight: 700,
                            padding: '3px 10px',
                            borderRadius: 12,
                            background: badge.bg,
                            color: badge.color,
                            border: `1px solid ${badge.border}`,
                          }}>
                            {badge.label}
                          </span>
                        </td>

                        <td style={{ padding: '14px 16px' }}>
                          {st.learning_gap_count > 0 ? (
                            <span style={{
                              fontSize: 11,
                              fontWeight: 700,
                              padding: '2px 8px',
                              borderRadius: 10,
                              background: '#fee2e2',
                              color: '#dc2626',
                            }}>
                              {st.learning_gap_count} gaps diagnosed
                            </span>
                          ) : (
                            <span style={{ color: '#94a3b8', fontSize: 12 }}>None detected</span>
                          )}
                        </td>

                        <td style={{ padding: '14px 16px', textAlign: 'right' }}>
                          <button
                            onClick={() => openStudentDetail(st.id)}
                            style={{
                              padding: '6px 14px',
                              borderRadius: 8,
                              border: '1px solid #cbd5e1',
                              background: 'white',
                              color: '#4f46e5',
                              fontWeight: 600,
                              fontSize: 12,
                              cursor: 'pointer',
                              boxShadow: '0 1px 3px rgba(0,0,0,0.04)',
                            }}
                          >
                            View 360° Profile →
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {studentsData && studentsData.total_count > pageSize && (
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 20, paddingTop: 16, borderTop: '1px solid #e2e8f0' }}>
              <button
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
                style={{
                  padding: '7px 14px',
                  borderRadius: 8,
                  border: '1px solid #cbd5e1',
                  background: page <= 1 ? '#f1f5f9' : 'white',
                  color: page <= 1 ? '#94a3b8' : '#334155',
                  cursor: page <= 1 ? 'not-allowed' : 'pointer',
                  fontSize: 12,
                  fontWeight: 600,
                }}
              >
                ← Previous
              </button>

              <span style={{ fontSize: 13, color: '#64748b' }}>
                Page {page} of {Math.ceil(studentsData.total_count / pageSize)}
              </span>

              <button
                disabled={page >= Math.ceil(studentsData.total_count / pageSize)}
                onClick={() => setPage(page + 1)}
                style={{
                  padding: '7px 14px',
                  borderRadius: 8,
                  border: '1px solid #cbd5e1',
                  background: page >= Math.ceil(studentsData.total_count / pageSize) ? '#f1f5f9' : 'white',
                  color: page >= Math.ceil(studentsData.total_count / pageSize) ? '#94a3b8' : '#334155',
                  cursor: page >= Math.ceil(studentsData.total_count / pageSize) ? 'not-allowed' : 'pointer',
                  fontSize: 12,
                  fontWeight: 600,
                }}
              >
                Next →
              </button>
            </div>
          )}
        </div>

      </div>

      {/* ─── Single-Student 360° Intelligence Modal ───────────────────────── */}
      {selectedStudentId && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(15, 23, 42, 0.65)',
          backdropFilter: 'blur(8px)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 1000,
          padding: 20,
        }}>
          <div style={{
            background: 'white',
            borderRadius: 24,
            width: '100%',
            maxWidth: 960,
            maxHeight: '90vh',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
            border: '1px solid rgba(226,232,240,0.8)',
          }}>
            {/* Modal Header */}
            <div style={{
              padding: '20px 28px',
              borderBottom: '1px solid #e2e8f0',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              background: '#f8fafc',
            }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <span style={{ fontSize: 20 }}>👤</span>
                  <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800, color: '#0f172a' }}>
                    {studentDetail?.academic_profile.full_name || 'Student Intelligence Dossier'}
                  </h2>
                  {studentDetail?.learner_profile && (
                    <span style={{
                      fontSize: 11,
                      fontWeight: 700,
                      padding: '3px 10px',
                      borderRadius: 12,
                      ...getClassificationBadge(studentDetail.learner_profile.classification),
                    }}>
                      {studentDetail.learner_profile.display_label}
                    </span>
                  )}
                </div>
                <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                  USN: {studentDetail?.academic_profile.usn || 'N/A'} • {studentDetail?.academic_profile.branch || 'General'}
                  {studentDetail?.academic_profile.semester ? ` (Sem ${studentDetail.academic_profile.semester})` : ''} • {studentDetail?.academic_profile.email}
                </div>
              </div>

              <button
                onClick={closeStudentDetail}
                style={{
                  background: 'white',
                  border: '1px solid #cbd5e1',
                  borderRadius: 10,
                  width: 32,
                  height: 32,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  cursor: 'pointer',
                  fontSize: 16,
                  color: '#64748b',
                }}
              >
                ✕
              </button>
            </div>

            {/* Modal Navigation Tabs */}
            <div style={{ display: 'flex', borderBottom: '1px solid #e2e8f0', background: 'white', padding: '0 28px' }}>
              {[
                { key: 'overview', label: 'Overview & Progress' },
                { key: 'performance', label: 'Performance Profile' },
                { key: 'gaps', label: `Learning Gaps (${studentDetail?.learning_gaps?.total_gaps || 0})` },
                { key: 'recommendations', label: `Recommendations (${studentDetail?.recommendations?.total_recommendations || 0})` },
              ].map((tab) => (
                <button
                  key={tab.key}
                  onClick={() => setActiveTab(tab.key as any)}
                  style={{
                    padding: '14px 18px',
                    background: 'none',
                    border: 'none',
                    borderBottom: activeTab === tab.key ? '2px solid #4f46e5' : '2px solid transparent',
                    color: activeTab === tab.key ? '#4f46e5' : '#64748b',
                    fontWeight: activeTab === tab.key ? 700 : 500,
                    fontSize: 13,
                    cursor: 'pointer',
                  }}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {/* Modal Body */}
            <div style={{ padding: 28, overflowY: 'auto', flex: 1 }}>
              {detailLoading ? (
                <div style={{ padding: 60, textAlign: 'center', color: '#64748b' }}>
                  Aggregating Phase 33–36 student intelligence signals...
                </div>
              ) : detailError ? (
                <div style={{ padding: 24, background: '#fef2f2', color: '#dc2626', borderRadius: 14 }}>
                  ⚠️ {detailError}
                </div>
              ) : !studentDetail ? null : (
                <>
                  {/* TAB 1: OVERVIEW & PROGRESS */}
                  {activeTab === 'overview' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                      {/* Longitudinal Progress Banner */}
                      <div style={{
                        background: 'linear-gradient(135deg, #f8fafc, #edf2f7)',
                        borderRadius: 18,
                        padding: 20,
                        border: '1px solid #e2e8f0',
                      }}>
                        <div style={{ fontSize: 13, fontWeight: 700, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 12 }}>
                          Longitudinal Learning Trajectory
                        </div>
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 14 }}>
                          <div>
                            <div style={{ fontSize: 12, color: '#64748b' }}>Previous Score</div>
                            <div style={{ fontSize: 20, fontWeight: 800, color: '#0f172a' }}>
                              {studentDetail.progress.previous_score !== null ? `${studentDetail.progress.previous_score}%` : '—'}
                            </div>
                          </div>
                          <div>
                            <div style={{ fontSize: 12, color: '#64748b' }}>Recent Score</div>
                            <div style={{ fontSize: 20, fontWeight: 800, color: '#0f172a' }}>
                              {studentDetail.progress.recent_score !== null ? `${studentDetail.progress.recent_score}%` : '—'}
                            </div>
                          </div>
                          <div>
                            <div style={{ fontSize: 12, color: '#64748b' }}>Score Change</div>
                            <div style={{
                              fontSize: 20,
                              fontWeight: 800,
                              color: (studentDetail.progress.score_change ?? 0) >= 0 ? '#10b981' : '#ef4444'
                            }}>
                              {studentDetail.progress.score_change !== null
                                ? `${studentDetail.progress.score_change > 0 ? '+' : ''}${studentDetail.progress.score_change}%`
                                : '—'}
                            </div>
                          </div>
                          <div>
                            <div style={{ fontSize: 12, color: '#64748b' }}>Total Evaluations</div>
                            <div style={{ fontSize: 16, fontWeight: 700, color: '#1e293b', marginTop: 4 }}>
                              {studentDetail.progress.total_evaluations} attempts
                            </div>
                          </div>
                          <div>
                            <div style={{ fontSize: 12, color: '#64748b' }}>Active Gaps</div>
                            <div style={{ fontSize: 16, fontWeight: 700, color: '#e11d48', marginTop: 4 }}>
                              {studentDetail.progress.active_gaps_count} diagnosed
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* Learner Profile Explainability */}
                      {studentDetail.learner_profile && (
                        <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: 18, padding: 20 }}>
                          <h4 style={{ margin: '0 0 12px 0', fontSize: 15, fontWeight: 700, color: '#0f172a' }}>
                            Explainable Learner Diagnostic
                          </h4>
                          <div style={{ fontSize: 13, color: '#475569', marginBottom: 12 }}>
                            Confidence: <strong>{studentDetail.learner_profile.confidence}</strong> • Data sufficiency: <strong>{studentDetail.learner_profile.data_sufficiency}</strong> ({studentDetail.learner_profile.evidence_count} evidence points)
                          </div>

                          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
                            <div style={{ background: '#f0fdf4', padding: 14, borderRadius: 12, border: '1px solid #bbf7d0' }}>
                              <div style={{ fontSize: 12, fontWeight: 700, color: '#166534', marginBottom: 6 }}>Key Strengths:</div>
                              {studentDetail.learner_profile.strengths.length > 0 ? (
                                <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: '#14532d' }}>
                                  {studentDetail.learner_profile.strengths.map((s, i) => <li key={i}>{s}</li>)}
                                </ul>
                              ) : (
                                <div style={{ fontSize: 12, color: '#64748b' }}>None highlighted yet</div>
                              )}
                            </div>

                            <div style={{ background: '#fffaf0', padding: 14, borderRadius: 12, border: '1px solid #feebc8' }}>
                              <div style={{ fontSize: 12, fontWeight: 700, color: '#9a3412', marginBottom: 6 }}>Supportive Action Items:</div>
                              {studentDetail.learner_profile.areas_needing_attention.length > 0 ? (
                                <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: '#7c2d12' }}>
                                  {studentDetail.learner_profile.areas_needing_attention.map((a, i) => <li key={i}>{a}</li>)}
                                </ul>
                              ) : (
                                <div style={{ fontSize: 12, color: '#64748b' }}>No specific support flags</div>
                              )}
                            </div>
                          </div>

                          {studentDetail.learner_profile.reasons.length > 0 && (
                            <div style={{ marginTop: 14, padding: 12, background: '#f8fafc', borderRadius: 12, border: '1px solid #e2e8f0' }}>
                              <div style={{ fontSize: 12, fontWeight: 700, color: '#334155', marginBottom: 4 }}>Classification Rationale:</div>
                              <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: '#475569' }}>
                                {studentDetail.learner_profile.reasons.map((r, i) => <li key={i}>{r}</li>)}
                              </ul>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}

                  {/* TAB 2: PERFORMANCE PROFILE */}
                  {activeTab === 'performance' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                      {!studentDetail.performance_profile || studentDetail.performance_profile.data_availability === 'none' ? (
                        <div style={{ padding: 40, textAlign: 'center', color: '#94a3b8' }}>
                          No evaluation attempts recorded yet for this student. Metrics will appear once assessments are submitted.
                        </div>
                      ) : (
                        <>
                          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 14 }}>
                            <div style={{ background: '#f8fafc', padding: 16, borderRadius: 14, border: '1px solid #e2e8f0' }}>
                              <div style={{ fontSize: 12, color: '#64748b' }}>Overall Score</div>
                              <div style={{ fontSize: 24, fontWeight: 800, color: '#0f172a' }}>
                                {studentDetail.performance_profile.overall_performance_score ?? '—'}%
                              </div>
                            </div>
                            <div style={{ background: '#f8fafc', padding: 16, borderRadius: 14, border: '1px solid #e2e8f0' }}>
                              <div style={{ fontSize: 12, color: '#64748b' }}>Scheme Alignment</div>
                              <div style={{ fontSize: 24, fontWeight: 800, color: '#0f172a' }}>
                                {studentDetail.performance_profile.scheme_alignment_score ?? '—'}%
                              </div>
                            </div>
                            <div style={{ background: '#f8fafc', padding: 16, borderRadius: 14, border: '1px solid #e2e8f0' }}>
                              <div style={{ fontSize: 12, color: '#64748b' }}>Answer Quality</div>
                              <div style={{ fontSize: 24, fontWeight: 800, color: '#0f172a' }}>
                                {studentDetail.performance_profile.answer_quality_average ?? '—'}%
                              </div>
                            </div>
                            <div style={{ background: '#f8fafc', padding: 16, borderRadius: 14, border: '1px solid #e2e8f0' }}>
                              <div style={{ fontSize: 12, color: '#64748b' }}>Consistency Score</div>
                              <div style={{ fontSize: 24, fontWeight: 800, color: '#0f172a' }}>
                                {studentDetail.performance_profile.consistency_score ?? '—'}%
                              </div>
                            </div>
                          </div>

                          {/* Topic Mastery */}
                          <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: 18, padding: 20 }}>
                            <h4 style={{ margin: '0 0 14px 0', fontSize: 15, fontWeight: 700, color: '#0f172a' }}>
                              Syllabus Topic Performance
                            </h4>
                            {studentDetail.performance_profile.topic_performance.length === 0 ? (
                              <div style={{ color: '#94a3b8', fontSize: 13 }}>No topic-level breakdowns recorded yet.</div>
                            ) : (
                              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                                {studentDetail.performance_profile.topic_performance.map((tp, idx) => (
                                  <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '10px 14px', background: '#f8fafc', borderRadius: 10 }}>
                                    <div>
                                      <span style={{ fontWeight: 600, fontSize: 13, color: '#1e293b' }}>{tp.topic}</span>
                                    </div>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                                      <span style={{ fontSize: 12, color: '#64748b' }}>{tp.questions_attempted} questions</span>
                                      {tp.average_score !== null ? (
                                        <span style={{
                                          fontWeight: 700,
                                          fontSize: 13,
                                          color: tp.average_score >= 70 ? '#059669' : tp.average_score >= 50 ? '#d97706' : '#dc2626'
                                        }}>
                                          {tp.average_score}%
                                        </span>
                                      ) : (
                                        <span style={{ color: '#94a3b8', fontSize: 12 }}>—</span>
                                      )}
                                    </div>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        </>
                      )}
                    </div>
                  )}

                  {/* TAB 3: LEARNING GAPS */}
                  {activeTab === 'gaps' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                      {!studentDetail.learning_gaps || studentDetail.learning_gaps.gaps.length === 0 ? (
                        <div style={{ padding: 40, textAlign: 'center', color: '#059669', background: '#f0fdf4', borderRadius: 16 }}>
                          ✨ No active learning gaps diagnosed! Student is demonstrating balanced performance.
                        </div>
                      ) : (
                        studentDetail.learning_gaps.gaps.map((gap, idx) => (
                          <div key={idx} style={{
                            padding: 18,
                            background: '#ffffff',
                            borderRadius: 16,
                            border: `1px solid ${gap.severity === 'HIGH' ? '#fecaca' : '#fed7aa'}`,
                            boxShadow: '0 2px 8px rgba(0,0,0,0.02)',
                          }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 8 }}>
                              <div>
                                <span style={{
                                  fontSize: 11,
                                  fontWeight: 800,
                                  padding: '3px 8px',
                                  borderRadius: 8,
                                  background: gap.severity === 'HIGH' ? '#fee2e2' : '#ffedd5',
                                  color: gap.severity === 'HIGH' ? '#dc2626' : '#c2410c',
                                  marginRight: 8,
                                }}>
                                  {gap.severity} SEVERITY
                                </span>
                                <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b' }}>
                                  {gap.gap_type_label} • {gap.topic} {gap.module ? `(${gap.module})` : ''}
                                </span>
                              </div>
                              <span style={{ fontSize: 12, color: '#64748b' }}>
                                Priority Score: <strong>{gap.priority_score}</strong>
                              </span>
                            </div>

                            <p style={{ margin: '8px 0', fontSize: 13, color: '#334155', lineHeight: 1.5 }}>
                              {gap.explanation}
                            </p>

                            {gap.evidence.length > 0 && (
                              <div style={{ background: '#f8fafc', padding: 10, borderRadius: 10, marginTop: 8 }}>
                                <div style={{ fontSize: 11, fontWeight: 700, color: '#475569', marginBottom: 4 }}>Evidence Signals:</div>
                                <ul style={{ margin: 0, paddingLeft: 16, fontSize: 12, color: '#64748b' }}>
                                  {gap.evidence.map((ev, ei) => <li key={ei}>{ev}</li>)}
                                </ul>
                              </div>
                            )}
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {/* TAB 4: PERSONALIZED RECOMMENDATIONS */}
                  {activeTab === 'recommendations' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                      {!studentDetail.recommendations || studentDetail.recommendations.recommendations.length === 0 ? (
                        <div style={{ padding: 40, textAlign: 'center', color: '#64748b' }}>
                          No personalized recommendations active at this time.
                        </div>
                      ) : (
                        studentDetail.recommendations.recommendations.map((rec) => (
                          <div key={rec.id} style={{
                            padding: 18,
                            background: '#ffffff',
                            borderRadius: 16,
                            border: '1px solid #e2e8f0',
                            boxShadow: '0 2px 8px rgba(0,0,0,0.02)',
                          }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                              <div>
                                <span style={{
                                  fontSize: 11,
                                  fontWeight: 700,
                                  padding: '2px 8px',
                                  borderRadius: 8,
                                  background: '#e0e7ff',
                                  color: '#4338ca',
                                  marginRight: 8,
                                }}>
                                  Priority {rec.priority} • {rec.recommendation_type.replace(/_/g, ' ')}
                                </span>
                                <h4 style={{ margin: '6px 0 4px 0', fontSize: 15, fontWeight: 700, color: '#0f172a' }}>
                                  {rec.title}
                                </h4>
                              </div>
                              <span style={{ fontSize: 12, color: '#64748b', background: '#f1f5f9', padding: '3px 8px', borderRadius: 8 }}>
                                ⏱️ {rec.estimated_effort}
                              </span>
                            </div>

                            <p style={{ margin: '6px 0 10px 0', fontSize: 13, color: '#475569', lineHeight: 1.5 }}>
                              {rec.reason}
                            </p>

                            {rec.resource && (
                              <div style={{ fontSize: 12, color: '#2563eb', marginBottom: 6 }}>
                                📚 Authorized Resource: <strong>{rec.resource.title}</strong>
                              </div>
                            )}

                            {rec.textbook_evidence?.excerpt && (
                              <div style={{ background: '#f8fafc', borderLeft: '3px solid #6366f1', padding: '8px 12px', fontSize: 12, color: '#334155', fontStyle: 'italic', marginBottom: 8 }}>
                                "{rec.textbook_evidence.excerpt.slice(0, 200)}..."
                              </div>
                            )}

                            <div style={{ fontSize: 12, color: '#059669', fontWeight: 600 }}>
                              🎯 Target Outcome: {rec.expected_outcome}
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  )}
                </>
              )}
            </div>

            {/* Modal Footer */}
            <div style={{ padding: '16px 28px', borderTop: '1px solid #e2e8f0', background: '#f8fafc', display: 'flex', justifyContent: 'flex-end' }}>
              <button
                onClick={closeStudentDetail}
                style={{
                  padding: '9px 20px',
                  borderRadius: 10,
                  border: '1px solid #cbd5e1',
                  background: 'white',
                  color: '#334155',
                  fontSize: 13,
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                Close Dossier
              </button>
            </div>
          </div>
        </div>
      )}

    </AppShell>
  )
}
