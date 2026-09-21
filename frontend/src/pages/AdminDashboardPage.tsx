/**
 * src/pages/AdminDashboardPage.tsx
 * ----------------------------------
 * Phase 41 — Institution & Academic Administration Dashboard.
 *
 * Provides institution-scoped administrative control over:
 * - Academic structure (branches, semesters, sections, academic years)
 * - Student lifecycle and account status management
 * - Faculty & teacher status management
 * - Institution information and configuration
 *
 * Strictly enforces RBAC, institution isolation, zero credential exposure,
 * and supportive academic terminology.
 */

import React, { useCallback, useEffect, useState } from 'react'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import {
  getAdminAcademicOverview,
  getAdminInstitutions,
  getAdminStudents,
  getAdminTeachers,
  getAdminAnalyticsOverview,
  getAdminAnalyticsPerformance,
  getAdminAnalyticsLearningNeeds,
  getAdminAnalyticsInterventions,
  getAdminAnalyticsActivity,
  updateAdminInstitution,
  updateAdminStudentStatus,
  updateAdminTeacherStatus,
  type AdminAcademicOverview,
  type AdminInstitution,
  type AdminStudent,
  type AdminTeacher,
  type AnalyticsOverviewResponse,
  type PerformanceAnalyticsResponse,
  type LearningNeedsAnalyticsResponse,
  type InterventionAnalyticsResponse,
  type AcademicActivityResponse,
} from '../services/api'

type NavFn = (p: string) => void

type AdminTab = 'overview' | 'analytics' | 'students' | 'teachers' | 'institution'

export default function AdminDashboardPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()

  const [activeTab, setActiveTab] = useState<AdminTab>('overview')
  const [loading, setLoading] = useState<boolean>(true)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [successMsg, setSuccessMsg] = useState<string | null>(null)

  // Data states
  const [overview, setOverview] = useState<AdminAcademicOverview | null>(null)
  const [students, setStudents] = useState<AdminStudent[]>([])
  const [teachers, setTeachers] = useState<AdminTeacher[]>([])
  const [institutions, setInstitutions] = useState<AdminInstitution[]>([])

  // Analytics states (Phase 43)
  const [analyticsOverview, setAnalyticsOverview] = useState<AnalyticsOverviewResponse | null>(null)
  const [analyticsPerf, setAnalyticsPerf] = useState<PerformanceAnalyticsResponse | null>(null)
  const [analyticsNeeds, setAnalyticsNeeds] = useState<LearningNeedsAnalyticsResponse | null>(null)
  const [analyticsInterv, setAnalyticsInterv] = useState<InterventionAnalyticsResponse | null>(null)
  const [analyticsActivity, setAnalyticsActivity] = useState<AcademicActivityResponse | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState<boolean>(false)
  const [analyticsSubTab, setAnalyticsSubTab] = useState<'overview' | 'performance' | 'learning_needs' | 'interventions' | 'activity'>('overview')

  // Filter states for analytics
  const [analyticsBranch, setAnalyticsBranch] = useState('')
  const [analyticsSemester, setAnalyticsSemester] = useState<number | ''>('')
  const [analyticsSection, setAnalyticsSection] = useState('')
  const [analyticsYear, setAnalyticsYear] = useState('')
  const [analyticsFromDate, setAnalyticsFromDate] = useState('')
  const [analyticsToDate, setAnalyticsToDate] = useState('')

  // Filter states: Students
  const [studentSearch, setStudentSearch] = useState('')
  const [studentBranch, setStudentBranch] = useState('')
  const [studentSemester, setStudentSemester] = useState<number | ''>('')
  const [studentStatus, setStudentStatus] = useState('')

  // Filter states: Teachers
  const [teacherSearch, setTeacherSearch] = useState('')
  const [teacherStatus, setTeacherStatus] = useState('')
  const [teacherBranch, setTeacherBranch] = useState('')

  // Lifecycle confirmation modal state
  const [statusModal, setStatusModal] = useState<{
    isOpen: boolean
    targetType: 'student' | 'teacher'
    targetId: string
    targetName: string
    currentStatus: string
    newStatus: string
    isSubmitting: boolean
  }>({
    isOpen: false,
    targetType: 'student',
    targetId: '',
    targetName: '',
    currentStatus: '',
    newStatus: '',
    isSubmitting: false,
  })

  // Institution edit modal state
  const [instEditModal, setInstEditModal] = useState<{
    isOpen: boolean
    instId: string
    name: string
    active: boolean
    isSubmitting: boolean
  }>({
    isOpen: false,
    instId: '',
    name: '',
    active: true,
    isSubmitting: false,
  })

  const clearNotifications = () => {
    setErrorMsg(null)
    setSuccessMsg(null)
  }

  // Load Overview & Institution
  const fetchOverviewData = useCallback(async () => {
    try {
      setLoading(true)
      clearNotifications()
      const [ovData, instList] = await Promise.all([
        getAdminAcademicOverview(),
        getAdminInstitutions(),
      ])
      setOverview(ovData)
      setInstitutions(instList)
    } catch (err: any) {
      setErrorMsg('Failed to load academic overview. Please refresh or verify authorization.')
    } finally {
      setLoading(false)
    }
  }, [])

  // Load Analytics (Phase 43)
  const fetchAnalyticsData = useCallback(async () => {
    try {
      setAnalyticsLoading(true)
      clearNotifications()
      const params = {
        branch: analyticsBranch || undefined,
        semester: analyticsSemester !== '' ? Number(analyticsSemester) : undefined,
        section: analyticsSection || undefined,
        academic_year: analyticsYear || undefined,
        from_date: analyticsFromDate || undefined,
        to_date: analyticsToDate || undefined,
      }
      const [ov, perf, needs, interv, act] = await Promise.all([
        getAdminAnalyticsOverview(params),
        getAdminAnalyticsPerformance(params),
        getAdminAnalyticsLearningNeeds(params),
        getAdminAnalyticsInterventions(params),
        getAdminAnalyticsActivity(params),
      ])
      setAnalyticsOverview(ov)
      setAnalyticsPerf(perf)
      setAnalyticsNeeds(needs)
      setAnalyticsInterv(interv)
      setAnalyticsActivity(act)
    } catch (err: any) {
      setErrorMsg('Failed to load system-wide analytics. Please verify filters and authorization.')
    } finally {
      setAnalyticsLoading(false)
    }
  }, [analyticsBranch, analyticsSemester, analyticsSection, analyticsYear, analyticsFromDate, analyticsToDate])

  // Load Students
  const fetchStudentsData = useCallback(async () => {
    try {
      setLoading(true)
      clearNotifications()
      const list = await getAdminStudents({
        search: studentSearch || undefined,
        branch: studentBranch || undefined,
        semester: studentSemester !== '' ? Number(studentSemester) : undefined,
        status: studentStatus || undefined,
      })
      setStudents(list)
    } catch (err: any) {
      setErrorMsg('Failed to load student directory.')
    } finally {
      setLoading(false)
    }
  }, [studentSearch, studentBranch, studentSemester, studentStatus])

  // Load Teachers
  const fetchTeachersData = useCallback(async () => {
    try {
      setLoading(true)
      clearNotifications()
      const list = await getAdminTeachers({
        search: teacherSearch || undefined,
        status: teacherStatus || undefined,
        branch: teacherBranch || undefined,
      })
      setTeachers(list)
    } catch (err: any) {
      setErrorMsg('Failed to load faculty directory.')
    } finally {
      setLoading(false)
    }
  }, [teacherSearch, teacherStatus, teacherBranch])

  useEffect(() => {
    fetchOverviewData()
  }, [fetchOverviewData])

  useEffect(() => {
    if (activeTab === 'students') {
      fetchStudentsData()
    } else if (activeTab === 'teachers') {
      fetchTeachersData()
    } else if (activeTab === 'analytics') {
      fetchAnalyticsData()
    }
  }, [activeTab, fetchStudentsData, fetchTeachersData, fetchAnalyticsData])

  // Handle Lifecycle Status Change Execution
  const handleExecuteStatusChange = async () => {
    if (!statusModal.targetId || !statusModal.newStatus) return
    try {
      setStatusModal(prev => ({ ...prev, isSubmitting: true }))
      if (statusModal.targetType === 'student') {
        await updateAdminStudentStatus(statusModal.targetId, statusModal.newStatus)
        setSuccessMsg(`Student account status updated to ${statusModal.newStatus.toUpperCase()} successfully.`)
        await fetchStudentsData()
      } else {
        await updateAdminTeacherStatus(statusModal.targetId, statusModal.newStatus)
        setSuccessMsg(`Faculty account status updated to ${statusModal.newStatus.toUpperCase()} successfully.`)
        await fetchTeachersData()
      }
      setStatusModal(prev => ({ ...prev, isOpen: false, isSubmitting: false }))
    } catch (err: any) {
      setErrorMsg('Failed to update account lifecycle state. Please ensure appropriate privileges.')
      setStatusModal(prev => ({ ...prev, isSubmitting: false }))
    }
  }

  // Handle Institution Update
  const handleUpdateInstitution = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!instEditModal.instId) return
    try {
      setInstEditModal(prev => ({ ...prev, isSubmitting: true }))
      await updateAdminInstitution(instEditModal.instId, {
        name: instEditModal.name,
        active: instEditModal.active,
      })
      setSuccessMsg('Institution details updated successfully.')
      setInstEditModal(prev => ({ ...prev, isOpen: false, isSubmitting: false }))
      await fetchOverviewData()
    } catch (err: any) {
      setErrorMsg('Failed to update institution information.')
      setInstEditModal(prev => ({ ...prev, isSubmitting: false }))
    }
  }

  const primaryInstitution = institutions.length > 0 ? institutions[0] : null

  return (
    <AppShell active="admin-dashboard" onNav={onNav} title="Academic Administration">
      <div style={{ padding: '24px 32px', maxWidth: 1400, margin: '0 auto', fontFamily: 'Inter,sans-serif' }}>

        {/* ── HEADER & INSTITUTION BADGE ── */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 24, flexWrap: 'wrap', gap: 16 }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
              <h1 style={{ fontSize: 26, fontWeight: 800, color: '#0f172a', margin: 0, letterSpacing: '-0.5px' }}>
                Academic Administration & Governance
              </h1>
              <span style={{
                background: 'linear-gradient(135deg,#6366f1,#8b5cf6)',
                color: 'white',
                padding: '4px 10px',
                borderRadius: 20,
                fontSize: 11,
                fontWeight: 700,
                letterSpacing: '0.4px',
                textTransform: 'uppercase',
              }}>
                {user?.role === 'super_admin' ? 'Super Admin Portal' : 'College Admin Portal'}
              </span>
            </div>
            <p style={{ fontSize: 14, color: '#64748b', margin: 0 }}>
              {overview?.institution_name || primaryInstitution?.name || 'Institution'} • Institution ID: {primaryInstitution?.code || 'SZ'}
            </p>
          </div>

          <div style={{ display: 'flex', gap: 10 }}>
            <button
              onClick={() => {
                fetchOverviewData()
                if (activeTab === 'students') fetchStudentsData()
                if (activeTab === 'teachers') fetchTeachersData()
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                padding: '9px 16px',
                borderRadius: 10,
                border: '1px solid #cbd5e1',
                background: '#ffffff',
                color: '#334155',
                fontSize: 13,
                fontWeight: 600,
                cursor: 'pointer',
                boxShadow: '0 1px 2px rgba(0,0,0,0.05)',
              }}
            >
              🔄 Refresh Data
            </button>
          </div>
        </div>

        {/* ── NOTIFICATION BANNERS ── */}
        {errorMsg && (
          <div style={{
            padding: '12px 16px',
            marginBottom: 20,
            borderRadius: 10,
            background: '#fef2f2',
            border: '1px solid #fecaca',
            color: '#b91c1c',
            fontSize: 13.5,
            fontWeight: 500,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}>
            <span>⚠️ {errorMsg}</span>
            <button onClick={() => setErrorMsg(null)} style={{ border: 'none', background: 'none', color: '#b91c1c', cursor: 'pointer', fontWeight: 700 }}>✕</button>
          </div>
        )}

        {successMsg && (
          <div style={{
            padding: '12px 16px',
            marginBottom: 20,
            borderRadius: 10,
            background: '#ecfdf5',
            border: '1px solid #a7f3d0',
            color: '#047857',
            fontSize: 13.5,
            fontWeight: 500,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}>
            <span>✅ {successMsg}</span>
            <button onClick={() => setSuccessMsg(null)} style={{ border: 'none', background: 'none', color: '#047857', cursor: 'pointer', fontWeight: 700 }}>✕</button>
          </div>
        )}

        {/* ── NAVIGATION TABS ── */}
        <div style={{ display: 'flex', gap: 6, borderBottom: '1px solid #e2e8f0', marginBottom: 28, overflowX: 'auto' }}>
          {[
            { id: 'overview', label: '📊 Overview & Academic Structure' },
            { id: 'analytics', label: '📈 System-Wide Analytics' },
            { id: 'students', label: '🎓 Student Management' },
            { id: 'teachers', label: '👨‍🏫 Teacher Management' },
            { id: 'institution', label: '🏛️ Institution Information' },
          ].map(tab => {
            const isActive = activeTab === tab.id
            return (
              <button
                key={tab.id}
                onClick={() => { setActiveTab(tab.id as AdminTab); clearNotifications() }}
                style={{
                  padding: '12px 20px',
                  fontSize: 14,
                  fontWeight: isActive ? 700 : 500,
                  color: isActive ? '#4f46e5' : '#64748b',
                  background: 'transparent',
                  border: 'none',
                  borderBottom: isActive ? '3px solid #4f46e5' : '3px solid transparent',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                  marginBottom: -1,
                }}
              >
                {tab.label}
              </button>
            )
          })}
        </div>

        {/* ── LOADING SPINNER ── */}
        {loading && (
          <div style={{ padding: '60px 0', textAlign: 'center', color: '#6366f1' }}>
            <div style={{ display: 'inline-block', width: 36, height: 36, border: '3px solid rgba(99,102,241,0.2)', borderTopColor: '#6366f1', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
            <p style={{ fontSize: 14, color: '#64748b', marginTop: 12 }}>Loading administrative intelligence...</p>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 1: OVERVIEW & ACADEMIC STRUCTURE                             */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {!loading && activeTab === 'overview' && (
          <div>
            {/* Section A: KPI Stat Cards */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 16, marginBottom: 28 }}>
              <div style={{ background: '#ffffff', borderRadius: 14, padding: '20px 24px', boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #f1f5f9' }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>Total Students</span>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, marginTop: 8 }}>
                  <span style={{ fontSize: 32, fontWeight: 800, color: '#0f172a' }}>{overview?.total_students ?? 0}</span>
                  <span style={{ fontSize: 13, color: '#10b981', fontWeight: 600 }}>Enrolled: {overview?.student_counts?.total ?? overview?.total_students ?? 0}</span>
                </div>
                <p style={{ fontSize: 12, color: '#94a3b8', margin: '4px 0 0' }}>Enrolled academic profiles</p>
              </div>

              <div style={{ background: '#ffffff', borderRadius: 14, padding: '20px 24px', boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #f1f5f9' }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>Total Teachers</span>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, marginTop: 8 }}>
                  <span style={{ fontSize: 32, fontWeight: 800, color: '#0f172a' }}>{overview?.total_teachers ?? 0}</span>
                  <span style={{ fontSize: 13, color: '#6366f1', fontWeight: 600 }}>Faculty Members</span>
                </div>
                <p style={{ fontSize: 12, color: '#94a3b8', margin: '4px 0 0' }}>Verified academic instructors</p>
              </div>

              <div style={{ background: '#ffffff', borderRadius: 14, padding: '20px 24px', boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #f1f5f9' }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>Active Platform Users</span>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, marginTop: 8 }}>
                  <span style={{ fontSize: 32, fontWeight: 800, color: '#10b981' }}>{overview?.total_active_users ?? 0}</span>
                  <span style={{ fontSize: 12, color: '#64748b' }}>Accounts Active</span>
                </div>
                <p style={{ fontSize: 12, color: '#94a3b8', margin: '4px 0 0' }}>Engaged in academic learning</p>
              </div>

              <div style={{ background: '#ffffff', borderRadius: 14, padding: '20px 24px', boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #f1f5f9' }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>Pending / Verification</span>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, marginTop: 8 }}>
                  <span style={{ fontSize: 32, fontWeight: 800, color: (overview?.pending_verification_accounts ?? 0) > 0 ? '#f59e0b' : '#64748b' }}>
                    {overview?.pending_verification_accounts ?? 0}
                  </span>
                  <span style={{ fontSize: 12, color: '#64748b' }}>Requires Attention</span>
                </div>
                <p style={{ fontSize: 12, color: '#94a3b8', margin: '4px 0 0' }}>Invited or awaiting verification</p>
              </div>
            </div>

            {/* Section B: Academic Structure Details */}
            <div style={{ background: '#ffffff', borderRadius: 16, padding: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #e2e8f0' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
                <div>
                  <h2 style={{ fontSize: 18, fontWeight: 700, color: '#0f172a', margin: 0 }}>Institution Academic Structure</h2>
                  <p style={{ fontSize: 13, color: '#64748b', margin: '4px 0 0' }}>Dynamically derived from active student and faculty registrations</p>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 20 }}>
                {/* Branches */}
                <div style={{ background: '#f8fafc', padding: 18, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
                    <span style={{ fontSize: 18 }}>🏢</span>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#1e293b', margin: 0 }}>Academic Branches ({overview?.branches?.length ?? 0})</h3>
                  </div>
                  {overview?.branches && overview.branches.length > 0 ? (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      {overview.branches.map(b => (
                        <div key={b} style={{ background: '#ffffff', border: '1px solid #cbd5e1', padding: '6px 12px', borderRadius: 8, fontSize: 12.5, fontWeight: 600, color: '#334155' }}>
                          {b} <span style={{ color: '#6366f1', marginLeft: 4 }}>({overview.student_counts?.by_branch?.[b] ?? 0} students)</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic', margin: 0 }}>No branches recorded yet.</p>
                  )}
                </div>

                {/* Semesters */}
                <div style={{ background: '#f8fafc', padding: 18, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
                    <span style={{ fontSize: 18 }}>📅</span>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#1e293b', margin: 0 }}>Active Semesters ({overview?.semesters?.length ?? 0})</h3>
                  </div>
                  {overview?.semesters && overview.semesters.length > 0 ? (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      {overview.semesters.map(sm => (
                        <div key={sm} style={{ background: '#ffffff', border: '1px solid #cbd5e1', padding: '6px 12px', borderRadius: 8, fontSize: 12.5, fontWeight: 600, color: '#334155' }}>
                          Semester {sm} <span style={{ color: '#0ea5e9', marginLeft: 4 }}>({overview.student_counts?.by_semester?.[`Semester ${sm}`] ?? 0})</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic', margin: 0 }}>No semester data recorded.</p>
                  )}
                </div>

                {/* Sections */}
                <div style={{ background: '#f8fafc', padding: 18, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
                    <span style={{ fontSize: 18 }}>🔤</span>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#1e293b', margin: 0 }}>Active Sections ({overview?.sections?.length ?? 0})</h3>
                  </div>
                  {overview?.sections && overview.sections.length > 0 ? (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      {overview.sections.map(sec => (
                        <div key={sec} style={{ background: '#ffffff', border: '1px solid #cbd5e1', padding: '6px 12px', borderRadius: 8, fontSize: 12.5, fontWeight: 600, color: '#334155' }}>
                          Section {sec}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic', margin: 0 }}>No section assignments registered.</p>
                  )}
                </div>

                {/* Academic Years */}
                <div style={{ background: '#f8fafc', padding: 18, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
                    <span style={{ fontSize: 18 }}>🎓</span>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#1e293b', margin: 0 }}>Academic Years ({overview?.academic_years?.length ?? 0})</h3>
                  </div>
                  {overview?.academic_years && overview.academic_years.length > 0 ? (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      {overview.academic_years.map(y => (
                        <div key={y} style={{ background: '#ffffff', border: '1px solid #cbd5e1', padding: '6px 12px', borderRadius: 8, fontSize: 12.5, fontWeight: 600, color: '#334155' }}>
                          {y}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic', margin: 0 }}>No academic years recorded.</p>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 2: SYSTEM-WIDE ANALYTICS (PHASE 43)                          */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {!loading && activeTab === 'analytics' && (
          <div>
            {/* Filter Bar */}
            <div style={{ background: '#ffffff', borderRadius: 16, padding: '18px 20px', marginBottom: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #e2e8f0' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, flexWrap: 'wrap', gap: 10 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <span style={{ fontSize: 16 }}>🔍</span>
                  <span style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>Analytics Filters & Scope</span>
                  <span style={{ fontSize: 11, color: '#64748b', background: '#f1f5f9', padding: '2px 8px', borderRadius: 6 }}>Institution Isolated</span>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button
                    onClick={() => {
                      setAnalyticsBranch('')
                      setAnalyticsSemester('')
                      setAnalyticsSection('')
                      setAnalyticsYear('')
                      setAnalyticsFromDate('')
                      setAnalyticsToDate('')
                    }}
                    style={{ padding: '6px 12px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 12, fontWeight: 600, color: '#64748b', cursor: 'pointer' }}
                  >
                    Reset Filters
                  </button>
                  <button
                    onClick={fetchAnalyticsData}
                    style={{ padding: '6px 14px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 12, fontWeight: 600, cursor: 'pointer' }}
                  >
                    Apply Filters
                  </button>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 10 }}>
                <select
                  value={analyticsBranch}
                  onChange={e => setAnalyticsBranch(e.target.value)}
                  style={{ padding: '8px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12.5 }}
                >
                  <option value="">All Branches</option>
                  {overview?.branches?.map(b => <option key={b} value={b}>{b}</option>)}
                </select>

                <select
                  value={analyticsSemester}
                  onChange={e => setAnalyticsSemester(e.target.value ? Number(e.target.value) : '')}
                  style={{ padding: '8px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12.5 }}
                >
                  <option value="">All Semesters</option>
                  {overview?.semesters?.map(s => <option key={s} value={s}>Semester {s}</option>)}
                </select>

                <input
                  type="text"
                  placeholder="Section (e.g. A)"
                  value={analyticsSection}
                  onChange={e => setAnalyticsSection(e.target.value)}
                  style={{ padding: '8px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12.5 }}
                />

                <input
                  type="text"
                  placeholder="Academic Year (2024-2025)"
                  value={analyticsYear}
                  onChange={e => setAnalyticsYear(e.target.value)}
                  style={{ padding: '8px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12.5 }}
                />

                <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                  <span style={{ fontSize: 11, color: '#64748b' }}>From:</span>
                  <input
                    type="date"
                    value={analyticsFromDate}
                    onChange={e => setAnalyticsFromDate(e.target.value)}
                    style={{ padding: '6px 8px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, width: '100%' }}
                  />
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                  <span style={{ fontSize: 11, color: '#64748b' }}>To:</span>
                  <input
                    type="date"
                    value={analyticsToDate}
                    onChange={e => setAnalyticsToDate(e.target.value)}
                    style={{ padding: '6px 8px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, width: '100%' }}
                  />
                </div>
              </div>
            </div>

            {/* Sub-Navigation Tabs for Analytics Dimensions */}
            <div style={{ display: 'flex', gap: 8, marginBottom: 20, flexWrap: 'wrap' }}>
              {[
                { id: 'overview', label: '🏢 Institution Overview' },
                { id: 'performance', label: '📊 Performance & Trajectory' },
                { id: 'learning_needs', label: '🧩 Learning Needs' },
                { id: 'interventions', label: '🤝 Interventions & Outcomes' },
                { id: 'activity', label: '⚡ Academic Activity' },
              ].map(sub => {
                const isSubActive = analyticsSubTab === sub.id
                return (
                  <button
                    key={sub.id}
                    onClick={() => setAnalyticsSubTab(sub.id as any)}
                    style={{
                      padding: '8px 16px',
                      borderRadius: 10,
                      border: isSubActive ? '1px solid #4f46e5' : '1px solid #e2e8f0',
                      background: isSubActive ? '#4f46e5' : '#ffffff',
                      color: isSubActive ? '#ffffff' : '#475569',
                      fontSize: 13,
                      fontWeight: 600,
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                      boxShadow: isSubActive ? '0 2px 6px rgba(79,70,229,0.25)' : 'none',
                    }}
                  >
                    {sub.label}
                  </button>
                )
              })}
            </div>

            {analyticsLoading && (
              <div style={{ padding: '40px 0', textAlign: 'center', color: '#6366f1' }}>
                <div style={{ display: 'inline-block', width: 28, height: 28, border: '3px solid rgba(99,102,241,0.2)', borderTopColor: '#6366f1', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
                <p style={{ fontSize: 13, color: '#64748b', marginTop: 10 }}>Aggregating system-wide analytics...</p>
              </div>
            )}

            {/* SUB-SECTION 1: OVERVIEW */}
            {!analyticsLoading && analyticsSubTab === 'overview' && analyticsOverview && (
              <div>
                {/* Phase 48: Data Quality & Evidence Coverage Banner */}
                {analyticsOverview.data_coverage && (
                  <div style={{
                    background: '#ffffff',
                    borderRadius: 16,
                    padding: 20,
                    border: '1px solid #e2e8f0',
                    marginBottom: 20,
                    boxShadow: '0 2px 6px rgba(0,0,0,0.03)',
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12, marginBottom: 14 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <span style={{ fontSize: 16 }}>📊</span>
                        <div>
                          <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>Analytics Data Coverage & Evidence Quality</div>
                          <div style={{ fontSize: 12, color: '#64748b' }}>Deterministic completeness evaluation across cohort evaluations</div>
                        </div>
                      </div>
                      <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                        <span style={{
                          padding: '4px 10px',
                          borderRadius: 8,
                          fontSize: 11.5,
                          fontWeight: 700,
                          background:
                            analyticsOverview.data_coverage.data_completeness_status === 'HIGH_COVERAGE' ? '#f3e8ff' :
                            analyticsOverview.data_coverage.data_completeness_status === 'SUFFICIENT_DATA' ? '#ecfdf5' :
                            analyticsOverview.data_coverage.data_completeness_status === 'LIMITED_DATA' ? '#eff6ff' :
                            analyticsOverview.data_coverage.data_completeness_status === 'INSUFFICIENT_DATA' ? '#fffbeb' : '#f1f5f9',
                          color:
                            analyticsOverview.data_coverage.data_completeness_status === 'HIGH_COVERAGE' ? '#7e22ce' :
                            analyticsOverview.data_coverage.data_completeness_status === 'SUFFICIENT_DATA' ? '#047857' :
                            analyticsOverview.data_coverage.data_completeness_status === 'LIMITED_DATA' ? '#1d4ed8' :
                            analyticsOverview.data_coverage.data_completeness_status === 'INSUFFICIENT_DATA' ? '#b45309' : '#475569',
                          border: '1px solid currentColor',
                        }}>
                          Status: {analyticsOverview.data_coverage.data_completeness_status.replace(/_/g, ' ')}
                        </span>
                        <span style={{
                          padding: '4px 10px',
                          borderRadius: 8,
                          fontSize: 11.5,
                          fontWeight: 700,
                          background:
                            analyticsOverview.data_coverage.analytics_confidence === 'HIGH' ? '#ecfdf5' :
                            analyticsOverview.data_coverage.analytics_confidence === 'MEDIUM' ? '#eff6ff' :
                            analyticsOverview.data_coverage.analytics_confidence === 'LOW' ? '#fffbeb' : '#fef2f2',
                          color:
                            analyticsOverview.data_coverage.analytics_confidence === 'HIGH' ? '#047857' :
                            analyticsOverview.data_coverage.analytics_confidence === 'MEDIUM' ? '#1d4ed8' :
                            analyticsOverview.data_coverage.analytics_confidence === 'LOW' ? '#b45309' : '#b91c1c',
                        }}>
                          Confidence: {analyticsOverview.data_coverage.analytics_confidence}
                        </span>
                      </div>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 12 }}>
                      <div style={{ padding: '10px 14px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Cohort Coverage</div>
                        <div style={{ fontSize: 18, fontWeight: 800, color: '#0f172a', marginTop: 2 }}>
                          {analyticsOverview.data_coverage.evaluation_coverage_percentage}%
                        </div>
                        <div style={{ fontSize: 10.5, color: '#94a3b8' }}>
                          {analyticsOverview.data_coverage.students_with_evaluations} / {analyticsOverview.data_coverage.total_students} students
                        </div>
                      </div>
                      <div style={{ padding: '10px 14px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Evaluation Observations</div>
                        <div style={{ fontSize: 18, fontWeight: 800, color: '#0f172a', marginTop: 2 }}>
                          {analyticsOverview.data_coverage.evaluation_count}
                        </div>
                        <div style={{ fontSize: 10.5, color: '#94a3b8' }}>
                          Submitted answer attempts
                        </div>
                      </div>
                      <div style={{ padding: '10px 14px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Observation Time Window</div>
                        <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginTop: 4 }}>
                          {analyticsOverview.data_coverage.time_span_days !== null && analyticsOverview.data_coverage.time_span_days !== undefined
                            ? `${analyticsOverview.data_coverage.time_span_days} days`
                            : 'No span'}
                        </div>
                        <div style={{ fontSize: 10.5, color: '#94a3b8' }}>
                          {analyticsOverview.data_coverage.earliest_evaluation_date ? new Date(analyticsOverview.data_coverage.earliest_evaluation_date).toLocaleDateString() : '—'} to {analyticsOverview.data_coverage.latest_evaluation_date ? new Date(analyticsOverview.data_coverage.latest_evaluation_date).toLocaleDateString() : '—'}
                        </div>
                      </div>
                      <div style={{ padding: '10px 14px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Min Sample Threshold</div>
                        <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginTop: 4 }}>
                          &ge; {analyticsOverview.data_coverage.minimum_sample_threshold} attempts
                        </div>
                        <div style={{ fontSize: 10.5, color: '#94a3b8' }}>Required for trend calculation</div>
                      </div>
                    </div>

                    <div style={{ marginTop: 12, fontSize: 12, color: '#475569', background: '#f8fafc', padding: '8px 12px', borderRadius: 8, border: '1px solid #e2e8f0' }}>
                      ℹ️ <strong>Evidence Rationale:</strong> {analyticsOverview.data_coverage.confidence_rationale}
                    </div>
                  </div>
                )}

                {/* KPI Overview Grid */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 14, marginBottom: 24 }}>
                  <div style={{ background: '#ffffff', borderRadius: 14, padding: 18, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Total Students</div>
                    <div style={{ fontSize: 28, fontWeight: 800, color: '#0f172a', marginTop: 6 }}>{analyticsOverview.total_students}</div>
                    <div style={{ fontSize: 12, color: '#10b981', marginTop: 4 }}>✓ Enrolled in cohort</div>
                  </div>

                  <div style={{ background: '#ffffff', borderRadius: 14, padding: 18, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Total Teachers</div>
                    <div style={{ fontSize: 28, fontWeight: 800, color: '#0f172a', marginTop: 6 }}>{analyticsOverview.total_teachers}</div>
                    <div style={{ fontSize: 12, color: '#6366f1', marginTop: 4 }}>👥 Academic Faculty</div>
                  </div>

                  <div style={{ background: '#ffffff', borderRadius: 14, padding: 18, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Sufficient Data</div>
                    <div style={{ fontSize: 28, fontWeight: 800, color: '#059669', marginTop: 6 }}>{analyticsOverview.students_with_sufficient_data}</div>
                    <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>≥ 2 evaluated attempts</div>
                  </div>

                  <div style={{ background: '#ffffff', borderRadius: 14, padding: 18, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Insufficient Data</div>
                    <div style={{ fontSize: 28, fontWeight: 800, color: '#d97706', marginTop: 6 }}>{analyticsOverview.students_with_insufficient_data}</div>
                    <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>Diagnostic evaluations needed</div>
                  </div>

                  <div style={{ background: '#ffffff', borderRadius: 14, padding: 18, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Average Performance</div>
                    <div style={{ fontSize: 28, fontWeight: 800, color: analyticsOverview.average_overall_performance !== null ? '#4f46e5' : '#94a3b8', marginTop: 6 }}>
                      {analyticsOverview.average_overall_performance !== null ? `${analyticsOverview.average_overall_performance}%` : '—'}
                    </div>
                    <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                      {analyticsOverview.average_overall_performance !== null ? 'Cohort mean score' : 'Insufficient data'}
                    </div>
                  </div>
                </div>

                {/* Distributions: Learner Classification & Trajectory */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: 18, marginBottom: 24 }}>
                  {/* Learner Classification */}
                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 16px' }}>Learner Classification Distribution</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                      {[
                        { key: 'high_performing', label: 'High Performing', count: analyticsOverview.learner_classification_distribution.high_performing, color: '#059669', bg: '#ecfdf5' },
                        { key: 'good', label: 'Good', count: analyticsOverview.learner_classification_distribution.good, color: '#2563eb', bg: '#eff6ff' },
                        { key: 'developing', label: 'Developing', count: analyticsOverview.learner_classification_distribution.developing, color: '#d97706', bg: '#fffbeb' },
                        { key: 'needs_improvement', label: 'Needs Support', count: analyticsOverview.learner_classification_distribution.needs_improvement, color: '#dc2626', bg: '#fef2f2' },
                        { key: 'insufficient_data', label: 'Insufficient Data', count: analyticsOverview.learner_classification_distribution.insufficient_data, color: '#64748b', bg: '#f8fafc' },
                      ].map(item => {
                        const total = analyticsOverview.total_students || 1
                        const pct = Math.round((item.count / total) * 100)
                        return (
                          <div key={item.key}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 4 }}>
                              <span style={{ fontWeight: 600, color: item.color }}>{item.label}</span>
                              <span style={{ fontWeight: 700, color: '#0f172a' }}>{item.count} ({pct}%)</span>
                            </div>
                            <div style={{ width: '100%', height: 8, borderRadius: 4, background: '#f1f5f9', overflow: 'hidden' }}>
                              <div style={{ width: `${pct}%`, height: '100%', borderRadius: 4, background: item.color }} />
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>

                  {/* Performance Trajectory */}
                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 16px' }}>Performance Trajectory Distribution</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                      {[
                        { key: 'improving', label: '↑ Improving', count: analyticsOverview.performance_trajectory_distribution.improving, color: '#059669' },
                        { key: 'stable', label: '→ Stable', count: analyticsOverview.performance_trajectory_distribution.stable, color: '#2563eb' },
                        { key: 'declining', label: '↓ Declining', count: analyticsOverview.performance_trajectory_distribution.declining, color: '#dc2626' },
                        { key: 'insufficient_data', label: '• Insufficient Data', count: analyticsOverview.performance_trajectory_distribution.insufficient_data, color: '#64748b' },
                      ].map(item => {
                        const total = analyticsOverview.total_students || 1
                        const pct = Math.round((item.count / total) * 100)
                        return (
                          <div key={item.key}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 4 }}>
                              <span style={{ fontWeight: 600, color: item.color }}>{item.label}</span>
                              <span style={{ fontWeight: 700, color: '#0f172a' }}>{item.count} ({pct}%)</span>
                            </div>
                            <div style={{ width: '100%', height: 8, borderRadius: 4, background: '#f1f5f9', overflow: 'hidden' }}>
                              <div style={{ width: `${pct}%`, height: '100%', borderRadius: 4, background: item.color }} />
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                </div>

                {/* Notification Stats Card */}
                <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                  <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 14px' }}>🔔 Academic Alert & Notification Volume</h3>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 12 }}>
                    <div style={{ padding: 14, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 11, color: '#64748b', fontWeight: 600, textTransform: 'uppercase' }}>Total Alerts</div>
                      <div style={{ fontSize: 22, fontWeight: 800, color: '#0f172a', marginTop: 4 }}>{analyticsOverview.notification_statistics.total}</div>
                    </div>
                    <div style={{ padding: 14, borderRadius: 10, background: '#eff6ff', border: '1px solid #bfdbfe' }}>
                      <div style={{ fontSize: 11, color: '#1d4ed8', fontWeight: 600, textTransform: 'uppercase' }}>Unread</div>
                      <div style={{ fontSize: 22, fontWeight: 800, color: '#1d4ed8', marginTop: 4 }}>{analyticsOverview.notification_statistics.unread}</div>
                    </div>
                    <div style={{ padding: 14, borderRadius: 10, background: '#fef2f2', border: '1px solid #fecaca' }}>
                      <div style={{ fontSize: 11, color: '#b91c1c', fontWeight: 600, textTransform: 'uppercase' }}>High Priority</div>
                      <div style={{ fontSize: 22, fontWeight: 800, color: '#b91c1c', marginTop: 4 }}>{analyticsOverview.notification_statistics.high_severity}</div>
                    </div>
                    <div style={{ padding: 14, borderRadius: 10, background: '#fffbeb', border: '1px solid #fde68a' }}>
                      <div style={{ fontSize: 11, color: '#b45309', fontWeight: 600, textTransform: 'uppercase' }}>Medium Priority</div>
                      <div style={{ fontSize: 22, fontWeight: 800, color: '#b45309', marginTop: 4 }}>{analyticsOverview.notification_statistics.medium_severity}</div>
                    </div>
                    <div style={{ padding: 14, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 11, color: '#475569', fontWeight: 600, textTransform: 'uppercase' }}>Informational</div>
                      <div style={{ fontSize: 22, fontWeight: 800, color: '#475569', marginTop: 4 }}>{analyticsOverview.notification_statistics.info_severity}</div>
                    </div>
                  </div>
                </div>

                {/* Attention & High Performing Lists */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: 18 }}>
                  {/* Needing Support */}
                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#dc2626', margin: '0 0 12px' }}>⚠️ Students Needing Academic Support ({analyticsOverview.students_needing_attention.length})</h3>
                    {analyticsOverview.students_needing_attention.length === 0 ? (
                      <p style={{ fontSize: 13, color: '#64748b', fontStyle: 'italic' }}>No students currently flagged for academic support.</p>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        {analyticsOverview.students_needing_attention.slice(0, 6).map(s => (
                          <div key={s.student_id} style={{ padding: 10, borderRadius: 10, background: '#fef2f2', border: '1px solid #fecaca', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <div>
                              <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>{s.full_name} ({s.usn || 'N/A'})</div>
                              <div style={{ fontSize: 11.5, color: '#b91c1c' }}>{s.recommendation}</div>
                            </div>
                            <span style={{ fontSize: 12, fontWeight: 700, color: '#dc2626' }}>{s.average_score}%</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* High Performing */}
                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#059669', margin: '0 0 12px' }}>🌟 High Performing Students ({analyticsOverview.high_performing_students.length})</h3>
                    {analyticsOverview.high_performing_students.length === 0 ? (
                      <p style={{ fontSize: 13, color: '#64748b', fontStyle: 'italic' }}>No students currently in the high mastery bracket.</p>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        {analyticsOverview.high_performing_students.slice(0, 6).map(s => (
                          <div key={s.student_id} style={{ padding: 10, borderRadius: 10, background: '#ecfdf5', border: '1px solid #a7f3d0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <div>
                              <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>{s.full_name} ({s.usn || 'N/A'})</div>
                              <div style={{ fontSize: 11.5, color: '#047857' }}>{s.enrichment_opportunity}</div>
                            </div>
                            <span style={{ fontSize: 12, fontWeight: 700, color: '#059669' }}>{s.average_score}%</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* SUB-SECTION 2: PERFORMANCE */}
            {!analyticsLoading && analyticsSubTab === 'performance' && analyticsPerf && (
              <div>
                {/* Score Band Distributions */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))', gap: 18, marginBottom: 24 }}>
                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 14px' }}>Overall Performance Distribution</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                      {Object.entries(analyticsPerf.overall_performance_distribution).map(([band, count]) => (
                        <div key={band} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                          <span style={{ width: 110, fontSize: 12.5, fontWeight: 600, color: '#475569' }}>Score {band}:</span>
                          <div style={{ flex: 1, height: 10, borderRadius: 5, background: '#f1f5f9', overflow: 'hidden' }}>
                            <div style={{ width: `${Math.min(100, (count / Math.max(1, analyticsOverview?.total_students || 1)) * 100)}%`, height: '100%', background: band === 'insufficient_data' ? '#94a3b8' : '#6366f1', borderRadius: 5 }} />
                          </div>
                          <span style={{ width: 35, textAlign: 'right', fontSize: 12.5, fontWeight: 700, color: '#0f172a' }}>{count}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 14px' }}>Recent Evaluation Score Distribution</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                      {Object.entries(analyticsPerf.recent_performance_distribution).map(([band, count]) => (
                        <div key={band} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                          <span style={{ width: 110, fontSize: 12.5, fontWeight: 600, color: '#475569' }}>Score {band}:</span>
                          <div style={{ flex: 1, height: 10, borderRadius: 5, background: '#f1f5f9', overflow: 'hidden' }}>
                            <div style={{ width: `${Math.min(100, (count / Math.max(1, analyticsOverview?.total_students || 1)) * 100)}%`, height: '100%', background: band === 'insufficient_data' ? '#94a3b8' : '#06b6d4', borderRadius: 5 }} />
                          </div>
                          <span style={{ width: 35, textAlign: 'right', fontSize: 12.5, fontWeight: 700, color: '#0f172a' }}>{count}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Topic Mastery Table */}
                <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                  <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 14px' }}>Topic Mastery Breakdown ({analyticsPerf.topic_performance.length})</h3>
                  {analyticsPerf.topic_performance.length === 0 ? (
                    <p style={{ fontSize: 13, color: '#64748b', fontStyle: 'italic' }}>No evaluated topic data available for this cohort.</p>
                  ) : (
                    <div style={{ overflowX: 'auto' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: 13 }}>
                        <thead>
                          <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontWeight: 600 }}>
                            <th style={{ padding: '10px 12px' }}>Topic</th>
                            <th style={{ padding: '10px 12px' }}>Average Score</th>
                            <th style={{ padding: '10px 12px' }}>Attempts Evaluated</th>
                            <th style={{ padding: '10px 12px' }}>Mastery Level</th>
                          </tr>
                        </thead>
                        <tbody>
                          {analyticsPerf.topic_performance.map((tp, idx) => (
                            <tr key={idx} style={{ borderBottom: '1px solid #f1f5f9' }}>
                              <td style={{ padding: '10px 12px', fontWeight: 600, color: '#0f172a' }}>{tp.topic}</td>
                              <td style={{ padding: '10px 12px', fontWeight: 700, color: tp.average_score >= 70 ? '#059669' : tp.average_score >= 50 ? '#d97706' : '#dc2626' }}>{tp.average_score}%</td>
                              <td style={{ padding: '10px 12px', color: '#64748b' }}>{tp.attempt_count}</td>
                              <td style={{ padding: '10px 12px' }}>
                                <span style={{
                                  padding: '3px 8px', borderRadius: 6, fontSize: 11, fontWeight: 700,
                                  background: tp.mastery_level === 'High' ? '#ecfdf5' : tp.mastery_level === 'Moderate' ? '#fffbeb' : '#fef2f2',
                                  color: tp.mastery_level === 'High' ? '#047857' : tp.mastery_level === 'Moderate' ? '#b45309' : '#b91c1c',
                                }}>
                                  {tp.mastery_level}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>

                {/* Phase 48: Longitudinal Cohort Performance Progression */}
                <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
                    <div>
                      <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: 0 }}>📈 Longitudinal Cohort Performance Progression</h3>
                      <p style={{ fontSize: 12.5, color: '#64748b', margin: '4px 0 0' }}>Multi-period time trends derived from verified evaluation attempts</p>
                    </div>
                    {analyticsPerf.longitudinal_status && (
                      <span style={{
                        padding: '3px 8px', borderRadius: 6, fontSize: 11, fontWeight: 700,
                        background: analyticsPerf.longitudinal_status === 'SUFFICIENT_DATA' ? '#ecfdf5' : '#f1f5f9',
                        color: analyticsPerf.longitudinal_status === 'SUFFICIENT_DATA' ? '#047857' : '#64748b',
                      }}>
                        {analyticsPerf.longitudinal_status.replace(/_/g, ' ')}
                      </span>
                    )}
                  </div>

                  {!analyticsPerf.longitudinal_trends || analyticsPerf.longitudinal_trends.length < 2 ? (
                    <div style={{ padding: '14px 16px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0', fontSize: 13, color: '#64748b' }}>
                      ℹ️ {analyticsPerf.longitudinal_rationale || "At least 2 distinct evaluation periods are required to compute a longitudinal trend without misleading single-point lines."}
                    </div>
                  ) : (
                    <div style={{ overflowX: 'auto' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: 13 }}>
                        <thead>
                          <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontWeight: 600 }}>
                            <th style={{ padding: '10px 12px' }}>Period</th>
                            <th style={{ padding: '10px 12px' }}>Window Dates</th>
                            <th style={{ padding: '10px 12px' }}>Evaluations</th>
                            <th style={{ padding: '10px 12px' }}>Active Students</th>
                            <th style={{ padding: '10px 12px' }}>Average Score</th>
                            <th style={{ padding: '10px 12px' }}>Score Range</th>
                          </tr>
                        </thead>
                        <tbody>
                          {analyticsPerf.longitudinal_trends.map((pt) => (
                            <tr key={pt.period} style={{ borderBottom: '1px solid #f1f5f9' }}>
                              <td style={{ padding: '10px 12px', fontWeight: 700, color: '#0f172a' }}>{pt.period}</td>
                              <td style={{ padding: '10px 12px', color: '#64748b', fontSize: 12 }}>
                                {new Date(pt.period_start).toLocaleDateString()} – {new Date(pt.period_end).toLocaleDateString()}
                              </td>
                              <td style={{ padding: '10px 12px', color: '#0f172a', fontWeight: 600 }}>{pt.evaluations_count}</td>
                              <td style={{ padding: '10px 12px', color: '#64748b' }}>{pt.participating_students_count}</td>
                              <td style={{ padding: '10px 12px', fontWeight: 700, color: pt.average_score >= 70 ? '#059669' : pt.average_score >= 50 ? '#d97706' : '#dc2626' }}>
                                {pt.average_score}%
                              </td>
                              <td style={{ padding: '10px 12px', color: '#64748b' }}>
                                {pt.min_score}% – {pt.max_score}%
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>

                {/* Branch & Semester Summaries */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))', gap: 18 }}>
                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 12px' }}>Branch Academic Summaries</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                      {analyticsPerf.branch_summaries.map(bs => (
                        <div key={bs.branch} style={{ padding: '10px 12px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <div>
                            <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>{bs.branch}</div>
                            <div style={{ fontSize: 11, color: '#64748b' }}>{bs.student_count} students ({bs.sufficient_data_count} sufficient)</div>
                          </div>
                          <span style={{ fontSize: 13, fontWeight: 700, color: bs.average_score !== null ? '#4f46e5' : '#94a3b8' }}>
                            {bs.average_score !== null ? `${bs.average_score}%` : '—'}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 12px' }}>Semester Academic Summaries</h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                      {analyticsPerf.semester_summaries.map(ss => (
                        <div key={ss.semester} style={{ padding: '10px 12px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <div>
                            <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>Semester {ss.semester}</div>
                            <div style={{ fontSize: 11, color: '#64748b' }}>{ss.student_count} students ({ss.sufficient_data_count} sufficient)</div>
                          </div>
                          <span style={{ fontSize: 13, fontWeight: 700, color: ss.average_score !== null ? '#4f46e5' : '#94a3b8' }}>
                            {ss.average_score !== null ? `${ss.average_score}%` : '—'}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* SUB-SECTION 3: LEARNING NEEDS */}
            {!analyticsLoading && analyticsSubTab === 'learning_needs' && analyticsNeeds && (
              <div>
                <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', marginBottom: 24 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                    <div>
                      <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>Categorized Learning Needs & Curricular Gaps</h3>
                      <p style={{ fontSize: 13, color: '#64748b', margin: '4px 0 0' }}>Total learning gaps identified across cohort: {analyticsNeeds.total_learning_gaps}</p>
                    </div>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 16 }}>
                    {[
                      { title: '💡 Concept Gaps', detail: analyticsNeeds.concept_gaps, color: '#2563eb' },
                      { title: '✍️ Answer Writing Gaps', detail: analyticsNeeds.answer_writing_gaps, color: '#7c3aed' },
                      { title: '📐 Scheme Alignment Gaps', detail: analyticsNeeds.scheme_alignment_gaps, color: '#059669' },
                      { title: '🔬 Application Gaps', detail: analyticsNeeds.application_gaps, color: '#d97706' },
                      { title: '🔄 Revision Gaps', detail: analyticsNeeds.revision_gaps, color: '#0891b2' },
                      { title: '⏱️ Consistency Gaps', detail: analyticsNeeds.consistency_gaps, color: '#dc2626' },
                    ].map(gap => (
                      <div key={gap.title} style={{ padding: 16, borderRadius: 12, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                          <span style={{ fontSize: 14, fontWeight: 700, color: gap.color }}>{gap.title}</span>
                          <span style={{ fontSize: 16, fontWeight: 800, color: '#0f172a' }}>{gap.detail.total_occurrences}</span>
                        </div>

                        <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
                          <span style={{ fontSize: 11, background: '#fef2f2', color: '#b91c1c', padding: '2px 6px', borderRadius: 4, fontWeight: 600 }}>High: {gap.detail.high_severity_count}</span>
                          <span style={{ fontSize: 11, background: '#fffbeb', color: '#b45309', padding: '2px 6px', borderRadius: 4, fontWeight: 600 }}>Mod: {gap.detail.moderate_severity_count}</span>
                          <span style={{ fontSize: 11, background: '#eff6ff', color: '#1d4ed8', padding: '2px 6px', borderRadius: 4, fontWeight: 600 }}>Low: {gap.detail.low_severity_count}</span>
                          <span style={{ fontSize: 11, background: '#f1f5f9', color: '#475569', padding: '2px 6px', borderRadius: 4, fontWeight: 600 }}>Students: {gap.detail.affected_students_count}</span>
                        </div>

                        {gap.detail.sample_topics.length > 0 && (
                          <div>
                            <div style={{ fontSize: 11, fontWeight: 600, color: '#64748b', marginBottom: 4 }}>Sample Topics:</div>
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                              {gap.detail.sample_topics.map((t, idx) => (
                                <span key={idx} style={{ fontSize: 11, background: '#ffffff', border: '1px solid #cbd5e1', padding: '2px 6px', borderRadius: 4, color: '#334155' }}>
                                  {t}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* SUB-SECTION 4: INTERVENTIONS */}
            {!analyticsLoading && analyticsSubTab === 'interventions' && analyticsInterv && (
              <div>
                {/* Phase 48: Non-causal Language Notice */}
                <div style={{ padding: '14px 18px', borderRadius: 12, background: '#eff6ff', border: '1px solid #bfdbfe', color: '#1e40af', fontSize: 13, marginBottom: 20, display: 'flex', flexDirection: 'column', gap: 6 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700 }}>
                    <span>ℹ️ Non-Causal Academic Observation</span>
                  </div>
                  <div>{analyticsInterv.causal_disclaimer || "Observed change following intervention — observational; does not establish causation."}</div>
                  <div style={{ fontSize: 11.5, color: '#3b82f6', fontStyle: 'italic' }}>
                    {analyticsInterv.language_note || "Observational pre/post comparison. External factors such as curriculum progression, student self-study, and general practice are not controlled."}
                  </div>
                </div>

                {/* Status and Outcome Cards */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(380px, 1fr))', gap: 18, marginBottom: 24 }}>
                  {/* Status counts */}
                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 14px' }}>Faculty Intervention Statuses</h3>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                      <div style={{ padding: 12, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Active In-Flight</div>
                        <div style={{ fontSize: 22, fontWeight: 800, color: '#4f46e5' }}>{analyticsInterv.active_count}</div>
                      </div>
                      <div style={{ padding: 12, borderRadius: 10, background: '#ecfdf5', border: '1px solid #a7f3d0' }}>
                        <div style={{ fontSize: 11, color: '#047857' }}>Completed</div>
                        <div style={{ fontSize: 22, fontWeight: 800, color: '#059669' }}>{analyticsInterv.completed_count}</div>
                      </div>
                      <div style={{ padding: 12, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Recommended</div>
                        <div style={{ fontSize: 18, fontWeight: 700, color: '#0f172a' }}>{analyticsInterv.status_counts.recommended}</div>
                      </div>
                      <div style={{ padding: 12, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Acknowledged</div>
                        <div style={{ fontSize: 18, fontWeight: 700, color: '#0f172a' }}>{analyticsInterv.status_counts.acknowledged}</div>
                      </div>
                      <div style={{ padding: 12, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>In Progress</div>
                        <div style={{ fontSize: 18, fontWeight: 700, color: '#0f172a' }}>{analyticsInterv.status_counts.in_progress}</div>
                      </div>
                      <div style={{ padding: 12, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Dismissed</div>
                        <div style={{ fontSize: 18, fontWeight: 700, color: '#64748b' }}>{analyticsInterv.status_counts.dismissed}</div>
                      </div>
                    </div>
                  </div>

                  {/* Outcome counts */}
                  <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                    <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', margin: '0 0 14px' }}>Performance Changes After Intervention</h3>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                      <div style={{ padding: 12, borderRadius: 10, background: '#ecfdf5', border: '1px solid #a7f3d0' }}>
                        <div style={{ fontSize: 11, color: '#047857' }}>Improved</div>
                        <div style={{ fontSize: 22, fontWeight: 800, color: '#059669' }}>{analyticsInterv.outcome_counts.improved_after_intervention}</div>
                      </div>
                      <div style={{ padding: 12, borderRadius: 10, background: '#eff6ff', border: '1px solid #bfdbfe' }}>
                        <div style={{ fontSize: 11, color: '#1d4ed8' }}>Stable</div>
                        <div style={{ fontSize: 22, fontWeight: 800, color: '#2563eb' }}>{analyticsInterv.outcome_counts.stable}</div>
                      </div>
                      <div style={{ padding: 12, borderRadius: 10, background: '#fef2f2', border: '1px solid #fecaca' }}>
                        <div style={{ fontSize: 11, color: '#b91c1c' }}>Declined</div>
                        <div style={{ fontSize: 22, fontWeight: 800, color: '#dc2626' }}>{analyticsInterv.outcome_counts.declined}</div>
                      </div>
                      <div style={{ padding: 12, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                        <div style={{ fontSize: 11, color: '#64748b' }}>Follow-up Needed</div>
                        <div style={{ fontSize: 22, fontWeight: 800, color: '#64748b' }}>{analyticsInterv.outcome_counts.insufficient_followup_data}</div>
                      </div>
                    </div>

                    <div style={{ marginTop: 16, padding: 12, borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: 13, fontWeight: 600, color: '#334155' }}>Average Score Delta:</span>
                      <span style={{ fontSize: 16, fontWeight: 800, color: (analyticsInterv.average_score_delta != null) ? (analyticsInterv.average_score_delta >= 0 ? '#059669' : '#dc2626') : '#94a3b8' }}>
                        {(analyticsInterv.average_score_delta != null) ? `${analyticsInterv.average_score_delta > 0 ? '+' : ''}${analyticsInterv.average_score_delta}%` : '—'}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* SUB-SECTION 5: ACADEMIC ACTIVITY */}
            {!analyticsLoading && analyticsSubTab === 'activity' && analyticsActivity && (
              <div>
                <div style={{ background: '#ffffff', borderRadius: 16, padding: 22, border: '1px solid #e2e8f0', boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
                    <div>
                      <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>System-Wide Academic Activity Volume</h3>
                      <p style={{ fontSize: 13, color: '#64748b', margin: '4px 0 0' }}>Period: {analyticsActivity.reporting_period}</p>
                    </div>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 14 }}>
                    <div style={{ padding: 16, borderRadius: 12, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b' }}>📝 Answer Evaluations</div>
                      <div style={{ fontSize: 26, fontWeight: 800, color: '#0f172a', marginTop: 6 }}>{analyticsActivity.evaluations_count}</div>
                      <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 4 }}>Evaluated mock questions</div>
                    </div>

                    <div style={{ padding: 16, borderRadius: 12, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b' }}>🤝 Faculty Interventions</div>
                      <div style={{ fontSize: 26, fontWeight: 800, color: '#4f46e5', marginTop: 6 }}>{analyticsActivity.interventions_count}</div>
                      <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 4 }}>Recorded faculty support cases</div>
                    </div>

                    <div style={{ padding: 16, borderRadius: 12, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b' }}>🎯 Recommendations</div>
                      <div style={{ fontSize: 26, fontWeight: 800, color: '#0891b2', marginTop: 6 }}>{analyticsActivity.recommendations_count}</div>
                      <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 4 }}>Personalized study actions</div>
                    </div>

                    <div style={{ padding: 16, borderRadius: 12, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b' }}>🔔 Notifications Dispatched</div>
                      <div style={{ fontSize: 26, fontWeight: 800, color: '#d97706', marginTop: 6 }}>{analyticsActivity.notifications_count}</div>
                      <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 4 }}>Academic alerts generated</div>
                    </div>

                    <div style={{ padding: 16, borderRadius: 12, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b' }}>📑 Reports Generated</div>
                      <div style={{ fontSize: 26, fontWeight: 800, color: '#059669', marginTop: 6 }}>{analyticsActivity.reports_generated_count}</div>
                      <div style={{ fontSize: 11.5, color: '#64748b', marginTop: 4 }}>Cohort & 360° student reports</div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 3: STUDENT MANAGEMENT                                        */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {!loading && activeTab === 'students' && (
          <div style={{ background: '#ffffff', borderRadius: 16, padding: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #e2e8f0' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, flexWrap: 'wrap', gap: 16 }}>
              <div>
                <h2 style={{ fontSize: 18, fontWeight: 700, color: '#0f172a', margin: 0 }}>Student Governance & Directory</h2>
                <p style={{ fontSize: 13, color: '#64748b', margin: '4px 0 0' }}>Manage student accounts, academic placement, and lifecycle states</p>
              </div>
            </div>

            {/* Filter Bar */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12, marginBottom: 20 }}>
              <input
                type="text"
                placeholder="Search by Name or USN..."
                value={studentSearch}
                onChange={e => setStudentSearch(e.target.value)}
                style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
              />

              <select
                value={studentBranch}
                onChange={e => setStudentBranch(e.target.value)}
                style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
              >
                <option value="">All Branches</option>
                {overview?.branches?.map(b => (
                  <option key={b} value={b}>{b}</option>
                ))}
              </select>

              <select
                value={studentSemester}
                onChange={e => setStudentSemester(e.target.value ? Number(e.target.value) : '')}
                style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
              >
                <option value="">All Semesters</option>
                {overview?.semesters?.map(sm => (
                  <option key={sm} value={sm}>Semester {sm}</option>
                ))}
              </select>

              <select
                value={studentStatus}
                onChange={e => setStudentStatus(e.target.value)}
                style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
              >
                <option value="">All Statuses</option>
                <option value="active">Active</option>
                <option value="suspended">Suspended</option>
                <option value="deactivated">Deactivated</option>
                <option value="invited">Invited</option>
                <option value="pending">Pending</option>
              </select>
            </div>

            {/* Student Table */}
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: 13 }}>
                <thead>
                  <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontWeight: 600 }}>
                    <th style={{ padding: '12px 14px' }}>Name</th>
                    <th style={{ padding: '12px 14px' }}>USN</th>
                    <th style={{ padding: '12px 14px' }}>Branch</th>
                    <th style={{ padding: '12px 14px' }}>Sem / Sec</th>
                    <th style={{ padding: '12px 14px' }}>Status</th>
                    <th style={{ padding: '12px 14px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {students.map(s => (
                    <tr key={s.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '12px 14px', fontWeight: 600, color: '#0f172a' }}>
                        {s.name}
                        <div style={{ fontSize: 11.5, color: '#64748b', fontWeight: 400 }}>{s.email}</div>
                      </td>
                      <td style={{ padding: '12px 14px', fontFamily: 'monospace', color: '#334155' }}>{s.usn}</td>
                      <td style={{ padding: '12px 14px', color: '#475569' }}>{s.branch || '—'}</td>
                      <td style={{ padding: '12px 14px', color: '#475569' }}>
                        {s.semester ? `Sem ${s.semester}` : '—'} {s.section ? `(${s.section})` : ''}
                      </td>
                      <td style={{ padding: '12px 14px' }}>
                        <span style={{
                          display: 'inline-block',
                          padding: '3px 8px',
                          borderRadius: 12,
                          fontSize: 11,
                          fontWeight: 700,
                          textTransform: 'uppercase',
                          background: s.status === 'active' ? '#ecfdf5' : (s.status === 'suspended' ? '#fef3c7' : '#f1f5f9'),
                          color: s.status === 'active' ? '#047857' : (s.status === 'suspended' ? '#b45309' : '#475569'),
                        }}>
                          {s.status}
                        </span>
                      </td>
                      <td style={{ padding: '12px 14px', textAlign: 'right' }}>
                        <select
                          value=""
                          onChange={e => {
                            if (e.target.value) {
                              setStatusModal({
                                isOpen: true,
                                targetType: 'student',
                                targetId: s.id,
                                targetName: s.name,
                                currentStatus: s.status,
                                newStatus: e.target.value,
                                isSubmitting: false,
                              })
                            }
                          }}
                          style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid #cbd5e1', fontSize: 12, background: '#fff', cursor: 'pointer' }}
                        >
                          <option value="">Change Status...</option>
                          <option value="active">Set Active</option>
                          <option value="suspended">Set Suspended</option>
                          <option value="deactivated">Set Deactivated</option>
                        </select>
                      </td>
                    </tr>
                  ))}
                  {students.length === 0 && (
                    <tr>
                      <td colSpan={6} style={{ padding: 32, textAlign: 'center', color: '#94a3b8' }}>
                        No students found matching current filters.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 3: TEACHER MANAGEMENT                                        */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {!loading && activeTab === 'teachers' && (
          <div style={{ background: '#ffffff', borderRadius: 16, padding: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #e2e8f0' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, flexWrap: 'wrap', gap: 16 }}>
              <div>
                <h2 style={{ fontSize: 18, fontWeight: 700, color: '#0f172a', margin: 0 }}>Faculty & Teacher Governance</h2>
                <p style={{ fontSize: 13, color: '#64748b', margin: '4px 0 0' }}>Manage faculty assignments, department affiliations, and account states</p>
              </div>
            </div>

            {/* Filter Bar */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12, marginBottom: 20 }}>
              <input
                type="text"
                placeholder="Search by Name, Email, or Teacher ID..."
                value={teacherSearch}
                onChange={e => setTeacherSearch(e.target.value)}
                style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
              />

              <select
                value={teacherBranch}
                onChange={e => setTeacherBranch(e.target.value)}
                style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
              >
                <option value="">All Departments</option>
                {overview?.branches?.map(b => (
                  <option key={b} value={b}>{b}</option>
                ))}
              </select>

              <select
                value={teacherStatus}
                onChange={e => setTeacherStatus(e.target.value)}
                style={{ padding: '8px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
              >
                <option value="">All Statuses</option>
                <option value="active">Active</option>
                <option value="suspended">Suspended</option>
                <option value="deactivated">Deactivated</option>
                <option value="invited">Invited</option>
              </select>
            </div>

            {/* Teacher Table */}
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: 13 }}>
                <thead>
                  <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontWeight: 600 }}>
                    <th style={{ padding: '12px 14px' }}>Name</th>
                    <th style={{ padding: '12px 14px' }}>Teacher ID</th>
                    <th style={{ padding: '12px 14px' }}>Department</th>
                    <th style={{ padding: '12px 14px' }}>Status</th>
                    <th style={{ padding: '12px 14px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {teachers.map(t => (
                    <tr key={t.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                      <td style={{ padding: '12px 14px', fontWeight: 600, color: '#0f172a' }}>
                        {t.name}
                        <div style={{ fontSize: 11.5, color: '#64748b', fontWeight: 400 }}>{t.email}</div>
                      </td>
                      <td style={{ padding: '12px 14px', fontFamily: 'monospace', color: '#334155' }}>
                        {t.teacher_id_str || '—'}
                      </td>
                      <td style={{ padding: '12px 14px', color: '#475569' }}>{t.department}</td>
                      <td style={{ padding: '12px 14px' }}>
                        <span style={{
                          display: 'inline-block',
                          padding: '3px 8px',
                          borderRadius: 12,
                          fontSize: 11,
                          fontWeight: 700,
                          textTransform: 'uppercase',
                          background: t.status === 'active' ? '#ecfdf5' : (t.status === 'suspended' ? '#fef3c7' : '#f1f5f9'),
                          color: t.status === 'active' ? '#047857' : (t.status === 'suspended' ? '#b45309' : '#475569'),
                        }}>
                          {t.status}
                        </span>
                      </td>
                      <td style={{ padding: '12px 14px', textAlign: 'right' }}>
                        <select
                          value=""
                          onChange={e => {
                            if (e.target.value) {
                              setStatusModal({
                                isOpen: true,
                                targetType: 'teacher',
                                targetId: t.id,
                                targetName: t.name,
                                currentStatus: t.status,
                                newStatus: e.target.value,
                                isSubmitting: false,
                              })
                            }
                          }}
                          style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid #cbd5e1', fontSize: 12, background: '#fff', cursor: 'pointer' }}
                        >
                          <option value="">Change Status...</option>
                          <option value="active">Set Active</option>
                          <option value="suspended">Set Suspended</option>
                          <option value="deactivated">Set Deactivated</option>
                        </select>
                      </td>
                    </tr>
                  ))}
                  {teachers.length === 0 && (
                    <tr>
                      <td colSpan={5} style={{ padding: 32, textAlign: 'center', color: '#94a3b8' }}>
                        No faculty members found matching current filters.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 4: INSTITUTION INFORMATION                                   */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {!loading && activeTab === 'institution' && (
          <div style={{ background: '#ffffff', borderRadius: 16, padding: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.04)', border: '1px solid #e2e8f0', maxWidth: 800 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <div>
                <h2 style={{ fontSize: 18, fontWeight: 700, color: '#0f172a', margin: 0 }}>Institution Configuration & Profile</h2>
                <p style={{ fontSize: 13, color: '#64748b', margin: '4px 0 0' }}>Institutional metadata, status, and administrative scope</p>
              </div>
              {primaryInstitution && (
                <button
                  onClick={() => setInstEditModal({
                    isOpen: true,
                    instId: primaryInstitution.id,
                    name: primaryInstitution.name,
                    active: primaryInstitution.active,
                    isSubmitting: false,
                  })}
                  style={{
                    padding: '8px 16px',
                    borderRadius: 8,
                    background: '#4f46e5',
                    color: '#fff',
                    border: 'none',
                    fontSize: 13,
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  ✏️ Edit Details
                </button>
              )}
            </div>

            {primaryInstitution ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div style={{ background: '#f8fafc', padding: 16, borderRadius: 10, border: '1px solid #e2e8f0' }}>
                  <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Official Institution Name</span>
                  <div style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', marginTop: 4 }}>{primaryInstitution.name}</div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
                  <div style={{ background: '#f8fafc', padding: 16, borderRadius: 10, border: '1px solid #e2e8f0' }}>
                    <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>College Code</span>
                    <div style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', marginTop: 4, fontFamily: 'monospace' }}>{primaryInstitution.code}</div>
                  </div>

                  <div style={{ background: '#f8fafc', padding: 16, borderRadius: 10, border: '1px solid #e2e8f0' }}>
                    <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Operational Status</span>
                    <div style={{ marginTop: 6 }}>
                      <span style={{
                        padding: '4px 10px',
                        borderRadius: 12,
                        fontSize: 12,
                        fontWeight: 700,
                        background: primaryInstitution.active ? '#ecfdf5' : '#fef2f2',
                        color: primaryInstitution.active ? '#047857' : '#b91c1c',
                      }}>
                        {primaryInstitution.active ? 'ACTIVE & OPERATIONAL' : 'INACTIVE / RESTRICTED'}
                      </span>
                    </div>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
                  <div style={{ background: '#f8fafc', padding: 16, borderRadius: 10, border: '1px solid #e2e8f0' }}>
                    <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Affiliated Students</span>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#0f172a', marginTop: 4 }}>{primaryInstitution.student_count}</div>
                  </div>

                  <div style={{ background: '#f8fafc', padding: 16, borderRadius: 10, border: '1px solid #e2e8f0' }}>
                    <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Affiliated Faculty</span>
                    <div style={{ fontSize: 22, fontWeight: 800, color: '#0f172a', marginTop: 4 }}>{primaryInstitution.teacher_count}</div>
                  </div>
                </div>

                <div style={{ background: '#f8fafc', padding: 16, borderRadius: 10, border: '1px solid #e2e8f0' }}>
                  <span style={{ fontSize: 12, fontWeight: 600, color: '#64748b', textTransform: 'uppercase' }}>Registration Date</span>
                  <div style={{ fontSize: 14, color: '#334155', marginTop: 4 }}>
                    {primaryInstitution.created_at ? new Date(primaryInstitution.created_at).toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' }) : 'N/A'}
                  </div>
                </div>
              </div>
            ) : (
              <p style={{ fontSize: 14, color: '#94a3b8', fontStyle: 'italic' }}>No institution details associated with current account.</p>
            )}
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: LIFECYCLE STATUS CONFIRMATION                             */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {statusModal.isOpen && (
          <div style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(15,23,42,0.6)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            backdropFilter: 'blur(3px)',
          }}>
            <div style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 460, width: '90%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12 }}>
                <span style={{ fontSize: 22 }}>⚠️</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Confirm Lifecycle Status Transition</h3>
              </div>
              <p style={{ fontSize: 13.5, color: '#475569', lineHeight: 1.5, margin: '0 0 16px' }}>
                Are you sure you want to update <strong>{statusModal.targetName}</strong> from{' '}
                <span style={{ textTransform: 'uppercase', fontWeight: 700 }}>{statusModal.currentStatus}</span> to{' '}
                <span style={{ textTransform: 'uppercase', fontWeight: 700, color: statusModal.newStatus === 'active' ? '#047857' : '#b45309' }}>
                  {statusModal.newStatus}
                </span>?
              </p>
              <p style={{ fontSize: 12, color: '#64748b', margin: '0 0 20px', background: '#f8fafc', padding: 10, borderRadius: 8 }}>
                ℹ️ This will immediately govern the user's login access and authorization permissions across EDU-VISION.
              </p>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  disabled={statusModal.isSubmitting}
                  onClick={() => setStatusModal(prev => ({ ...prev, isOpen: false }))}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  disabled={statusModal.isSubmitting}
                  onClick={handleExecuteStatusChange}
                  style={{
                    padding: '8px 16px',
                    borderRadius: 8,
                    border: 'none',
                    background: statusModal.newStatus === 'active' ? '#10b981' : '#f59e0b',
                    color: '#fff',
                    fontSize: 13,
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  {statusModal.isSubmitting ? 'Updating...' : 'Confirm Update'}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: INSTITUTION EDIT                                          */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {instEditModal.isOpen && (
          <div style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(15,23,42,0.6)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            backdropFilter: 'blur(3px)',
          }}>
            <form onSubmit={handleUpdateInstitution} style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 460, width: '90%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                <span style={{ fontSize: 22 }}>🏛️</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Edit Institution Details</h3>
              </div>

              <div style={{ marginBottom: 16 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>Institution Name</label>
                <input
                  type="text"
                  required
                  value={instEditModal.name}
                  onChange={e => setInstEditModal(prev => ({ ...prev, name: e.target.value }))}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                />
              </div>

              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer', fontSize: 13, color: '#1e293b', fontWeight: 600 }}>
                  <input
                    type="checkbox"
                    checked={instEditModal.active}
                    onChange={e => setInstEditModal(prev => ({ ...prev, active: e.target.checked }))}
                  />
                  Active & Operational in Platform
                </label>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  disabled={instEditModal.isSubmitting}
                  onClick={() => setInstEditModal(prev => ({ ...prev, isOpen: false }))}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={instEditModal.isSubmitting}
                  style={{ padding: '8px 16px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  {instEditModal.isSubmitting ? 'Saving...' : 'Save Changes'}
                </button>
              </div>
            </form>
          </div>
        )}

      </div>
    </AppShell>
  )
}
