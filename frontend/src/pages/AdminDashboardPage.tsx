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
import { useLocation } from 'react-router-dom'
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
  getAdminDepartments,
  createAdminDepartment,
  getAdminAcademicYears,
  createAdminAcademicYear,
  getAdminSemesters,
  getAdminSections,
  createAdminSection,
  getAdminSubjects,
  createAdminSubject,
  getAdminOfferings,
  createAdminOffering,
  getAdminEnrollments,
  createAdminEnrollment,
  getAdminTeacherAssignments,
  createAdminTeacherAssignment,
  initializeAdminAcademicDefaults,
  type AdminAcademicOverview,
  type AdminInstitution,
  type AdminStudent,
  type AdminTeacher,
  type AnalyticsOverviewResponse,
  type PerformanceAnalyticsResponse,
  type LearningNeedsAnalyticsResponse,
  type InterventionAnalyticsResponse,
  type AcademicActivityResponse,
  type DepartmentItem,
  type AcademicYearItem,
  type AcademicSemesterItem,
  type AcademicSectionItem,
  type SubjectItem,
  type ClassOfferingDetailItem,
  type StudentEnrollmentItem,
  type TeacherAssignmentItem,
} from '../services/api'

type NavFn = (p: string) => void

type AdminTab = 'overview' | 'academic' | 'analytics' | 'students' | 'teachers' | 'institution'

export default function AdminDashboardPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const location = useLocation()

  const pathToTab = (pathname: string): AdminTab => {
    if (pathname.endsWith('/academic')) return 'academic'
    if (pathname.endsWith('/analytics')) return 'analytics'
    if (pathname.endsWith('/students')) return 'students'
    if (pathname.endsWith('/teachers')) return 'teachers'
    if (pathname.endsWith('/institution')) return 'institution'
    return 'overview'
  }

  const [activeTab, setActiveTab] = useState<AdminTab>(() => pathToTab(location.pathname))

  useEffect(() => {
    setActiveTab(pathToTab(location.pathname))
  }, [location.pathname])
  const [overviewLoading, setOverviewLoading] = useState<boolean>(true)
  const [studentsLoading, setStudentsLoading] = useState<boolean>(false)
  const [teachersLoading, setTeachersLoading] = useState<boolean>(false)
  const [initLoading, setInitLoading] = useState<boolean>(false)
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

  // Phase 50: Academic Structure & Assignment states
  const [academicOfferings, setAcademicOfferings] = useState<ClassOfferingDetailItem[]>([])
  const [academicDepartments, setAcademicDepartments] = useState<DepartmentItem[]>([])
  const [academicYears, setAcademicYears] = useState<AcademicYearItem[]>([])
  const [academicSemesters, setAcademicSemesters] = useState<AcademicSemesterItem[]>([])
  const [academicSections, setAcademicSections] = useState<AcademicSectionItem[]>([])
  const [academicSubjects, setAcademicSubjects] = useState<SubjectItem[]>([])
  const [academicEnrollments, setAcademicEnrollments] = useState<StudentEnrollmentItem[]>([])
  const [academicAssignments, setAcademicAssignments] = useState<TeacherAssignmentItem[]>([])
  const [academicLoading, setAcademicLoading] = useState<boolean>(false)
  const [academicSubTab, setAcademicSubTab] = useState<'offerings' | 'departments' | 'sections' | 'enrollments'>('offerings')

  // Academic Modals
  const [showOfferingModal, setShowOfferingModal] = useState(false)
  const [offeringDeptId, setOfferingDeptId] = useState('')
  const [offeringYearId, setOfferingYearId] = useState('')
  const [offeringSemId, setOfferingSemId] = useState('')
  const [offeringSecId, setOfferingSecId] = useState('')
  const [offeringSubId, setOfferingSubId] = useState('')

  const [showAssignTeacherModal, setShowAssignTeacherModal] = useState(false)
  const [assignOfferingId, setAssignOfferingId] = useState('')
  const [assignTeacherId, setAssignTeacherId] = useState('')
  const [assignRoleDesc, setAssignRoleDesc] = useState('Primary Faculty')

  const [showEnrollStudentModal, setShowEnrollStudentModal] = useState(false)
  const [enrollOfferingId, setEnrollOfferingId] = useState('')
  const [enrollStudentId, setEnrollStudentId] = useState('')

  const [showDeptModal, setShowDeptModal] = useState(false)
  const [newDeptCode, setNewDeptCode] = useState('')
  const [newDeptName, setNewDeptName] = useState('')

  const [showSubModal, setShowSubModal] = useState(false)
  const [newSubCode, setNewSubCode] = useState('')
  const [newSubName, setNewSubName] = useState('')
  const [newSubDeptId, setNewSubDeptId] = useState('')
  const [newSubSem, setNewSubSem] = useState<number>(1)

  const [showSecModal, setShowSecModal] = useState(false)
  const [newSecName, setNewSecName] = useState('')
  const [newSecDeptId, setNewSecDeptId] = useState('')

  const [showYearModal, setShowYearModal] = useState(false)
  const [newYearName, setNewYearName] = useState('')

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
      setOverviewLoading(true)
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
      setOverviewLoading(false)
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
      setStudentsLoading(true)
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
      setStudentsLoading(false)
    }
  }, [studentSearch, studentBranch, studentSemester, studentStatus])

  // Load Teachers
  const fetchTeachersData = useCallback(async () => {
    try {
      setTeachersLoading(true)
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
      setTeachersLoading(false)
    }
  }, [teacherSearch, teacherStatus, teacherBranch])

  // ── Phase 50: Fetch Academic Domain Data ─────────────────────────────
  const fetchAcademicData = useCallback(async () => {
    setAcademicLoading(true)
    try {
      const [offerings, depts, years, sems, secs, subs, enrollments, assignments, stuList, teaList] = await Promise.all([
        getAdminOfferings(),
        getAdminDepartments(),
        getAdminAcademicYears(),
        getAdminSemesters(),
        getAdminSections(),
        getAdminSubjects(),
        getAdminEnrollments(),
        getAdminTeacherAssignments(),
        getAdminStudents({}),
        getAdminTeachers({}),
      ])
      setAcademicOfferings(offerings)
      setAcademicDepartments(depts)
      setAcademicYears(years)
      setAcademicSemesters(sems)
      setAcademicSections(secs)
      setAcademicSubjects(subs)
      setAcademicEnrollments(enrollments)
      setAcademicAssignments(assignments)
      setStudents(stuList)
      setTeachers(teaList)
    } catch (err) {
      console.error('Failed to load academic data', err)
      setErrorMsg(err instanceof Error ? err.message : 'Failed to load academic structure data')
    } finally {
      setAcademicLoading(false)
    }
  }, [])

  // Auto-initialize standard structure on demand
  const handleInitializeDefaults = async () => {
    try {
      setInitLoading(true)
      clearNotifications()
      const res = await initializeAdminAcademicDefaults()
      setSuccessMsg(res.message || 'Academic structure initialized successfully.')
      await fetchAcademicData()
      await fetchOverviewData()
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to initialize academic structure.')
    } finally {
      setInitLoading(false)
    }
  }

  // Initial overview load
  useEffect(() => {
    fetchOverviewData()
  }, [fetchOverviewData])

  // Tab 4: Students load
  useEffect(() => {
    if (activeTab === 'students') {
      fetchStudentsData()
    }
  }, [activeTab, fetchStudentsData])

  // Tab 5: Teachers load
  useEffect(() => {
    if (activeTab === 'teachers') {
      fetchTeachersData()
    }
  }, [activeTab, fetchTeachersData])

  // Tab 2: Academic structure load
  useEffect(() => {
    if (activeTab === 'academic') {
      fetchAcademicData()
    }
  }, [activeTab, fetchAcademicData])

  // Tab 3: Analytics load
  useEffect(() => {
    if (activeTab === 'analytics') {
      fetchAnalyticsData()
    }
  }, [activeTab, fetchAnalyticsData])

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

  // ── Phase 50 Academic CRUD Action Handlers ──────────────────────────────
  const handleCreateOffering = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!offeringDeptId || !offeringYearId || !offeringSemId || !offeringSecId || !offeringSubId) {
      setErrorMsg('All structure fields (Department, Year, Semester, Section, Subject) are required.')
      return
    }
    try {
      await createAdminOffering({
        department_id: offeringDeptId,
        academic_year_id: offeringYearId,
        semester_id: offeringSemId,
        section_id: offeringSecId,
        subject_id: offeringSubId,
      })
      setSuccessMsg('Class offering created successfully.')
      setShowOfferingModal(false)
      setOfferingDeptId('')
      setOfferingYearId('')
      setOfferingSemId('')
      setOfferingSecId('')
      setOfferingSubId('')
      await fetchAcademicData()
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to create class offering.')
    }
  }

  const handleAssignTeacher = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!assignOfferingId || !assignTeacherId) {
      setErrorMsg('Offering and Teacher selection are required.')
      return
    }
    try {
      await createAdminTeacherAssignment({
        offering_id: assignOfferingId,
        teacher_id: assignTeacherId,
        role_description: assignRoleDesc || 'Primary Faculty',
      })
      setSuccessMsg('Teacher assigned to class offering successfully.')
      setShowAssignTeacherModal(false)
      setAssignOfferingId('')
      setAssignTeacherId('')
      await fetchAcademicData()
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to assign teacher.')
    }
  }

  const handleEnrollStudent = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!enrollOfferingId || !enrollStudentId) {
      setErrorMsg('Offering and Student selection are required.')
      return
    }
    try {
      await createAdminEnrollment({
        offering_id: enrollOfferingId,
        student_id: enrollStudentId,
      })
      setSuccessMsg('Student enrolled in class offering successfully.')
      setShowEnrollStudentModal(false)
      setEnrollOfferingId('')
      setEnrollStudentId('')
      await fetchAcademicData()
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to enroll student.')
    }
  }

  const handleCreateDepartment = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newDeptCode || !newDeptName) {
      setErrorMsg('Department code and name are required.')
      return
    }
    try {
      await createAdminDepartment({
        code: newDeptCode.trim().toUpperCase(),
        name: newDeptName.trim(),
      })
      setSuccessMsg('Department created successfully.')
      setShowDeptModal(false)
      setNewDeptCode('')
      setNewDeptName('')
      await fetchAcademicData()
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to create department.')
    }
  }

  const handleCreateSubject = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newSubCode || !newSubName) {
      setErrorMsg('Subject code and name are required.')
      return
    }
    try {
      await createAdminSubject({
        code: newSubCode.trim().toUpperCase(),
        name: newSubName.trim(),
        department_id: newSubDeptId || undefined,
        semester_number: newSubSem ? Number(newSubSem) : undefined,
      })
      setSuccessMsg('Subject created successfully.')
      setShowSubModal(false)
      setNewSubCode('')
      setNewSubName('')
      await fetchAcademicData()
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to create subject.')
    }
  }

  const handleCreateSection = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newSecName || !newSecDeptId) {
      setErrorMsg('Department and Section name are required.')
      return
    }
    try {
      await createAdminSection({
        name: newSecName.trim().toUpperCase(),
        department_id: newSecDeptId,
      })
      setSuccessMsg('Section created successfully.')
      setShowSecModal(false)
      setNewSecName('')
      await fetchAcademicData()
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to create section.')
    }
  }

  const handleCreateYear = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newYearName) {
      setErrorMsg('Academic Year name is required.')
      return
    }
    try {
      await createAdminAcademicYear({
        name: newYearName.trim(),
      })
      setSuccessMsg('Academic Year created successfully.')
      setShowYearModal(false)
      setNewYearName('')
      await fetchAcademicData()
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to create academic year.')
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
                if (activeTab === 'analytics') fetchAnalyticsData()
                if (activeTab === 'academic') fetchAcademicData()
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
            { id: 'overview', label: '📊 Overview' },
            { id: 'academic', label: '🏫 Academic Structure & Assignments' },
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

        {/* ── LOADING SPINNER (OVERVIEW) ── */}
        {overviewLoading && activeTab === 'overview' && (
          <div style={{ padding: '60px 0', textAlign: 'center', color: '#6366f1' }}>
            <div style={{ display: 'inline-block', width: 36, height: 36, border: '3px solid rgba(99,102,241,0.2)', borderTopColor: '#6366f1', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
            <p style={{ fontSize: 14, color: '#64748b', marginTop: 12 }}>Loading administrative intelligence...</p>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 1: OVERVIEW & ACADEMIC STRUCTURE                             */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {!overviewLoading && activeTab === 'overview' && (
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
        {/* TAB 2: ACADEMIC STRUCTURE & ASSIGNMENTS (PHASE 50)               */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {activeTab === 'academic' && (
          <div>
            {/* Top Sub-Navigation Bar & Action Controls */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, flexWrap: 'wrap', gap: 12 }}>
              <div style={{ display: 'flex', gap: 6, background: '#f1f5f9', padding: 4, borderRadius: 10, overflowX: 'auto' }}>
                {[
                  { id: 'offerings', label: `Class Offerings (${academicOfferings.length})` },
                  { id: 'enrollments', label: `Student Enrollments (${academicEnrollments.length})` },
                  { id: 'departments', label: `Departments & Subjects (${academicDepartments.length}/${academicSubjects.length})` },
                  { id: 'sections', label: `Sections & Years (${academicSections.length}/${academicYears.length})` },
                ].map(sub => (
                  <button
                    key={sub.id}
                    onClick={() => setAcademicSubTab(sub.id as any)}
                    style={{
                      padding: '8px 16px',
                      borderRadius: 8,
                      border: 'none',
                      fontSize: 13,
                      fontWeight: academicSubTab === sub.id ? 700 : 500,
                      background: academicSubTab === sub.id ? '#ffffff' : 'transparent',
                      color: academicSubTab === sub.id ? '#4f46e5' : '#64748b',
                      boxShadow: academicSubTab === sub.id ? '0 1px 3px rgba(0,0,0,0.08)' : 'none',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                      whiteSpace: 'nowrap',
                    }}
                  >
                    {sub.label}
                  </button>
                ))}
              </div>

              {/* Action Buttons based on active sub-tab */}
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                {academicSubTab === 'offerings' && (
                  <>
                    <button
                      onClick={handleInitializeDefaults}
                      disabled={initLoading}
                      style={{ padding: '8px 14px', borderRadius: 8, border: '1px solid #c7d2fe', background: '#eef2ff', color: '#4338ca', fontSize: 13, fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}
                    >
                      {initLoading ? '⏳ Initializing...' : '⚡ Auto-Initialize Structure'}
                    </button>
                    <button
                      onClick={() => {
                        if (academicDepartments.length > 0 && !offeringDeptId) {
                          setOfferingDeptId(academicDepartments[0].id)
                        }
                        if (academicYears.length > 0 && !offeringYearId) {
                          setOfferingYearId(academicYears[0].id)
                        }
                        if (academicSemesters.length > 0 && !offeringSemId) {
                          setOfferingSemId(academicSemesters[0].id)
                        }
                        setShowOfferingModal(true)
                      }}
                      style={{ padding: '8px 14px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}
                    >
                      ➕ Create Class Offering
                    </button>
                    <button
                      onClick={() => {
                        setAssignOfferingId(academicOfferings[0]?.id || '')
                        setShowAssignTeacherModal(true)
                      }}
                      disabled={academicOfferings.length === 0}
                      style={{ padding: '8px 14px', borderRadius: 8, border: '1px solid #c7d2fe', background: '#eef2ff', color: '#4338ca', fontSize: 13, fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}
                    >
                      👨‍🏫 Assign Faculty
                    </button>
                  </>
                )}
                {academicSubTab === 'enrollments' && (
                  <button
                    onClick={() => {
                      setEnrollOfferingId(academicOfferings[0]?.id || '')
                      setShowEnrollStudentModal(true)
                    }}
                    disabled={academicOfferings.length === 0}
                    style={{ padding: '8px 14px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}
                  >
                    🎓 Enroll Student
                  </button>
                )}
                {academicSubTab === 'departments' && (
                  <>
                    <button
                      onClick={() => setShowDeptModal(true)}
                      style={{ padding: '8px 14px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', color: '#334155', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                    >
                      ➕ Add Department
                    </button>
                    <button
                      onClick={() => {
                        setNewSubDeptId(academicDepartments[0]?.id || '')
                        setShowSubModal(true)
                      }}
                      style={{ padding: '8px 14px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                    >
                      ➕ Add Subject
                    </button>
                  </>
                )}
                {academicSubTab === 'sections' && (
                  <>
                    <button
                      onClick={() => setShowYearModal(true)}
                      style={{ padding: '8px 14px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', color: '#334155', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                    >
                      ➕ Add Academic Year
                    </button>
                    <button
                      onClick={() => {
                        setNewSecDeptId(academicDepartments[0]?.id || '')
                        setShowSecModal(true)
                      }}
                      style={{ padding: '8px 14px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                    >
                      ➕ Add Section
                    </button>
                  </>
                )}
              </div>
            </div>

            {academicLoading && (
              <div style={{ textAlign: 'center', padding: '50px 0', color: '#6366f1' }}>
                <div style={{ display: 'inline-block', width: 32, height: 32, border: '3px solid rgba(99,102,241,0.2)', borderTopColor: '#6366f1', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
                <p style={{ fontSize: 13.5, color: '#64748b', marginTop: 10 }}>Loading academic structure and teaching assignments...</p>
              </div>
            )}

            {/* Sub-View 1: Class Offerings */}
            {!academicLoading && academicSubTab === 'offerings' && (
              <div>
                {academicOfferings.length === 0 ? (
                  <div style={{ background: '#ffffff', borderRadius: 14, padding: 36, textAlign: 'center', border: '1px dashed #cbd5e1' }}>
                    <span style={{ fontSize: 40, display: 'block', marginBottom: 12 }}>🏫</span>
                    <h3 style={{ fontSize: 17, fontWeight: 700, color: '#1e293b', margin: '0 0 8px' }}>No Class Offerings Configured</h3>
                    <p style={{ fontSize: 13.5, color: '#64748b', maxWidth: 520, margin: '0 auto 20px', lineHeight: 1.5 }}>
                      Class offerings bind a Department, Academic Year, Semester, Section, and Subject together. Once created, faculty can be assigned and students enrolled for granular academic access control.
                    </p>
                    <div style={{ display: 'flex', justifyContent: 'center', gap: 12, flexWrap: 'wrap' }}>
                      <button
                        onClick={handleInitializeDefaults}
                        disabled={initLoading}
                        style={{ padding: '9px 18px', borderRadius: 8, border: '1px solid #c7d2fe', background: '#eef2ff', color: '#4338ca', fontSize: 13, fontWeight: 600, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}
                      >
                        {initLoading ? '⏳ Initializing...' : '⚡ Auto-Initialize Academic Structure'}
                      </button>
                      <button
                        onClick={() => {
                          if (academicDepartments.length > 0 && !offeringDeptId) {
                            setOfferingDeptId(academicDepartments[0].id)
                          }
                          if (academicYears.length > 0 && !offeringYearId) {
                            setOfferingYearId(academicYears[0].id)
                          }
                          if (academicSemesters.length > 0 && !offeringSemId) {
                            setOfferingSemId(academicSemesters[0].id)
                          }
                          setShowOfferingModal(true)
                        }}
                        style={{ padding: '9px 18px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                      >
                        ➕ Create First Class Offering
                      </button>
                    </div>
                  </div>
                ) : (
                  <div style={{ background: '#ffffff', borderRadius: 14, border: '1px solid #e2e8f0', overflow: 'hidden', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                    <div style={{ overflowX: 'auto' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: 13 }}>
                        <thead>
                          <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontSize: 12, textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                            <th style={{ padding: '12px 16px' }}>Subject & Code</th>
                            <th style={{ padding: '12px 16px' }}>Department</th>
                            <th style={{ padding: '12px 16px' }}>Year / Sem / Sec</th>
                            <th style={{ padding: '12px 16px' }}>Assigned Faculty</th>
                            <th style={{ padding: '12px 16px', textAlign: 'center' }}>Enrollments</th>
                            <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                          </tr>
                        </thead>
                        <tbody>
                          {academicOfferings.map(offering => {
                            const offeringAssignments = academicAssignments.filter(a => a.offering_id === offering.id && a.is_active)
                            return (
                              <tr key={offering.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                                <td style={{ padding: '14px 16px' }}>
                                  <div style={{ fontWeight: 700, color: '#0f172a' }}>{offering.subject_name || 'Subject'}</div>
                                  <div style={{ fontSize: 11.5, color: '#6366f1', fontFamily: 'monospace', marginTop: 2 }}>{offering.subject_code}</div>
                                </td>
                                <td style={{ padding: '14px 16px', color: '#334155' }}>
                                  {offering.department_name || offering.department_code || 'Dept'}
                                </td>
                                <td style={{ padding: '14px 16px' }}>
                                  <div style={{ color: '#0f172a', fontWeight: 600 }}>{offering.academic_year_name}</div>
                                  <div style={{ fontSize: 12, color: '#64748b' }}>Sem {offering.semester_number} • Section {offering.section_name}</div>
                                </td>
                                <td style={{ padding: '14px 16px' }}>
                                  {offeringAssignments.length > 0 ? (
                                    <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                                      {offeringAssignments.map(asgn => (
                                        <span
                                          key={asgn.id}
                                          style={{
                                            display: 'inline-flex',
                                            alignItems: 'center',
                                            gap: 4,
                                            background: '#ecfdf5',
                                            color: '#047857',
                                            padding: '2px 8px',
                                            borderRadius: 6,
                                            fontSize: 12,
                                            fontWeight: 600,
                                          }}
                                        >
                                          👨‍🏫 {asgn.teacher_name || 'Faculty'} {asgn.role_description ? `(${asgn.role_description})` : ''}
                                        </span>
                                      ))}
                                    </div>
                                  ) : (
                                    <button
                                      onClick={() => {
                                        setAssignOfferingId(offering.id)
                                        setShowAssignTeacherModal(true)
                                      }}
                                      style={{
                                        border: '1px dashed #cbd5e1',
                                        background: '#f8fafc',
                                        color: '#64748b',
                                        padding: '4px 10px',
                                        borderRadius: 6,
                                        fontSize: 11.5,
                                        cursor: 'pointer',
                                      }}
                                    >
                                      + Assign Faculty
                                    </button>
                                  )}
                                </td>
                                <td style={{ padding: '14px 16px', textAlign: 'center' }}>
                                  <span style={{
                                    background: '#eff6ff',
                                    color: '#2563eb',
                                    padding: '4px 10px',
                                    borderRadius: 12,
                                    fontSize: 12,
                                    fontWeight: 700,
                                  }}>
                                    {offering.enrolled_students_count} students
                                  </span>
                                </td>
                                <td style={{ padding: '14px 16px', textAlign: 'right' }}>
                                  <div style={{ display: 'flex', gap: 6, justifyContent: 'flex-end' }}>
                                    <button
                                      onClick={() => {
                                        setAssignOfferingId(offering.id)
                                        setShowAssignTeacherModal(true)
                                      }}
                                      title="Assign Faculty"
                                      style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid #cbd5e1', background: '#fff', fontSize: 11.5, cursor: 'pointer' }}
                                    >
                                      + Faculty
                                    </button>
                                    <button
                                      onClick={() => {
                                        setEnrollOfferingId(offering.id)
                                        setShowEnrollStudentModal(true)
                                      }}
                                      title="Enroll Student"
                                      style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid #4f46e5', background: '#eef2ff', color: '#4f46e5', fontSize: 11.5, fontWeight: 600, cursor: 'pointer' }}
                                    >
                                      + Student
                                    </button>
                                  </div>
                                </td>
                              </tr>
                            )
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Sub-View 2: Student Enrollments */}
            {!academicLoading && academicSubTab === 'enrollments' && (
              <div>
                {academicEnrollments.length === 0 ? (
                  <div style={{ background: '#ffffff', borderRadius: 14, padding: 36, textAlign: 'center', border: '1px dashed #cbd5e1' }}>
                    <span style={{ fontSize: 40, display: 'block', marginBottom: 12 }}>🎓</span>
                    <h3 style={{ fontSize: 17, fontWeight: 700, color: '#1e293b', margin: '0 0 8px' }}>No Active Student Enrollments</h3>
                    <p style={{ fontSize: 13.5, color: '#64748b', maxWidth: 520, margin: '0 auto 20px', lineHeight: 1.5 }}>
                      Enrolling students in class offerings establishes granular academic scoping. Teachers assigned to that offering will automatically be granted authorization to assess, advise, and review those enrolled students.
                    </p>
                    <button
                      onClick={() => {
                        setEnrollOfferingId(academicOfferings[0]?.id || '')
                        setShowEnrollStudentModal(true)
                      }}
                      disabled={academicOfferings.length === 0}
                      style={{ padding: '9px 18px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                    >
                      ➕ Enroll Student in Class
                    </button>
                  </div>
                ) : (
                  <div style={{ background: '#ffffff', borderRadius: 14, border: '1px solid #e2e8f0', overflow: 'hidden', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                    <div style={{ overflowX: 'auto' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: 13 }}>
                        <thead>
                          <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#475569', fontSize: 12, textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                            <th style={{ padding: '12px 16px' }}>Student Name</th>
                            <th style={{ padding: '12px 16px' }}>USN</th>
                            <th style={{ padding: '12px 16px' }}>Class Offering</th>
                            <th style={{ padding: '12px 16px' }}>Status</th>
                            <th style={{ padding: '12px 16px' }}>Enrolled Date</th>
                          </tr>
                        </thead>
                        <tbody>
                          {academicEnrollments.map(enr => {
                            const offering = academicOfferings.find(o => o.id === enr.offering_id)
                            return (
                              <tr key={enr.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                                <td style={{ padding: '14px 16px', fontWeight: 600, color: '#0f172a' }}>
                                  {enr.student_name || 'Student'}
                                </td>
                                <td style={{ padding: '14px 16px', fontFamily: 'monospace', color: '#6366f1' }}>
                                  {enr.student_usn || 'N/A'}
                                </td>
                                <td style={{ padding: '14px 16px' }}>
                                  {offering ? (
                                    <div>
                                      <span style={{ fontWeight: 600, color: '#0f172a' }}>{offering.subject_code} - {offering.subject_name}</span>
                                      <div style={{ fontSize: 11.5, color: '#64748b' }}>
                                        {offering.department_code} • Sec {offering.section_name} • Sem {offering.semester_number}
                                      </div>
                                    </div>
                                  ) : (
                                    <span style={{ fontSize: 12, color: '#94a3b8' }}>{enr.offering_id.slice(0, 8)}...</span>
                                  )}
                                </td>
                                <td style={{ padding: '14px 16px' }}>
                                  <span style={{
                                    background: enr.is_active ? '#ecfdf5' : '#fef2f2',
                                    color: enr.is_active ? '#047857' : '#b91c1c',
                                    padding: '3px 8px',
                                    borderRadius: 6,
                                    fontSize: 11.5,
                                    fontWeight: 700,
                                    textTransform: 'uppercase',
                                  }}>
                                    {enr.enrollment_status}
                                  </span>
                                </td>
                                <td style={{ padding: '14px 16px', color: '#64748b', fontSize: 12 }}>
                                  {enr.enrolled_at ? new Date(enr.enrolled_at).toLocaleDateString() : 'N/A'}
                                </td>
                              </tr>
                            )
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Sub-View 3: Departments & Subjects */}
            {!academicLoading && academicSubTab === 'departments' && (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: 20 }}>
                {/* Departments Card */}
                <div style={{ background: '#ffffff', borderRadius: 14, border: '1px solid #e2e8f0', padding: 20, boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>Departments ({academicDepartments.length})</h3>
                    <button
                      onClick={() => setShowDeptModal(true)}
                      style={{ padding: '6px 12px', borderRadius: 6, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 12, fontWeight: 600, cursor: 'pointer' }}
                    >
                      + Add
                    </button>
                  </div>
                  {academicDepartments.length === 0 ? (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic' }}>No departments registered yet.</p>
                  ) : (
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                      <thead>
                        <tr style={{ background: '#f8fafc', color: '#475569', fontSize: 11.5, textTransform: 'uppercase' }}>
                          <th style={{ padding: '8px 12px', textAlign: 'left' }}>Code</th>
                          <th style={{ padding: '8px 12px', textAlign: 'left' }}>Name</th>
                        </tr>
                      </thead>
                      <tbody>
                        {academicDepartments.map(dept => (
                          <tr key={dept.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                            <td style={{ padding: '10px 12px', fontWeight: 700, color: '#6366f1', fontFamily: 'monospace' }}>{dept.code}</td>
                            <td style={{ padding: '10px 12px', color: '#1e293b' }}>{dept.name}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>

                {/* Subjects Card */}
                <div style={{ background: '#ffffff', borderRadius: 14, border: '1px solid #e2e8f0', padding: 20, boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>Subjects / Courses ({academicSubjects.length})</h3>
                    <button
                      onClick={() => {
                        setNewSubDeptId(academicDepartments[0]?.id || '')
                        setShowSubModal(true)
                      }}
                      style={{ padding: '6px 12px', borderRadius: 6, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 12, fontWeight: 600, cursor: 'pointer' }}
                    >
                      + Add
                    </button>
                  </div>
                  {academicSubjects.length === 0 ? (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic' }}>No subjects registered yet.</p>
                  ) : (
                    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                      <thead>
                        <tr style={{ background: '#f8fafc', color: '#475569', fontSize: 11.5, textTransform: 'uppercase' }}>
                          <th style={{ padding: '8px 12px', textAlign: 'left' }}>Code</th>
                          <th style={{ padding: '8px 12px', textAlign: 'left' }}>Subject Name</th>
                          <th style={{ padding: '8px 12px', textAlign: 'center' }}>Sem</th>
                        </tr>
                      </thead>
                      <tbody>
                        {academicSubjects.map(sub => (
                          <tr key={sub.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                            <td style={{ padding: '10px 12px', fontWeight: 700, color: '#6366f1', fontFamily: 'monospace' }}>{sub.code}</td>
                            <td style={{ padding: '10px 12px', color: '#1e293b' }}>{sub.name}</td>
                            <td style={{ padding: '10px 12px', textAlign: 'center', color: '#64748b' }}>{sub.semester_number || '-'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </div>
              </div>
            )}

            {/* Sub-View 4: Sections & Years */}
            {!academicLoading && academicSubTab === 'sections' && (
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 20 }}>
                {/* Academic Years */}
                <div style={{ background: '#ffffff', borderRadius: 14, border: '1px solid #e2e8f0', padding: 20, boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>Academic Years ({academicYears.length})</h3>
                    <button
                      onClick={() => setShowYearModal(true)}
                      style={{ padding: '6px 12px', borderRadius: 6, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 12, fontWeight: 600, cursor: 'pointer' }}
                    >
                      + Add
                    </button>
                  </div>
                  {academicYears.length === 0 ? (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic' }}>No academic years defined.</p>
                  ) : (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      {academicYears.map(yr => (
                        <div key={yr.id} style={{ background: '#f8fafc', border: '1px solid #e2e8f0', padding: '8px 14px', borderRadius: 8, fontSize: 13, fontWeight: 600, color: '#0f172a' }}>
                          📅 {yr.name}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Semesters */}
                <div style={{ background: '#ffffff', borderRadius: 14, border: '1px solid #e2e8f0', padding: 20, boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                  <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: '0 0 16px' }}>Semesters ({academicSemesters.length})</h3>
                  {academicSemesters.length === 0 ? (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic' }}>No semesters listed.</p>
                  ) : (
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
                      {academicSemesters.map(sem => (
                        <div key={sem.id} style={{ background: '#f8fafc', border: '1px solid #e2e8f0', padding: '10px', borderRadius: 8, textAlign: 'center', fontWeight: 700, color: '#4f46e5', fontSize: 13 }}>
                          Sem {sem.semester_number}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Sections */}
                <div style={{ background: '#ffffff', borderRadius: 14, border: '1px solid #e2e8f0', padding: 20, boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>Sections ({academicSections.length})</h3>
                    <button
                      onClick={() => {
                        setNewSecDeptId(academicDepartments[0]?.id || '')
                        setShowSecModal(true)
                      }}
                      style={{ padding: '6px 12px', borderRadius: 6, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 12, fontWeight: 600, cursor: 'pointer' }}
                    >
                      + Add
                    </button>
                  </div>
                  {academicSections.length === 0 ? (
                    <p style={{ fontSize: 13, color: '#94a3b8', fontStyle: 'italic' }}>No sections defined.</p>
                  ) : (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      {academicSections.map(sec => {
                        const dept = academicDepartments.find(d => d.id === sec.department_id)
                        return (
                          <div key={sec.id} style={{ background: '#f8fafc', border: '1px solid #e2e8f0', padding: '8px 14px', borderRadius: 8, fontSize: 13, fontWeight: 600, color: '#0f172a' }}>
                            Section {sec.name} {dept ? `(${dept.code})` : ''}
                          </div>
                        )
                      })}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 3: SYSTEM-WIDE ANALYTICS (PHASE 43)                          */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {activeTab === 'analytics' && (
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
        {/* TAB 4: STUDENT MANAGEMENT                                        */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {activeTab === 'students' && (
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
                  {studentsLoading ? (
                    <tr>
                      <td colSpan={6} style={{ padding: 48, textAlign: 'center', color: '#6366f1' }}>
                        <div style={{ display: 'inline-block', width: 28, height: 28, border: '3px solid rgba(99,102,241,0.2)', borderTopColor: '#6366f1', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
                        <p style={{ fontSize: 13, color: '#64748b', marginTop: 10 }}>Loading student directory...</p>
                      </td>
                    </tr>
                  ) : (
                    <>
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
                    </>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 5: TEACHER MANAGEMENT                                        */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {activeTab === 'teachers' && (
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
                  {teachersLoading ? (
                    <tr>
                      <td colSpan={5} style={{ padding: 48, textAlign: 'center', color: '#6366f1' }}>
                        <div style={{ display: 'inline-block', width: 28, height: 28, border: '3px solid rgba(99,102,241,0.2)', borderTopColor: '#6366f1', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
                        <p style={{ fontSize: 13, color: '#64748b', marginTop: 10 }}>Loading faculty directory...</p>
                      </td>
                    </tr>
                  ) : (
                    <>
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
                    </>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* TAB 6: INSTITUTION INFORMATION                                   */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {activeTab === 'institution' && (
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

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: CREATE CLASS OFFERING                                     */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {showOfferingModal && (
          <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(3px)' }}>
            <form onSubmit={handleCreateOffering} style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 500, width: '92%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                <span style={{ fontSize: 22 }}>🏫</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Create Class Offering</h3>
              </div>

              {/* Prerequisite Check Banner */}
              {(academicDepartments.length === 0 || academicYears.length === 0 || academicSemesters.length === 0 || academicSections.length === 0 || academicSubjects.length === 0) && (
                <div style={{ background: '#fffbeb', border: '1px solid #fef3c7', borderRadius: 10, padding: '12px 14px', marginBottom: 16 }}>
                  <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
                    <span style={{ fontSize: 18 }}>⚠️</span>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: 13, fontWeight: 700, color: '#92400e' }}>Academic Structure Required</div>
                      <p style={{ fontSize: 12, color: '#78350f', margin: '4px 0 8px', lineHeight: 1.4 }}>
                        Offerings bind Departments, Academic Years, Semesters, Sections, and Subjects together. You can auto-generate the standard structure with one click:
                      </p>
                      <button
                        type="button"
                        onClick={async () => {
                          await handleInitializeDefaults()
                        }}
                        disabled={initLoading}
                        style={{ padding: '6px 12px', borderRadius: 6, border: 'none', background: '#d97706', color: '#fff', fontSize: 12, fontWeight: 600, cursor: 'pointer' }}
                      >
                        {initLoading ? '⏳ Initializing...' : '⚡ Auto-Initialize Academic Defaults Now'}
                      </button>
                    </div>
                  </div>
                </div>
              )}

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Department</label>
                <select
                  required
                  value={offeringDeptId}
                  onChange={e => {
                    setOfferingDeptId(e.target.value)
                    setOfferingSecId('')
                  }}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                >
                  <option value="">-- Select Department --</option>
                  {academicDepartments.map(d => (
                    <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
                  ))}
                </select>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 14 }}>
                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Academic Year</label>
                  <select
                    required
                    value={offeringYearId}
                    onChange={e => setOfferingYearId(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                  >
                    <option value="">-- Select Year --</option>
                    {academicYears.map(y => (
                      <option key={y.id} value={y.id}>{y.name}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Semester</label>
                  <select
                    required
                    value={offeringSemId}
                    onChange={e => setOfferingSemId(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                  >
                    <option value="">-- Select Semester --</option>
                    {academicSemesters.map(s => (
                      <option key={s.id} value={s.id}>Semester {s.semester_number}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 16 }}>
                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Section</label>
                  <select
                    required
                    value={offeringSecId}
                    onChange={e => setOfferingSecId(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                  >
                    <option value="">-- Select Section --</option>
                    {(() => {
                      const deptFiltered = academicSections.filter(sec => !offeringDeptId || sec.department_id === offeringDeptId)
                      const listToRender = deptFiltered.length > 0 ? deptFiltered : academicSections
                      return listToRender.map(sec => (
                        <option key={sec.id} value={sec.id}>
                          Section {sec.name} {deptFiltered.length === 0 ? '(All)' : ''}
                        </option>
                      ))
                    })()}
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Subject</label>
                  <select
                    required
                    value={offeringSubId}
                    onChange={e => setOfferingSubId(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                  >
                    <option value="">-- Select Subject --</option>
                    {(() => {
                      const deptFiltered = academicSubjects.filter(sub => !offeringDeptId || !sub.department_id || sub.department_id === offeringDeptId)
                      const listToRender = deptFiltered.length > 0 ? deptFiltered : academicSubjects
                      return listToRender.map(sub => (
                        <option key={sub.id} value={sub.id}>{sub.code} - {sub.name}</option>
                      ))
                    })()}
                  </select>
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setShowOfferingModal(false)}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={academicDepartments.length === 0 || academicYears.length === 0 || academicSemesters.length === 0}
                  style={{
                    padding: '8px 16px',
                    borderRadius: 8,
                    border: 'none',
                    background: (academicDepartments.length === 0 || academicYears.length === 0 || academicSemesters.length === 0) ? '#94a3b8' : '#4f46e5',
                    color: '#fff',
                    fontSize: 13,
                    fontWeight: 600,
                    cursor: (academicDepartments.length === 0 || academicYears.length === 0 || academicSemesters.length === 0) ? 'not-allowed' : 'pointer',
                  }}
                >
                  Create Offering
                </button>
              </div>
            </form>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: ASSIGN TEACHER TO OFFERING                                */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {showAssignTeacherModal && (
          <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(3px)' }}>
            <form onSubmit={handleAssignTeacher} style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 500, width: '92%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                <span style={{ fontSize: 22 }}>👨‍🏫</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Assign Faculty to Class Offering</h3>
              </div>

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Class Offering</label>
                <select
                  required
                  value={assignOfferingId}
                  onChange={e => setAssignOfferingId(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                >
                  <option value="">-- Select Offering --</option>
                  {academicOfferings.map(o => (
                    <option key={o.id} value={o.id}>
                      {o.subject_code} - {o.subject_name} ({o.department_code}, Sec {o.section_name}, Sem {o.semester_number})
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Faculty Member</label>
                <select
                  required
                  value={assignTeacherId}
                  onChange={e => setAssignTeacherId(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                >
                  <option value="">-- Select Faculty --</option>
                  {teachers.map(t => (
                    <option key={t.id} value={t.id}>{t.name} ({t.email})</option>
                  ))}
                </select>
              </div>

              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Role Description</label>
                <input
                  type="text"
                  value={assignRoleDesc}
                  onChange={e => setAssignRoleDesc(e.target.value)}
                  placeholder="e.g. Primary Faculty, Lab Instructor"
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setShowAssignTeacherModal(false)}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Confirm Assignment
                </button>
              </div>
            </form>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: ENROLL STUDENT IN OFFERING                                */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {showEnrollStudentModal && (
          <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(3px)' }}>
            <form onSubmit={handleEnrollStudent} style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 500, width: '92%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                <span style={{ fontSize: 22 }}>🎓</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Enroll Student in Class Offering</h3>
              </div>

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Class Offering</label>
                <select
                  required
                  value={enrollOfferingId}
                  onChange={e => setEnrollOfferingId(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                >
                  <option value="">-- Select Offering --</option>
                  {academicOfferings.map(o => (
                    <option key={o.id} value={o.id}>
                      {o.subject_code} - {o.subject_name} ({o.department_code}, Sec {o.section_name}, Sem {o.semester_number})
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Student</label>
                <select
                  required
                  value={enrollStudentId}
                  onChange={e => setEnrollStudentId(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                >
                  <option value="">-- Select Student --</option>
                  {students.map(s => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.usn || s.email})
                    </option>
                  ))}
                </select>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setShowEnrollStudentModal(false)}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Enroll Student
                </button>
              </div>
            </form>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: ADD DEPARTMENT                                            */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {showDeptModal && (
          <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(3px)' }}>
            <form onSubmit={handleCreateDepartment} style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 440, width: '92%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                <span style={{ fontSize: 22 }}>🏢</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Add Academic Department</h3>
              </div>

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Department Code</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. CSE, ECE, ME"
                  value={newDeptCode}
                  onChange={e => setNewDeptCode(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13, textTransform: 'uppercase' }}
                />
              </div>

              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Department Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Computer Science & Engineering"
                  value={newDeptName}
                  onChange={e => setNewDeptName(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setShowDeptModal(false)}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Save Department
                </button>
              </div>
            </form>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: ADD SUBJECT                                               */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {showSubModal && (
          <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(3px)' }}>
            <form onSubmit={handleCreateSubject} style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 460, width: '92%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                <span style={{ fontSize: 22 }}>📚</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Add Subject / Course</h3>
              </div>

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Subject Code</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 21CS51"
                  value={newSubCode}
                  onChange={e => setNewSubCode(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13, textTransform: 'uppercase' }}
                />
              </div>

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Subject Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Database Management Systems"
                  value={newSubName}
                  onChange={e => setNewSubName(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 20 }}>
                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Department</label>
                  <select
                    value={newSubDeptId}
                    onChange={e => setNewSubDeptId(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                  >
                    <option value="">General / Common</option>
                    {academicDepartments.map(d => (
                      <option key={d.id} value={d.id}>{d.code}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Semester</label>
                  <select
                    value={newSubSem}
                    onChange={e => setNewSubSem(Number(e.target.value))}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                  >
                    {[1, 2, 3, 4, 5, 6, 7, 8].map(s => (
                      <option key={s} value={s}>Semester {s}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setShowSubModal(false)}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Save Subject
                </button>
              </div>
            </form>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: ADD SECTION                                               */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {showSecModal && (
          <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(3px)' }}>
            <form onSubmit={handleCreateSection} style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 440, width: '92%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                <span style={{ fontSize: 22 }}>🏷️</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Add Class Section</h3>
              </div>

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Department</label>
                <select
                  required
                  value={newSecDeptId}
                  onChange={e => setNewSecDeptId(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                >
                  <option value="">-- Select Department --</option>
                  {academicDepartments.map(d => (
                    <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
                  ))}
                </select>
              </div>

              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Section Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. A, B, C"
                  value={newSecName}
                  onChange={e => setNewSecName(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13, textTransform: 'uppercase' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setShowSecModal(false)}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Save Section
                </button>
              </div>
            </form>
          </div>
        )}

        {/* ═════════════════════════════════════════════════════════════════ */}
        {/* MODAL: ADD ACADEMIC YEAR                                         */}
        {/* ═════════════════════════════════════════════════════════════════ */}
        {showYearModal && (
          <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, backdropFilter: 'blur(3px)' }}>
            <form onSubmit={handleCreateYear} style={{ background: '#ffffff', borderRadius: 16, padding: 24, maxWidth: 440, width: '92%', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
                <span style={{ fontSize: 22 }}>📅</span>
                <h3 style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', margin: 0 }}>Add Academic Year</h3>
              </div>

              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 4 }}>Academic Year Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 2025-2026"
                  value={newYearName}
                  onChange={e => setNewYearName(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 13 }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button
                  type="button"
                  onClick={() => setShowYearModal(false)}
                  style={{ padding: '8px 16px', borderRadius: 8, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: 13, fontWeight: 600, cursor: 'pointer' }}
                >
                  Save Academic Year
                </button>
              </div>
            </form>
          </div>
        )}

      </div>
    </AppShell>
  )
}
