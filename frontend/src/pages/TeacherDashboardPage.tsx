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
import { useParams } from 'react-router-dom'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import {
  getTeacherDashboardSummary,
  getTeacherStudents,
  getTeacherStudentDetail,
  getStudentInterventions,
  getTeacherInterventions,
  getStudentInterventionHistory,
  createFacultyIntervention,
  updateFacultyIntervention,
  getInstitutionInterventionHistory,
  getStudentInterventionOutcomes,
  getFacultyTrackingKpis,
  getCohortAcademicReport,
  getStudentAcademicReport,
  exportCohortAcademicReportJson,
  exportCohortAcademicReportPdf,
  exportStudentAcademicReportJson,
  exportStudentAcademicReportPdf,
  getTeacherAssignments,
  type TeacherAssignedOfferingItem,
  type TeacherDashboardSummaryResponse,
  type TeacherStudentListResponse,
  type TeacherStudentListItem,
  type TeacherStudentDetailResponse,
  type FacultyInterventionItem,
  type StudentInterventionsResponse,
  type CohortInterventionSummary,
  type CohortInterventionsResponse,
  type TrackedInterventionItem,
  type InterventionOutcomeItem,
  type StudentInterventionOutcomesResponse,
  type FacultyTrackingKpisResponse,
  type InterventionStatus,
  type CohortAcademicReportResponse,
  type StudentAcademicReportResponse,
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

function getSeverityBadge(severity: string) {
  switch (severity) {
    case 'CRITICAL':
      return { label: 'CRITICAL', bg: 'rgba(239, 68, 68, 0.15)', color: '#b91c1c', border: 'rgba(239, 68, 68, 0.3)' }
    case 'HIGH':
      return { label: 'HIGH', bg: 'rgba(249, 115, 22, 0.15)', color: '#c2410c', border: 'rgba(249, 115, 22, 0.3)' }
    case 'MODERATE':
      return { label: 'MODERATE', bg: 'rgba(234, 179, 8, 0.15)', color: '#a16207', border: 'rgba(234, 179, 8, 0.3)' }
    case 'LOW':
    default:
      return { label: 'LOW', bg: 'rgba(59, 130, 246, 0.15)', color: '#1d4ed8', border: 'rgba(59, 130, 246, 0.3)' }
  }
}

function getInterventionTypeBadge(type: string) {
  switch (type) {
    case 'CONCEPT_SUPPORT':
      return { icon: '💡', label: 'Concept Support', bg: '#eff6ff', color: '#1d4ed8' }
    case 'ANSWER_WRITING_SUPPORT':
      return { icon: '✍️', label: 'Answer Writing Support', bg: '#fdf4ff', color: '#a21caf' }
    case 'SCHEME_ALIGNMENT_SUPPORT':
      return { icon: '📐', label: 'Scheme Alignment Support', bg: '#fef3c7', color: '#b45309' }
    case 'APPLICATION_PRACTICE':
      return { icon: '⚙️', label: 'Application Practice', bg: '#ecfdf5', color: '#047857' }
    case 'REVISION_SUPPORT':
      return { icon: '🔄', label: 'Revision Support', bg: '#fef2f2', color: '#b91c1c' }
    case 'CONSISTENCY_SUPPORT':
      return { icon: '⏱️', label: 'Consistency Support', bg: '#f8fafc', color: '#475569' }
    case 'GENERAL_DIAGNOSTIC_ASSESSMENT':
    case 'DIAGNOSTIC_ASSESSMENT':
      return { icon: '📝', label: 'Diagnostic Assessment', bg: '#f1f5f9', color: '#334155' }
    case 'ONE_ON_ONE_REVIEW':
      return { icon: '🤝', label: '1-on-1 Academic Review', bg: '#fef2f2', color: '#991b1b' }
    case 'ENRICHMENT_FOR_HIGH_PERFORMER':
      return { icon: '🌟', label: 'Enrichment Challenge', bg: '#ecfdf5', color: '#065f46' }
    default:
      return { icon: '🎯', label: type.replace(/_/g, ' '), bg: '#f1f5f9', color: '#475569' }
  }
}

function getStatusBadge(st: string) {
  switch (st) {
    case 'RECOMMENDED':
      return { label: 'Recommended', bg: 'rgba(59, 130, 246, 0.12)', color: '#2563eb', border: 'rgba(59, 130, 246, 0.25)' }
    case 'ACKNOWLEDGED':
      return { label: 'Acknowledged', bg: 'rgba(245, 158, 11, 0.12)', color: '#d97706', border: 'rgba(245, 158, 11, 0.25)' }
    case 'IN_PROGRESS':
      return { label: 'In Progress', bg: 'rgba(99, 102, 241, 0.12)', color: '#4f46e5', border: 'rgba(99, 102, 241, 0.25)' }
    case 'COMPLETED':
      return { label: 'Completed', bg: 'rgba(16, 185, 129, 0.12)', color: '#059669', border: 'rgba(16, 185, 129, 0.25)' }
    case 'DISMISSED':
      return { label: 'Dismissed', bg: 'rgba(148, 163, 184, 0.12)', color: '#64748b', border: 'rgba(148, 163, 184, 0.25)' }
    default:
      return { label: st, bg: '#f1f5f9', color: '#475569', border: '#e2e8f0' }
  }
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function TeacherDashboardPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const { offeringId: routeOfferingId } = useParams<{ offeringId?: string }>()

  // Summary state
  const [summary, setSummary] = useState<TeacherDashboardSummaryResponse | null>(null)
  const [summaryLoading, setSummaryLoading] = useState(true)
  const [summaryError, setSummaryError] = useState<string | null>(null)

  // Students list state
  const [studentsData, setStudentsData] = useState<TeacherStudentListResponse | null>(null)
  const [studentsLoading, setStudentsLoading] = useState(true)
  const [studentsError, setStudentsError] = useState<string | null>(null)

  // Filter & search state (Student directory)
  const [search, setSearch] = useState('')
  const [branch, setBranch] = useState('')
  const [classification, setClassification] = useState('')
  const [hasGaps, setHasGaps] = useState<string>('')
  const [selectedOfferingId, setSelectedOfferingId] = useState<string>(() => routeOfferingId || '')

  useEffect(() => {
    if (routeOfferingId) {
      setSelectedOfferingId(routeOfferingId)
    }
  }, [routeOfferingId])
  const [page, setPage] = useState(1)
  const pageSize = 10

  // Phase 50: Teaching Assignments state
  const [assignments, setAssignments] = useState<TeacherAssignedOfferingItem[]>([])
  const [assignmentsLoading, setAssignmentsLoading] = useState(false)

  // Faculty Action Center state
  const [interventionsData, setInterventionsData] = useState<CohortInterventionsResponse | null>(null)
  const [interventionsLoading, setInterventionsLoading] = useState(true)
  const [interventionsError, setInterventionsError] = useState<string | null>(null)
  const [interventionFilterType, setInterventionFilterType] = useState('')
  const [interventionFilterSeverity, setInterventionFilterSeverity] = useState('')
  const [interventionQuickTab, setInterventionQuickTab] = useState<'ALL' | 'IMMEDIATE' | 'FOLLOWUP' | 'ENRICHMENT' | 'DECLINING'>('ALL')
  const [interventionSearch, setInterventionSearch] = useState('')

  // Phase 39: Faculty Intervention Tracking & Progress Loop state
  const [trackingKpis, setTrackingKpis] = useState<FacultyTrackingKpisResponse | null>(null)
  const [trackedInterventions, setTrackedInterventions] = useState<TrackedInterventionItem[]>([])
  const [trackingLoading, setTrackingLoading] = useState(false)
  const [trackingStatusFilter, setTrackingStatusFilter] = useState<'ALL' | 'ACTIVE' | 'IN_PROGRESS' | 'COMPLETED' | 'DISMISSED'>('ALL')
  const [noteModalItem, setNoteModalItem] = useState<TrackedInterventionItem | null>(null)
  const [noteModalText, setNoteModalText] = useState('')
  const [actionSuccessMsg, setActionSuccessMsg] = useState<string | null>(null)

  // Phase 40: Academic Reporting & Intelligence Export state
  const [reportView, setReportView] = useState<'cohort' | 'student'>('cohort')
  const [reportBranch, setReportBranch] = useState('')
  const [reportSemester, setReportSemester] = useState('')
  const [reportSection, setReportSection] = useState('')
  const [reportClassification, setReportClassification] = useState('')
  const [reportFromDate, setReportFromDate] = useState('')
  const [reportToDate, setReportToDate] = useState('')
  const [cohortReport, setCohortReport] = useState<CohortAcademicReportResponse | null>(null)
  const [cohortReportLoading, setCohortReportLoading] = useState(false)
  const [cohortReportError, setCohortReportError] = useState<string | null>(null)
  const [reportStudentId, setReportStudentId] = useState('')
  const [studentReport, setStudentReport] = useState<StudentAcademicReportResponse | null>(null)
  const [studentReportLoading, setStudentReportLoading] = useState(false)
  const [studentReportError, setStudentReportError] = useState<string | null>(null)
  const [exportLoading, setExportLoading] = useState(false)
  const [pdfExportLoading, setPdfExportLoading] = useState(false)

  // 360 Modal state
  const [selectedStudentId, setSelectedStudentId] = useState<string | null>(null)
  const [studentDetail, setStudentDetail] = useState<TeacherStudentDetailResponse | null>(null)
  const [studentInterventions, setStudentInterventions] = useState<StudentInterventionsResponse | null>(null)
  const [studentHistory, setStudentHistory] = useState<TrackedInterventionItem[]>([])
  const [studentOutcomes, setStudentOutcomes] = useState<StudentInterventionOutcomesResponse | null>(null)
  const [modalReport, setModalReport] = useState<StudentAcademicReportResponse | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [detailError, setDetailError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'overview' | 'performance' | 'gaps' | 'recommendations' | 'interventions' | 'outcomes' | 'report'>('overview')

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
      if (selectedOfferingId) params.offering_id = selectedOfferingId

      const data = await getTeacherStudents(params)
      setStudentsData(data)
    } catch (err) {
      setStudentsError(err instanceof Error ? err.message : 'Failed to load students')
    } finally {
      setStudentsLoading(false)
    }
  }, [page, search, branch, classification, hasGaps, selectedOfferingId])

  // ── Phase 50: Fetch Teaching Assignments ──────────────────────────────────
  const fetchAssignments = useCallback(async () => {
    setAssignmentsLoading(true)
    try {
      const data = await getTeacherAssignments()
      setAssignments(data.assignments || [])
    } catch (err) {
      console.error('Failed to load assignments', err)
    } finally {
      setAssignmentsLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchAssignments()
  }, [fetchAssignments])

  // ── Fetch Interventions (Faculty Action Center) ───────────────────────────
  const fetchInterventions = useCallback(async () => {
    setInterventionsLoading(true)
    setInterventionsError(null)
    try {
      const params: Record<string, any> = {
        limit: 100,
      }
      if (branch.trim()) params.branch = branch.trim()
      if (interventionFilterType.trim()) params.intervention_type = interventionFilterType.trim()
      if (interventionFilterSeverity.trim()) params.severity = interventionFilterSeverity.trim()
      if (interventionSearch.trim()) params.search = interventionSearch.trim()

      const data = await getTeacherInterventions(params)
      setInterventionsData(data)
    } catch (err) {
      setInterventionsError(err instanceof Error ? err.message : 'Failed to load faculty interventions')
    } finally {
      setInterventionsLoading(false)
    }
  }, [branch, interventionFilterType, interventionFilterSeverity, interventionSearch])

  // ── Phase 39: Fetch Tracking & Progress Loop Data ─────────────────────────
  const fetchTrackingData = useCallback(async () => {
    setTrackingLoading(true)
    try {
      const [kpis, historyRes] = await Promise.all([
        getFacultyTrackingKpis().catch(() => null),
        getInstitutionInterventionHistory({ limit: 100 }).catch(() => null),
      ])
      if (kpis) setTrackingKpis(kpis)
      if (historyRes) setTrackedInterventions(historyRes.interventions)
    } finally {
      setTrackingLoading(false)
    }
  }, [])

  // ── Initial Load ───────────────────────────────────────────────────────────
  useEffect(() => {
    fetchSummary()
  }, [fetchSummary])

  useEffect(() => {
    fetchStudents()
  }, [fetchStudents])

  useEffect(() => {
    fetchInterventions()
  }, [fetchInterventions])

  useEffect(() => {
    fetchTrackingData()
  }, [fetchTrackingData])

  // ── Phase 40: Fetch Academic Reporting Data ──────────────────────────────
  const fetchCohortReportData = useCallback(async () => {
    setCohortReportLoading(true)
    setCohortReportError(null)
    try {
      const params: Record<string, any> = {}
      if (reportBranch) params.branch = reportBranch
      if (reportSemester) params.semester = Number(reportSemester)
      if (reportSection) params.section = reportSection
      if (reportClassification) params.classification = reportClassification
      if (reportFromDate) params.from_date = reportFromDate
      if (reportToDate) params.to_date = reportToDate

      const data = await getCohortAcademicReport(params)
      setCohortReport(data)
    } catch (err) {
      setCohortReportError(err instanceof Error ? err.message : 'Failed to load cohort academic report')
    } finally {
      setCohortReportLoading(false)
    }
  }, [reportBranch, reportSemester, reportSection, reportClassification, reportFromDate, reportToDate])

  const fetchStudentReportData = useCallback(async (stId: string) => {
    if (!stId) return
    setStudentReportLoading(true)
    setStudentReportError(null)
    try {
      const data = await getStudentAcademicReport(
        stId,
        reportFromDate || undefined,
        reportToDate || undefined
      )
      setStudentReport(data)
    } catch (err) {
      setStudentReportError(err instanceof Error ? err.message : 'Failed to load student academic report')
    } finally {
      setStudentReportLoading(false)
    }
  }, [reportFromDate, reportToDate])

  useEffect(() => {
    fetchCohortReportData()
  }, [fetchCohortReportData])

  const handleExportCohort = async () => {
    setExportLoading(true)
    try {
      await exportCohortAcademicReportJson({
        branch: reportBranch || undefined,
        semester: reportSemester ? Number(reportSemester) : undefined,
        section: reportSection || undefined,
        classification: reportClassification || undefined,
        from_date: reportFromDate || undefined,
        to_date: reportToDate || undefined,
      })
      setActionSuccessMsg('Cohort academic report exported successfully as JSON.')
      setTimeout(() => setActionSuccessMsg(null), 4000)
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to export cohort report')
    } finally {
      setExportLoading(false)
    }
  }

  const handleExportStudent = async (stId: string) => {
    if (!stId) return
    setExportLoading(true)
    try {
      await exportStudentAcademicReportJson(
        stId,
        reportFromDate || undefined,
        reportToDate || undefined
      )
      setActionSuccessMsg('Student 360° academic report exported successfully as JSON.')
      setTimeout(() => setActionSuccessMsg(null), 4000)
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to export student report')
    } finally {
      setExportLoading(false)
    }
  }

  const handleExportCohortPdf = async () => {
    setPdfExportLoading(true)
    try {
      await exportCohortAcademicReportPdf({
        branch: reportBranch || undefined,
        semester: reportSemester ? Number(reportSemester) : undefined,
        section: reportSection || undefined,
        classification: reportClassification || undefined,
        from_date: reportFromDate || undefined,
        to_date: reportToDate || undefined,
      })
      setActionSuccessMsg('Cohort academic report downloaded successfully as PDF.')
      setTimeout(() => setActionSuccessMsg(null), 4000)
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to download cohort PDF report')
    } finally {
      setPdfExportLoading(false)
    }
  }

  const handleExportStudentPdf = async (stId: string) => {
    if (!stId) return
    setPdfExportLoading(true)
    try {
      await exportStudentAcademicReportPdf(
        stId,
        reportFromDate || undefined,
        reportToDate || undefined
      )
      setActionSuccessMsg('Student 360° academic report downloaded successfully as PDF.')
      setTimeout(() => setActionSuccessMsg(null), 4000)
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to download student PDF report')
    } finally {
      setPdfExportLoading(false)
    }
  }

  // ── Record an intervention from Recommended Directives ────────────────────
  const handleRecordIntervention = async (item: FacultyInterventionItem) => {
    try {
      await createFacultyIntervention(item.student_id, {
        intervention_type: item.intervention_type,
        severity: item.severity,
        priority: item.priority,
        topic: item.topic || undefined,
        reason: item.reason,
        evidence: item.supporting_evidence,
        recommended_action: item.recommended_faculty_action,
        expected_outcome: item.expected_academic_outcome,
        status: 'ACKNOWLEDGED',
      })
      setActionSuccessMsg(`Intervention recorded for ${item.student_name}. Status: ACKNOWLEDGED.`)
      setTimeout(() => setActionSuccessMsg(null), 4000)
      fetchTrackingData()
    } catch (err: any) {
      alert(err instanceof Error ? err.message : 'Failed to record intervention')
    }
  }

  // ── Transition Lifecycle State ─────────────────────────────────────────────
  const handleStatusTransition = async (item: TrackedInterventionItem, newStatus: InterventionStatus) => {
    try {
      await updateFacultyIntervention(item.id, { status: newStatus })
      setActionSuccessMsg(`Intervention for ${item.student_name} transitioned to ${newStatus}.`)
      setTimeout(() => setActionSuccessMsg(null), 4000)
      fetchTrackingData()
      if (selectedStudentId) {
        const [h, o] = await Promise.all([
          getStudentInterventionHistory(selectedStudentId).catch(() => null),
          getStudentInterventionOutcomes(selectedStudentId).catch(() => null),
        ])
        if (h) setStudentHistory(h.interventions)
        if (o) setStudentOutcomes(o)
      }
    } catch (err: any) {
      alert(err instanceof Error ? err.message : 'Failed to update intervention status')
    }
  }

  // ── Save Faculty Academic Note ─────────────────────────────────────────────
  const handleSaveFacultyNote = async () => {
    if (!noteModalItem) return
    try {
      await updateFacultyIntervention(noteModalItem.id, { faculty_note: noteModalText })
      setActionSuccessMsg(`Faculty note saved for ${noteModalItem.student_name}.`)
      setTimeout(() => setActionSuccessMsg(null), 4000)
      setNoteModalItem(null)
      fetchTrackingData()
      if (selectedStudentId) {
        const h = await getStudentInterventionHistory(selectedStudentId).catch(() => null)
        if (h) setStudentHistory(h.interventions)
      }
    } catch (err: any) {
      alert(err instanceof Error ? err.message : 'Failed to save faculty note')
    }
  }

  // ── Fetch Single Student 360 Detail, Interventions, History, & Outcomes ───
  const openStudentDetail = async (
    studentId: string,
    initialTab: 'overview' | 'performance' | 'gaps' | 'recommendations' | 'interventions' | 'outcomes' | 'report' = 'overview'
  ) => {
    setSelectedStudentId(studentId)
    setDetailLoading(true)
    setDetailError(null)
    setActiveTab(initialTab)
    try {
      const [detailData, interventionData, historyData, outcomesData, reportData] = await Promise.all([
        getTeacherStudentDetail(studentId),
        getStudentInterventions(studentId).catch(() => null),
        getStudentInterventionHistory(studentId).catch(() => null),
        getStudentInterventionOutcomes(studentId).catch(() => null),
        getStudentAcademicReport(studentId).catch(() => null),
      ])
      setStudentDetail(detailData)
      setStudentInterventions(interventionData)
      setStudentHistory(historyData?.interventions || [])
      setStudentOutcomes(outcomesData)
      setModalReport(reportData)
    } catch (err) {
      setDetailError(err instanceof Error ? err.message : 'Failed to load student intelligence profile')
    } finally {
      setDetailLoading(false)
    }
  }

  const closeStudentDetail = () => {
    setSelectedStudentId(null)
    setStudentDetail(null)
    setStudentInterventions(null)
    setStudentHistory([])
    setStudentOutcomes(null)
    setModalReport(null)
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

          <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
            <button
              id="teacher-nav-alerts-btn"
              onClick={() => onNav('notifications')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '10px 18px',
                borderRadius: 12,
                border: '1px solid rgba(99,102,241,0.25)',
                background: 'rgba(99,102,241,0.08)',
                color: '#4f46e5',
                fontSize: 13,
                fontWeight: 700,
                cursor: 'pointer',
                boxShadow: '0 2px 8px rgba(99,102,241,0.06)',
                transition: 'all 0.2s',
              }}
            >
              🔔 Academic Alerts
            </button>
            <button
              onClick={() => { fetchSummary(); fetchStudents(); fetchInterventions(); }}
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

        {/* ─── Quick Navigation Bar ─────────────────────────────────────────── */}
        <div style={{
          display: 'flex',
          gap: 8,
          flexWrap: 'wrap',
          alignItems: 'center',
          background: 'rgba(255, 255, 255, 0.85)',
          backdropFilter: 'blur(12px)',
          padding: '10px 16px',
          borderRadius: 16,
          border: '1px solid #e2e8f0',
          boxShadow: '0 2px 8px rgba(0,0,0,0.02)',
        }}>
          <span style={{ fontSize: 12, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.5px', marginRight: 4 }}>
            Quick Jump:
          </span>
          {[
            { id: 'teacher-assignments-section', label: '📚 My Classes' },
            { id: 'teacher-kpis', label: '📊 Cohort Metrics' },
            { id: 'teacher-action-center', label: '⚡ Action Center' },
            { id: 'teacher-progress-loop', label: '📋 Progress Loop' },
            { id: 'teacher-reports', label: '📑 Dossiers & Reports' },
            { id: 'teacher-directory', label: '👥 Student Directory' },
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => {
                const el = document.getElementById(item.id)
                if (el) el.scrollIntoView({ behavior: 'smooth' })
              }}
              style={{
                padding: '6px 14px',
                borderRadius: 10,
                border: '1px solid #e2e8f0',
                background: 'white',
                color: '#334155',
                fontSize: 12,
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                transition: 'all 0.15s',
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.borderColor = '#4f46e5'
                e.currentTarget.style.color = '#4f46e5'
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.borderColor = '#e2e8f0'
                e.currentTarget.style.color = '#334155'
              }}
            >
              {item.label}
            </button>
          ))}
        </div>

        {/* ─── My Teaching Assignments (Phase 50) ─────────────────────────── */}
        <div id="teacher-assignments-section" style={{
          background: 'linear-gradient(135deg, rgba(255,255,255,0.98), rgba(248,250,252,0.95))',
          borderRadius: 20,
          padding: '22px 26px',
          border: '1px solid #e2e8f0',
          boxShadow: '0 4px 20px rgba(15,23,42,0.03)',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12, marginBottom: 14 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{ fontSize: 20 }}>📚</span>
                <h2 style={{ margin: 0, fontSize: 18, fontWeight: 700, color: '#0f172a' }}>My Teaching Assignments</h2>
                <span style={{ background: '#e0e7ff', color: '#4338ca', fontSize: 11, fontWeight: 700, padding: '2px 8px', borderRadius: 12 }}>
                  {assignments.length} {assignments.length === 1 ? 'Class Offering' : 'Class Offerings'}
                </span>
              </div>
              <p style={{ margin: '4px 0 0', fontSize: 13, color: '#64748b' }}>
                Granular academic access control: student data, dossiers, interventions, and reports are scoped to your assigned offerings.
              </p>
            </div>

            {assignments.length > 0 && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <label htmlFor="assignment-scope-select" style={{ fontSize: 13, fontWeight: 600, color: '#475569' }}>Filter Offering:</label>
                <select
                  id="assignment-scope-select"
                  value={selectedOfferingId}
                  onChange={(e) => setSelectedOfferingId(e.target.value)}
                  style={{
                    padding: '8px 14px',
                    borderRadius: 10,
                    border: '1px solid #cbd5e1',
                    background: 'white',
                    fontSize: 13,
                    fontWeight: 600,
                    color: '#1e293b',
                    cursor: 'pointer',
                  }}
                >
                  <option value="">All My Classes ({summary?.total_students || 0} students)</option>
                  {assignments.map(a => (
                    <option key={a.offering_id} value={a.offering_id}>
                      {a.subject_code} - {a.subject_name} ({a.section_name} • Sem {a.semester_number})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {assignmentsLoading ? (
            <div style={{ padding: '20px 0', textAlign: 'center', color: '#64748b', fontSize: 13 }}>
              Loading teaching assignments...
            </div>
          ) : assignments.length === 0 ? (
            <div style={{
              background: 'rgba(245, 158, 11, 0.08)',
              border: '1px solid rgba(245, 158, 11, 0.25)',
              borderRadius: 14,
              padding: '16px 20px',
              display: 'flex',
              alignItems: 'flex-start',
              gap: 14,
            }}>
              <span style={{ fontSize: 24 }}>⚠️</span>
              <div>
                <div style={{ fontSize: 14, fontWeight: 700, color: '#92400e', marginBottom: 2 }}>
                  No Active Teaching Assignments
                </div>
                <div style={{ fontSize: 13, color: '#b45309', lineHeight: 1.4 }}>
                  You have not been assigned to any class offerings or subjects yet. Under the Phase 50 academic authorization model, student dossiers and reports are accessible only for assigned classes. Please contact your college administrator to assign your subjects and sections.
                </div>
              </div>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: 12 }}>
              {assignments.map(a => {
                const isSelected = selectedOfferingId === a.offering_id
                return (
                  <div
                    key={a.assignment_id}
                    onClick={() => setSelectedOfferingId(isSelected ? '' : a.offering_id)}
                    style={{
                      padding: '14px 16px',
                      borderRadius: 12,
                      border: isSelected ? '2px solid #4f46e5' : '1px solid #e2e8f0',
                      background: isSelected ? 'rgba(99, 102, 241, 0.05)' : 'white',
                      cursor: 'pointer',
                      transition: 'all 0.15s',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: 6,
                      boxShadow: isSelected ? '0 4px 12px rgba(99,102,241,0.1)' : '0 1px 3px rgba(0,0,0,0.02)',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: 11, fontWeight: 700, color: '#4f46e5', background: 'rgba(99,102,241,0.1)', padding: '2px 7px', borderRadius: 6 }}>
                        {a.subject_code}
                      </span>
                      <span style={{ fontSize: 11, color: '#64748b', fontWeight: 600 }}>
                        {a.academic_year}
                      </span>
                    </div>
                    <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>
                      {a.subject_name}
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 12, color: '#64748b', borderTop: '1px solid #f1f5f9', paddingTop: 6 }}>
                      <span>
                        <strong>{a.department_code}</strong> • Sem {a.semester_number} • Sec {a.section_name}
                      </span>
                      <span style={{ fontWeight: 700, color: '#059669' }}>
                        👥 {a.enrolled_students_count} students
                      </span>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>

        {/* ─── Cohort KPI Cards ───────────────────────────────────────────── */}
        <div id="teacher-kpis"></div>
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

        {/* ─── Phase 38: Academic Intervention & Faculty Action Center ──────── */}
        <div id="teacher-action-center" style={{
          background: 'linear-gradient(180deg, #ffffff 0%, #fbfcfd 100%)',
          borderRadius: 24,
          padding: 28,
          border: '1px solid #e2e8f0',
          boxShadow: '0 6px 24px rgba(0,0,0,0.02)',
        }}>
          {/* Action Center Header */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 16, marginBottom: 20 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
                <span style={{ fontSize: 22 }}>⚡</span>
                <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800, color: '#0f172a' }}>
                  Academic Intervention & Faculty Action Center
                </h2>
                <span style={{
                  fontSize: 11,
                  fontWeight: 700,
                  padding: '3px 8px',
                  borderRadius: 12,
                  background: 'rgba(99, 102, 241, 0.1)',
                  color: '#4f46e5',
                }}>
                  PHASE 38 DIRECTIVES
                </span>
              </div>
              <p style={{ margin: 0, fontSize: 13, color: '#64748b' }}>
                Deterministic, evidence-grounded pedagogical intervention directives derived from Phase 33–37 academic intelligence.
              </p>
            </div>

            <button
              onClick={() => fetchInterventions()}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                padding: '8px 14px',
                borderRadius: 10,
                border: '1px solid #cbd5e1',
                background: 'white',
                color: '#475569',
                fontSize: 12,
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              🔄 Refresh Directives
            </button>
          </div>

          {/* Intervention KPI Cards */}
          {interventionsData?.summary && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 14, marginBottom: 20 }}>
              {/* Immediate Attention */}
              <div
                onClick={() => setInterventionQuickTab('IMMEDIATE')}
                style={{
                  background: interventionQuickTab === 'IMMEDIATE' ? '#fff1f2' : '#ffffff',
                  borderRadius: 16,
                  padding: 18,
                  border: `1px solid ${interventionQuickTab === 'IMMEDIATE' ? '#fecdd3' : '#fee2e2'}`,
                  cursor: 'pointer',
                  transition: 'all 0.2s',
                  boxShadow: '0 2px 8px rgba(225, 29, 72, 0.04)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: '#be123c', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                    🚨 Immediate Attention
                  </span>
                  <span style={{ fontSize: 11, padding: '2px 6px', borderRadius: 8, background: '#fecdd3', color: '#9f1239', fontWeight: 700 }}>
                    Critical / High
                  </span>
                </div>
                <div style={{ fontSize: 28, fontWeight: 800, color: '#9f1239' }}>
                  {interventionsData.summary.immediate_attention_count}
                </div>
                <div style={{ fontSize: 12, color: '#be123c', marginTop: 4 }}>
                  High-priority support directives
                </div>
              </div>

              {/* Recommended Follow-ups */}
              <div
                onClick={() => setInterventionQuickTab('FOLLOWUP')}
                style={{
                  background: interventionQuickTab === 'FOLLOWUP' ? '#fffbeb' : '#ffffff',
                  borderRadius: 16,
                  padding: 18,
                  border: `1px solid ${interventionQuickTab === 'FOLLOWUP' ? '#fde68a' : '#fef3c7'}`,
                  cursor: 'pointer',
                  transition: 'all 0.2s',
                  boxShadow: '0 2px 8px rgba(217, 119, 6, 0.04)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: '#b45309', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                    📋 Recommended Follow-ups
                  </span>
                  <span style={{ fontSize: 11, padding: '2px 6px', borderRadius: 8, background: '#fde68a', color: '#92400e', fontWeight: 700 }}>
                    Moderate
                  </span>
                </div>
                <div style={{ fontSize: 28, fontWeight: 800, color: '#b45309' }}>
                  {interventionsData.summary.monitoring_count}
                </div>
                <div style={{ fontSize: 12, color: '#b45309', marginTop: 4 }}>
                  Curricular reinforcement required
                </div>
              </div>

              {/* Enrichment Opportunities */}
              <div
                onClick={() => setInterventionQuickTab('ENRICHMENT')}
                style={{
                  background: interventionQuickTab === 'ENRICHMENT' ? '#f0fdf4' : '#ffffff',
                  borderRadius: 16,
                  padding: 18,
                  border: `1px solid ${interventionQuickTab === 'ENRICHMENT' ? '#bbf7d0' : '#dcfce7'}`,
                  cursor: 'pointer',
                  transition: 'all 0.2s',
                  boxShadow: '0 2px 8px rgba(5, 150, 105, 0.04)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: '#047857', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                    🌟 Enrichment Challenges
                  </span>
                  <span style={{ fontSize: 11, padding: '2px 6px', borderRadius: 8, background: '#bbf7d0', color: '#065f46', fontWeight: 700 }}>
                    Advanced
                  </span>
                </div>
                <div style={{ fontSize: 28, fontWeight: 800, color: '#047857' }}>
                  {interventionsData.summary.enrichment_count}
                </div>
                <div style={{ fontSize: 12, color: '#047857', marginTop: 4 }}>
                  High-performing student extension
                </div>
              </div>

              {/* Declining Trajectories */}
              <div
                onClick={() => setInterventionQuickTab('DECLINING')}
                style={{
                  background: interventionQuickTab === 'DECLINING' ? '#fef2f2' : '#ffffff',
                  borderRadius: 16,
                  padding: 18,
                  border: `1px solid ${interventionQuickTab === 'DECLINING' ? '#fecaca' : '#fee2e2'}`,
                  cursor: 'pointer',
                  transition: 'all 0.2s',
                  boxShadow: '0 2px 8px rgba(220, 38, 38, 0.04)',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                  <span style={{ fontSize: 12, fontWeight: 700, color: '#dc2626', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                    📉 Declining Trajectory
                  </span>
                  <span style={{ fontSize: 11, padding: '2px 6px', borderRadius: 8, background: '#fee2e2', color: '#991b1b', fontWeight: 700 }}>
                    Watchlist
                  </span>
                </div>
                <div style={{ fontSize: 28, fontWeight: 800, color: '#dc2626' }}>
                  {interventionsData.summary.declining_students_count}
                </div>
                <div style={{ fontSize: 12, color: '#dc2626', marginTop: 4 }}>
                  Escalated priority interventions
                </div>
              </div>
            </div>
          )}

          {/* Institutional Context Highlights Banner */}
          {interventionsData?.summary && (
            <div style={{
              background: '#f8fafc',
              border: '1px solid #e2e8f0',
              borderRadius: 14,
              padding: '12px 18px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: 12,
              marginBottom: 20,
              fontSize: 13,
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 16, flexWrap: 'wrap' }}>
                <span style={{ color: '#64748b' }}>
                  📊 Leading Institutional Need: <strong style={{ color: '#1e293b' }}>{interventionsData.summary.most_common_intervention?.replace(/_/g, ' ') || 'None identified'}</strong>
                </span>
                <span style={{ color: '#e2e8f0' }}>|</span>
                <span style={{ color: '#64748b' }}>
                  🎯 Prevalent Academic Gap: <strong style={{ color: '#1e293b' }}>{interventionsData.summary.most_common_gap?.replace(/_/g, ' ') || 'None identified'}</strong>
                </span>
              </div>
              <div style={{ color: '#475569', fontWeight: 600 }}>
                Total Active Directives: {interventionsData.total_count}
              </div>
            </div>
          )}

          {/* Quick Filter Tabs & Controls */}
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            gap: 14,
            marginBottom: 20,
            padding: 16,
            background: '#f8fafc',
            borderRadius: 16,
            border: '1px solid #e2e8f0',
          }}>
            {/* Quick Filter Pills */}
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {[
                { key: 'ALL', label: `All Directives (${interventionsData?.total_count ?? 0})` },
                { key: 'IMMEDIATE', label: `🚨 Immediate Attention (${interventionsData?.summary?.immediate_attention_count ?? 0})` },
                { key: 'FOLLOWUP', label: `📋 Recommended Follow-ups (${interventionsData?.summary?.monitoring_count ?? 0})` },
                { key: 'ENRICHMENT', label: `🌟 Enrichment Opportunities (${interventionsData?.summary?.enrichment_count ?? 0})` },
                { key: 'DECLINING', label: `📉 Declining Trajectories (${interventionsData?.summary?.declining_students_count ?? 0})` },
              ].map((tab) => (
                <button
                  key={tab.key}
                  onClick={() => setInterventionQuickTab(tab.key as any)}
                  style={{
                    padding: '6px 14px',
                    borderRadius: 20,
                    border: interventionQuickTab === tab.key ? '1px solid #4f46e5' : '1px solid #cbd5e1',
                    background: interventionQuickTab === tab.key ? '#4f46e5' : '#ffffff',
                    color: interventionQuickTab === tab.key ? '#ffffff' : '#475569',
                    fontSize: 12,
                    fontWeight: 600,
                    cursor: 'pointer',
                    transition: 'all 0.15s',
                  }}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {/* Granular Filters Bar */}
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
              {/* Search */}
              <div style={{ flex: '1 1 200px' }}>
                <input
                  type="text"
                  placeholder="Filter directives by student name or USN..."
                  value={interventionSearch}
                  onChange={(e) => setInterventionSearch(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 10,
                    border: '1px solid #cbd5e1',
                    fontSize: 13,
                    outline: 'none',
                    background: 'white',
                  }}
                />
              </div>

              {/* Intervention Type Filter */}
              <div style={{ flex: '0 1 200px' }}>
                <select
                  value={interventionFilterType}
                  onChange={(e) => setInterventionFilterType(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 10,
                    border: '1px solid #cbd5e1',
                    fontSize: 13,
                    outline: 'none',
                    background: 'white',
                  }}
                >
                  <option value="">All Intervention Types</option>
                  <option value="CONCEPT_SUPPORT">Concept Support</option>
                  <option value="ANSWER_WRITING_SUPPORT">Answer Writing Support</option>
                  <option value="SCHEME_ALIGNMENT_SUPPORT">Scheme Alignment Support</option>
                  <option value="APPLICATION_PRACTICE">Application Practice</option>
                  <option value="REVISION_SUPPORT">Revision Support</option>
                  <option value="CONSISTENCY_SUPPORT">Consistency Support</option>
                  <option value="GENERAL_DIAGNOSTIC_ASSESSMENT">Diagnostic Assessment</option>
                  <option value="ENRICHMENT_FOR_HIGH_PERFORMER">Enrichment Challenge</option>
                </select>
              </div>

              {/* Severity Filter */}
              <div style={{ flex: '0 1 160px' }}>
                <select
                  value={interventionFilterSeverity}
                  onChange={(e) => setInterventionFilterSeverity(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 10,
                    border: '1px solid #cbd5e1',
                    fontSize: 13,
                    outline: 'none',
                    background: 'white',
                  }}
                >
                  <option value="">All Severities</option>
                  <option value="CRITICAL">Critical</option>
                  <option value="HIGH">High</option>
                  <option value="MODERATE">Moderate</option>
                  <option value="LOW">Low</option>
                </select>
              </div>

              {/* Clear Filters */}
              <button
                onClick={() => {
                  setInterventionFilterType('')
                  setInterventionFilterSeverity('')
                  setInterventionSearch('')
                  setInterventionQuickTab('ALL')
                }}
                style={{
                  padding: '8px 14px',
                  borderRadius: 10,
                  border: '1px solid #cbd5e1',
                  background: 'white',
                  fontSize: 13,
                  color: '#64748b',
                  cursor: 'pointer',
                }}
              >
                Reset Directives
              </button>
            </div>
          </div>

          {/* Directives Feed */}
          {interventionsLoading ? (
            <div style={{ padding: 40, textAlign: 'center', color: '#64748b' }}>
              Deriving prioritized pedagogical interventions...
            </div>
          ) : interventionsError ? (
            <div style={{ padding: 20, background: '#fef2f2', color: '#dc2626', borderRadius: 12 }}>
              ⚠️ {interventionsError}
            </div>
          ) : !interventionsData || interventionsData.interventions.length === 0 ? (
            <div style={{ padding: 40, textAlign: 'center', color: '#94a3b8' }}>
              No faculty intervention directives match the current filters.
            </div>
          ) : (
            (() => {
              const displayedItems = (interventionsData.interventions || []).filter((item: FacultyInterventionItem) => {
                if (interventionQuickTab === 'IMMEDIATE') {
                  return item.severity === 'CRITICAL' || item.severity === 'HIGH'
                }
                if (interventionQuickTab === 'FOLLOWUP') {
                  return item.severity === 'MODERATE'
                }
                if (interventionQuickTab === 'ENRICHMENT') {
                  return item.intervention_type === 'ENRICHMENT_FOR_HIGH_PERFORMER'
                }
                if (interventionQuickTab === 'DECLINING') {
                  return item.performance_trend === 'declining'
                }
                return true
              })

              if (displayedItems.length === 0) {
                return (
                  <div style={{ padding: 40, textAlign: 'center', color: '#94a3b8', background: '#f8fafc', borderRadius: 14 }}>
                    No directives found in this view category.
                  </div>
                )
              }

              return (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  {displayedItems.map((item: FacultyInterventionItem) => {
                    const sevBadge = getSeverityBadge(item.severity)
                    const typeBadge = getInterventionTypeBadge(item.intervention_type)

                    return (
                      <div
                        key={item.id}
                        style={{
                          background: 'white',
                          borderRadius: 16,
                          padding: '18px 20px',
                          border: `1px solid ${item.severity === 'CRITICAL' ? '#fecaca' : item.severity === 'HIGH' ? '#fed7aa' : '#e2e8f0'}`,
                          borderLeft: `5px solid ${sevBadge.color}`,
                          boxShadow: '0 2px 10px rgba(0,0,0,0.02)',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: 12,
                          transition: 'transform 0.15s, box-shadow 0.15s',
                        }}
                      >
                        {/* Directive Header */}
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 10 }}>
                          <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginBottom: 4 }}>
                              <span style={{
                                fontSize: 11,
                                fontWeight: 800,
                                padding: '3px 8px',
                                borderRadius: 8,
                                background: sevBadge.bg,
                                color: sevBadge.color,
                                border: `1px solid ${sevBadge.border}`,
                              }}>
                                {sevBadge.label}
                              </span>
                              <span style={{
                                fontSize: 11,
                                fontWeight: 700,
                                padding: '3px 8px',
                                borderRadius: 8,
                                background: '#f1f5f9',
                                color: '#475569',
                              }}>
                                Priority Rank #{item.priority}
                              </span>
                              <span style={{
                                fontSize: 12,
                                fontWeight: 600,
                                padding: '2px 8px',
                                borderRadius: 6,
                                background: typeBadge.bg,
                                color: typeBadge.color,
                              }}>
                                {typeBadge.icon} {typeBadge.label}
                              </span>
                              {item.performance_trend === 'declining' && (
                                <span style={{
                                  fontSize: 11,
                                  fontWeight: 700,
                                  padding: '2px 8px',
                                  borderRadius: 6,
                                  background: '#fee2e2',
                                  color: '#dc2626',
                                }}>
                                  ⚠️ Declining Trend
                                </span>
                              )}
                            </div>
                            <h3 style={{ margin: '4px 0 0 0', fontSize: 16, fontWeight: 800, color: '#0f172a' }}>
                              {typeBadge.label}
                            </h3>
                          </div>

                          {/* Student Snapshot & Drill-down Button */}
                          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                            <div style={{ textAlign: 'right' }}>
                              <div style={{ fontWeight: 700, fontSize: 13, color: '#1e293b' }}>
                                {item.student_name}
                              </div>
                              <div style={{ fontSize: 11, color: '#64748b' }}>
                                {item.usn ? `USN: ${item.usn}` : 'Student'} • {item.branch || 'General'} {item.semester ? `(Sem ${item.semester})` : ''}
                              </div>
                            </div>

                            <div style={{ display: 'flex', gap: 8 }}>
                              <button
                                onClick={() => handleRecordIntervention(item)}
                                style={{
                                  padding: '8px 12px',
                                  borderRadius: 8,
                                  border: '1px solid #4f46e5',
                                  background: '#4f46e5',
                                  color: 'white',
                                  fontWeight: 700,
                                  fontSize: 12,
                                  cursor: 'pointer',
                                  whiteSpace: 'nowrap',
                                  transition: 'all 0.15s',
                                }}
                              >
                                + Track in Center
                              </button>
                              <button
                                onClick={() => openStudentDetail(item.student_id, 'interventions')}
                                style={{
                                  padding: '8px 12px',
                                  borderRadius: 8,
                                  border: '1px solid #cbd5e1',
                                  background: '#f8fafc',
                                  color: '#4f46e5',
                                  fontWeight: 700,
                                  fontSize: 12,
                                  cursor: 'pointer',
                                  whiteSpace: 'nowrap',
                                  transition: 'all 0.15s',
                                }}
                              >
                                Action Plan →
                              </button>
                            </div>
                          </div>
                        </div>

                        {/* Rationale & Evidence */}
                        <div style={{ background: '#f8fafc', padding: 12, borderRadius: 10, border: '1px solid #e2e8f0' }}>
                          <div style={{ fontSize: 12, fontWeight: 700, color: '#334155', marginBottom: 4 }}>
                            🔍 Rationale & Diagnostic Evidence:
                          </div>
                          <div style={{ fontSize: 13, color: '#475569', lineHeight: 1.5, marginBottom: 6 }}>
                            {item.reason}
                          </div>
                          {item.supporting_evidence.length > 0 && (
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                              {item.supporting_evidence.map((ev: string, ei: number) => (
                                <span key={ei} style={{ fontSize: 11, padding: '2px 8px', borderRadius: 6, background: 'white', border: '1px solid #cbd5e1', color: '#475569' }}>
                                  • {ev}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>

                        {/* Faculty Action Box */}
                        <div style={{
                          background: '#eff6ff',
                          border: '1px solid #bfdbfe',
                          borderRadius: 12,
                          padding: '12px 14px',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: 4,
                        }}>
                          <div style={{ fontSize: 11, fontWeight: 800, color: '#1e40af', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                            👨‍🏫 Recommended Faculty Action:
                          </div>
                          <div style={{ fontSize: 13, color: '#1e3a8a', fontWeight: 600, lineHeight: 1.5 }}>
                            {item.recommended_faculty_action}
                          </div>
                        </div>

                        {/* Outcome & Recommendation */}
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 10, fontSize: 12 }}>
                          <div style={{ background: '#ecfdf5', padding: 10, borderRadius: 10, border: '1px solid #a7f3d0' }}>
                            <strong style={{ color: '#065f46' }}>🎯 Target Outcome: </strong>
                            <span style={{ color: '#064e3b', fontWeight: 600 }}>{item.expected_academic_outcome}</span>
                          </div>
                          {item.related_recommendation && (
                            <div style={{ background: '#fdf4ff', padding: 10, borderRadius: 10, border: '1px solid #f5d0fe' }}>
                              <strong style={{ color: '#86198f' }}>📚 Student Recommendation: </strong>
                              <span style={{ color: '#701a75' }}>{item.related_recommendation}</span>
                            </div>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )
            })()
          )}
        </div>

        {/* ─── Phase 39: Faculty Intervention Tracking & Student Progress Loop ─ */}
        <div id="teacher-progress-loop" style={{
          background: 'white',
          borderRadius: 24,
          padding: 28,
          border: '1px solid #e2e8f0',
          boxShadow: '0 6px 24px rgba(0,0,0,0.02)',
          display: 'flex',
          flexDirection: 'column',
          gap: 20,
        }}>
          {/* Section Header */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 16 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                <span style={{ fontSize: 20 }}>📋</span>
                <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800, color: '#0f172a' }}>
                  Faculty Intervention Tracking & Progress Loop
                </h2>
                <span style={{
                  background: 'rgba(99,102,241,0.1)',
                  color: '#4f46e5',
                  fontSize: 11,
                  fontWeight: 700,
                  padding: '2px 8px',
                  borderRadius: 12,
                }}>
                  Lifecycle & Progress
                </span>
              </div>
              <p style={{ margin: 0, fontSize: 13, color: '#64748b' }}>
                Track pedagogical interventions from recommendation through acknowledgment and completion, log academic notes, and monitor student recovery loops.
              </p>
            </div>

            {actionSuccessMsg && (
              <div style={{
                background: '#ecfdf5',
                border: '1px solid #a7f3d0',
                borderRadius: 10,
                padding: '6px 14px',
                color: '#065f46',
                fontSize: 12,
                fontWeight: 600,
                display: 'flex',
                alignItems: 'center',
                gap: 6,
              }}>
                <span>✓</span> {actionSuccessMsg}
              </div>
            )}
          </div>

          {/* KPI Summary Cards */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: 14 }}>
            <div style={{ background: '#f8fafc', padding: '16px 18px', borderRadius: 16, border: '1px solid #e2e8f0' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: '#64748b', marginBottom: 4 }}>Active Directives</div>
              <div style={{ fontSize: 24, fontWeight: 800, color: '#0f172a' }}>
                {trackingKpis?.active_interventions_count ?? 0}
              </div>
              <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 4 }}>Under active teacher care</div>
            </div>

            <div style={{ background: 'rgba(16,185,129,0.06)', padding: '16px 18px', borderRadius: 16, border: '1px solid rgba(16,185,129,0.2)' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: '#047857', marginBottom: 4 }}>Completed this Cycle</div>
              <div style={{ fontSize: 24, fontWeight: 800, color: '#065f46' }}>
                {trackingKpis?.completed_count ?? 0}
              </div>
              <div style={{ fontSize: 11, color: '#059669', marginTop: 4 }}>Remedial goals delivered</div>
            </div>

            <div style={{ background: 'rgba(59,130,246,0.06)', padding: '16px 18px', borderRadius: 16, border: '1px solid rgba(59,130,246,0.2)' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: '#1d4ed8', marginBottom: 4 }}>Students Improved</div>
              <div style={{ fontSize: 24, fontWeight: 800, color: '#1e40af' }}>
                {trackingKpis?.students_improved_count ?? 0}
              </div>
              <div style={{ fontSize: 11, color: '#2563eb', marginTop: 4 }}>Post-intervention score shift</div>
            </div>

            <div style={{ background: 'rgba(239,68,68,0.06)', padding: '16px 18px', borderRadius: 16, border: '1px solid rgba(239,68,68,0.2)' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: '#b91c1c', marginBottom: 4 }}>Requiring Follow-up</div>
              <div style={{ fontSize: 24, fontWeight: 800, color: '#991b1b' }}>
                {trackingKpis?.students_requiring_followup_count ?? 0}
              </div>
              <div style={{ fontSize: 11, color: '#dc2626', marginTop: 4 }}>Critical / declining trajectory</div>
            </div>

            <div style={{ background: '#f1f5f9', padding: '16px 18px', borderRadius: 16, border: '1px solid #cbd5e1' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: '#475569', marginBottom: 4 }}>Awaiting Evaluation</div>
              <div style={{ fontSize: 24, fontWeight: 800, color: '#334155' }}>
                {trackingKpis?.insufficient_followup_count ?? 0}
              </div>
              <div style={{ fontSize: 11, color: '#64748b', marginTop: 4 }}>Awaiting follow-up attempts</div>
            </div>
          </div>

          {/* Filter Pills */}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', borderBottom: '1px solid #f1f5f9', paddingBottom: 12 }}>
            {[
              { key: 'ALL', label: `All Tracked (${trackedInterventions.length})` },
              { key: 'ACTIVE', label: 'Active & In-Progress' },
              { key: 'COMPLETED', label: 'Completed' },
              { key: 'DISMISSED', label: 'Dismissed' },
            ].map((tab) => (
              <button
                key={tab.key}
                onClick={() => setTrackingStatusFilter(tab.key as any)}
                style={{
                  padding: '7px 14px',
                  borderRadius: 20,
                  border: trackingStatusFilter === tab.key ? '1px solid #4f46e5' : '1px solid #e2e8f0',
                  background: trackingStatusFilter === tab.key ? '#4f46e5' : '#f8fafc',
                  color: trackingStatusFilter === tab.key ? 'white' : '#475569',
                  fontSize: 12,
                  fontWeight: 700,
                  cursor: 'pointer',
                  transition: 'all 0.15s',
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Tracked Items Feed */}
          {trackingLoading ? (
            <div style={{ padding: 40, textAlign: 'center', color: '#64748b' }}>
              Loading institution intervention lifecycle records...
            </div>
          ) : trackedInterventions.length === 0 ? (
            <div style={{ padding: 40, textAlign: 'center', color: '#94a3b8' }}>
              No faculty interventions recorded yet. Click <strong>+ Track in Center</strong> on any recommended directive above to begin tracking.
            </div>
          ) : (
            (() => {
              const filteredTracked = trackedInterventions.filter((item) => {
                if (trackingStatusFilter === 'ACTIVE') {
                  return item.status === 'RECOMMENDED' || item.status === 'ACKNOWLEDGED' || item.status === 'IN_PROGRESS'
                }
                if (trackingStatusFilter === 'COMPLETED') return item.status === 'COMPLETED'
                if (trackingStatusFilter === 'DISMISSED') return item.status === 'DISMISSED'
                return true
              })

              if (filteredTracked.length === 0) {
                return (
                  <div style={{ padding: 30, textAlign: 'center', color: '#94a3b8' }}>
                    No interventions found for filter: {trackingStatusFilter}.
                  </div>
                )
              }

              return (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  {filteredTracked.map((item) => {
                    const stBadge = getStatusBadge(item.status)
                    const sevBadge = getSeverityBadge(item.severity)
                    const typeBadge = getInterventionTypeBadge(item.intervention_type)

                    return (
                      <div
                        key={item.id}
                        style={{
                          background: '#f8fafc',
                          border: '1px solid #e2e8f0',
                          borderRadius: 16,
                          padding: 18,
                          display: 'flex',
                          flexDirection: 'column',
                          gap: 12,
                          transition: 'all 0.2s',
                        }}
                      >
                        {/* Top row: Status, Type, Priority, Student, Action Buttons */}
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 12 }}>
                          <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginBottom: 4 }}>
                              <span style={{
                                fontSize: 11,
                                fontWeight: 800,
                                padding: '3px 9px',
                                borderRadius: 8,
                                background: stBadge.bg,
                                color: stBadge.color,
                                border: `1px solid ${stBadge.border}`,
                                textTransform: 'uppercase',
                              }}>
                                {stBadge.label}
                              </span>
                              <span style={{
                                fontSize: 11,
                                fontWeight: 800,
                                padding: '3px 8px',
                                borderRadius: 8,
                                background: sevBadge.bg,
                                color: sevBadge.color,
                                border: `1px solid ${sevBadge.border}`,
                              }}>
                                {sevBadge.label}
                              </span>
                              <span style={{
                                fontSize: 12,
                                fontWeight: 600,
                                padding: '2px 8px',
                                borderRadius: 6,
                                background: typeBadge.bg,
                                color: typeBadge.color,
                              }}>
                                {typeBadge.icon} {typeBadge.label}
                              </span>
                              {item.topic && (
                                <span style={{ fontSize: 12, fontWeight: 700, color: '#334155' }}>
                                  • {item.topic}
                                </span>
                              )}
                            </div>
                            <div style={{ fontSize: 14, fontWeight: 800, color: '#0f172a' }}>
                              {item.student_name}
                              <span style={{ fontSize: 12, color: '#64748b', fontWeight: 500, marginLeft: 8 }}>
                                {item.usn ? `USN: ${item.usn}` : ''} {item.branch ? `• ${item.branch}` : ''} {item.semester ? `(Sem ${item.semester})` : ''}
                              </span>
                            </div>
                          </div>

                          {/* Lifecycle State Controls */}
                          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
                            {item.status === 'RECOMMENDED' && (
                              <>
                                <button
                                  onClick={() => handleStatusTransition(item, 'ACKNOWLEDGED')}
                                  style={{
                                    padding: '6px 12px',
                                    borderRadius: 8,
                                    border: '1px solid #f59e0b',
                                    background: '#fef3c7',
                                    color: '#b45309',
                                    fontSize: 12,
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                  }}
                                >
                                  ✓ Acknowledge
                                </button>
                                <button
                                  onClick={() => handleStatusTransition(item, 'IN_PROGRESS')}
                                  style={{
                                    padding: '6px 12px',
                                    borderRadius: 8,
                                    border: '1px solid #6366f1',
                                    background: '#e0e7ff',
                                    color: '#4338ca',
                                    fontSize: 12,
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                  }}
                                >
                                  ▶ Start
                                </button>
                                <button
                                  onClick={() => handleStatusTransition(item, 'DISMISSED')}
                                  style={{
                                    padding: '6px 10px',
                                    borderRadius: 8,
                                    border: '1px solid #cbd5e1',
                                    background: 'white',
                                    color: '#64748b',
                                    fontSize: 12,
                                    cursor: 'pointer',
                                  }}
                                >
                                  Dismiss
                                </button>
                              </>
                            )}

                            {item.status === 'ACKNOWLEDGED' && (
                              <>
                                <button
                                  onClick={() => handleStatusTransition(item, 'IN_PROGRESS')}
                                  style={{
                                    padding: '6px 12px',
                                    borderRadius: 8,
                                    border: '1px solid #6366f1',
                                    background: '#e0e7ff',
                                    color: '#4338ca',
                                    fontSize: 12,
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                  }}
                                >
                                  ▶ Start / In-Progress
                                </button>
                                <button
                                  onClick={() => handleStatusTransition(item, 'COMPLETED')}
                                  style={{
                                    padding: '6px 12px',
                                    borderRadius: 8,
                                    border: '1px solid #10b981',
                                    background: '#d1fae5',
                                    color: '#065f46',
                                    fontSize: 12,
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                  }}
                                >
                                  ✓ Mark Completed
                                </button>
                                <button
                                  onClick={() => handleStatusTransition(item, 'DISMISSED')}
                                  style={{
                                    padding: '6px 10px',
                                    borderRadius: 8,
                                    border: '1px solid #cbd5e1',
                                    background: 'white',
                                    color: '#64748b',
                                    fontSize: 12,
                                    cursor: 'pointer',
                                  }}
                                >
                                  Dismiss
                                </button>
                              </>
                            )}

                            {item.status === 'IN_PROGRESS' && (
                              <>
                                <button
                                  onClick={() => handleStatusTransition(item, 'COMPLETED')}
                                  style={{
                                    padding: '6px 12px',
                                    borderRadius: 8,
                                    border: '1px solid #10b981',
                                    background: '#d1fae5',
                                    color: '#065f46',
                                    fontSize: 12,
                                    fontWeight: 700,
                                    cursor: 'pointer',
                                  }}
                                >
                                  ✓ Mark Completed
                                </button>
                                <button
                                  onClick={() => handleStatusTransition(item, 'DISMISSED')}
                                  style={{
                                    padding: '6px 10px',
                                    borderRadius: 8,
                                    border: '1px solid #cbd5e1',
                                    background: 'white',
                                    color: '#64748b',
                                    fontSize: 12,
                                    cursor: 'pointer',
                                  }}
                                >
                                  Dismiss
                                </button>
                              </>
                            )}

                            <button
                              onClick={() => {
                                setNoteModalItem(item)
                                setNoteModalText(item.faculty_note || '')
                              }}
                              style={{
                                padding: '6px 10px',
                                borderRadius: 8,
                                border: '1px solid #cbd5e1',
                                background: 'white',
                                color: '#334155',
                                fontSize: 12,
                                fontWeight: 600,
                                cursor: 'pointer',
                              }}
                            >
                              {item.faculty_note ? '📝 Edit Note' : '+ Note'}
                            </button>

                            <button
                              onClick={() => openStudentDetail(item.student_id, 'outcomes')}
                              style={{
                                padding: '6px 12px',
                                borderRadius: 8,
                                border: '1px solid #c7d2fe',
                                background: '#eef2ff',
                                color: '#4338ca',
                                fontSize: 12,
                                fontWeight: 700,
                                cursor: 'pointer',
                              }}
                            >
                              Progress Loop →
                            </button>
                          </div>
                        </div>

                        {/* Directives & Rationale */}
                        <div style={{ fontSize: 13, color: '#334155', lineHeight: 1.5 }}>
                          <strong>Action: </strong> {item.recommended_action}
                        </div>

                        {/* Faculty Note display */}
                        {item.faculty_note && (
                          <div style={{
                            background: '#fffbeb',
                            border: '1px solid #fef3c7',
                            padding: '8px 12px',
                            borderRadius: 10,
                            fontSize: 12,
                            color: '#92400e',
                          }}>
                            <strong>Faculty Academic Note: </strong> {item.faculty_note}
                          </div>
                        )}

                        {/* Timestamps */}
                        <div style={{ display: 'flex', gap: 16, fontSize: 11, color: '#94a3b8' }}>
                          <span>Created: {new Date(item.created_at).toLocaleDateString()}</span>
                          {item.acknowledged_at && <span>Acknowledged: {new Date(item.acknowledged_at).toLocaleDateString()}</span>}
                          {item.completed_at && <span>Completed: {new Date(item.completed_at).toLocaleDateString()}</span>}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )
            })()
          )}
        </div>

        {/* ─── Phase 40: Academic Reporting & Intelligence Export ─────────── */}
        <div style={{
          background: 'white',
          borderRadius: 24,
          padding: 28,
          border: '1px solid #e2e8f0',
          boxShadow: '0 6px 24px rgba(0,0,0,0.02)',
          display: 'flex',
          flexDirection: 'column',
          gap: 22,
        }}>
          {/* Header & Mode Selector */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 16 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                <span style={{ fontSize: 20 }}>📊</span>
                <h2 style={{ margin: 0, fontSize: 18, fontWeight: 800, color: '#0f172a' }}>
                  Academic Reporting & Intelligence Export
                </h2>
                <span style={{
                  background: 'rgba(79, 70, 229, 0.1)',
                  color: '#4f46e5',
                  fontSize: 11,
                  fontWeight: 700,
                  padding: '2px 8px',
                  borderRadius: 12,
                }}>
                  Official Dossiers
                </span>
              </div>
              <p style={{ margin: 0, fontSize: 13, color: '#64748b' }}>
                Aggregate 360° student intelligence and institution-wide cohort trends with reporting period filters and downloadable JSON exports.
              </p>
            </div>

            {/* View Mode Switcher */}
            <div style={{ display: 'flex', background: '#f1f5f9', padding: 4, borderRadius: 12, gap: 4 }}>
              <button
                onClick={() => setReportView('cohort')}
                style={{
                  padding: '6px 14px',
                  borderRadius: 8,
                  border: 'none',
                  background: reportView === 'cohort' ? 'white' : 'transparent',
                  color: reportView === 'cohort' ? '#4f46e5' : '#64748b',
                  fontWeight: reportView === 'cohort' ? 700 : 500,
                  fontSize: 12,
                  cursor: 'pointer',
                  boxShadow: reportView === 'cohort' ? '0 2px 4px rgba(0,0,0,0.05)' : 'none',
                }}
              >
                🏫 Cohort Intelligence Report
              </button>
              <button
                onClick={() => setReportView('student')}
                style={{
                  padding: '6px 14px',
                  borderRadius: 8,
                  border: 'none',
                  background: reportView === 'student' ? 'white' : 'transparent',
                  color: reportView === 'student' ? '#4f46e5' : '#64748b',
                  fontWeight: reportView === 'student' ? 700 : 500,
                  fontSize: 12,
                  cursor: 'pointer',
                  boxShadow: reportView === 'student' ? '0 2px 4px rgba(0,0,0,0.05)' : 'none',
                }}
              >
                👤 Student 360° Report
              </button>
            </div>
          </div>

          {/* Report Filter & Export Toolbar */}
          <div style={{
            background: '#f8fafc',
            borderRadius: 16,
            padding: '16px 20px',
            border: '1px solid #e2e8f0',
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            gap: 12,
          }}>
            {reportView === 'cohort' ? (
              <>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4, minWidth: 110 }}>
                  <label style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>Branch</label>
                  <input
                    type="text"
                    value={reportBranch}
                    onChange={(e) => setReportBranch(e.target.value)}
                    placeholder="e.g. CSE"
                    style={{ padding: '6px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, outline: 'none', background: 'white' }}
                  />
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4, minWidth: 90 }}>
                  <label style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>Semester</label>
                  <select
                    value={reportSemester}
                    onChange={(e) => setReportSemester(e.target.value)}
                    style={{ padding: '6px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, outline: 'none', background: 'white' }}
                  >
                    <option value="">All</option>
                    {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
                      <option key={s} value={s}>Sem {s}</option>
                    ))}
                  </select>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4, minWidth: 80 }}>
                  <label style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>Section</label>
                  <input
                    type="text"
                    value={reportSection}
                    onChange={(e) => setReportSection(e.target.value)}
                    placeholder="e.g. A"
                    style={{ padding: '6px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, outline: 'none', background: 'white' }}
                  />
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4, minWidth: 130 }}>
                  <label style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>Learner Type</label>
                  <select
                    value={reportClassification}
                    onChange={(e) => setReportClassification(e.target.value)}
                    style={{ padding: '6px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, outline: 'none', background: 'white' }}
                  >
                    <option value="">All Types</option>
                    <option value="HIGH_PERFORMING">High Performing</option>
                    <option value="GOOD">Good</option>
                    <option value="DEVELOPING">Developing</option>
                    <option value="AT_RISK">At-Risk</option>
                    <option value="INCONSISTENT">Inconsistent</option>
                  </select>
                </div>
              </>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4, minWidth: 260 }}>
                <label style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>Select Student</label>
                <select
                  value={reportStudentId}
                  onChange={(e) => {
                    const sid = e.target.value
                    setReportStudentId(sid)
                    if (sid) fetchStudentReportData(sid)
                  }}
                  style={{ padding: '6px 10px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, outline: 'none', background: 'white' }}
                >
                  <option value="">Choose a student...</option>
                  {studentsData?.students.map((st) => (
                    <option key={st.id} value={st.id}>
                      {st.full_name} ({st.usn}) — {st.branch || 'General'}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Date Filters */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4, minWidth: 125 }}>
              <label style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>From Date</label>
              <input
                type="date"
                value={reportFromDate}
                onChange={(e) => setReportFromDate(e.target.value)}
                style={{ padding: '5px 8px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, outline: 'none', background: 'white' }}
              />
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4, minWidth: 125 }}>
              <label style={{ fontSize: 11, fontWeight: 700, color: '#475569' }}>To Date</label>
              <input
                type="date"
                value={reportToDate}
                onChange={(e) => setReportToDate(e.target.value)}
                style={{ padding: '5px 8px', borderRadius: 8, border: '1px solid #cbd5e1', fontSize: 12, outline: 'none', background: 'white' }}
              />
            </div>

            {/* Action Buttons */}
            <div style={{ display: 'flex', alignItems: 'flex-end', gap: 8, marginTop: 'auto', paddingTop: 16 }}>
              <button
                onClick={() => {
                  if (reportView === 'cohort') fetchCohortReportData()
                  else if (reportStudentId) fetchStudentReportData(reportStudentId)
                }}
                style={{
                  padding: '7px 14px',
                  borderRadius: 8,
                  border: 'none',
                  background: '#4f46e5',
                  color: 'white',
                  fontSize: 12,
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                Filter Period
              </button>
              <button
                onClick={() => {
                  setReportBranch('')
                  setReportSemester('')
                  setReportSection('')
                  setReportClassification('')
                  setReportFromDate('')
                  setReportToDate('')
                }}
                style={{
                  padding: '7px 12px',
                  borderRadius: 8,
                  border: '1px solid #cbd5e1',
                  background: 'white',
                  color: '#64748b',
                  fontSize: 12,
                  cursor: 'pointer',
                }}
              >
                Reset
              </button>

              {reportView === 'cohort' ? (
                <div style={{ display: 'flex', gap: 6 }}>
                  <button
                    onClick={handleExportCohort}
                    disabled={exportLoading || pdfExportLoading || cohortReportLoading}
                    style={{
                      padding: '7px 14px',
                      borderRadius: 8,
                      border: '1px solid #4f46e5',
                      background: '#eef2ff',
                      color: '#4338ca',
                      fontSize: 12,
                      fontWeight: 700,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 6,
                    }}
                  >
                    {exportLoading ? 'Exporting...' : '⬇️ Export Cohort JSON'}
                  </button>
                  <button
                    onClick={handleExportCohortPdf}
                    disabled={exportLoading || pdfExportLoading || cohortReportLoading}
                    style={{
                      padding: '7px 14px',
                      borderRadius: 8,
                      border: '1px solid #0284c7',
                      background: '#f0f9ff',
                      color: '#0284c7',
                      fontSize: 12,
                      fontWeight: 700,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 6,
                    }}
                  >
                    {pdfExportLoading ? 'Generating PDF...' : '📄 Download Cohort PDF'}
                  </button>
                </div>
              ) : (
                <div style={{ display: 'flex', gap: 6 }}>
                  <button
                    onClick={() => reportStudentId && handleExportStudent(reportStudentId)}
                    disabled={exportLoading || pdfExportLoading || studentReportLoading || !reportStudentId}
                    style={{
                      padding: '7px 14px',
                      borderRadius: 8,
                      border: '1px solid #4f46e5',
                      background: '#eef2ff',
                      color: '#4338ca',
                      fontSize: 12,
                      fontWeight: 700,
                      cursor: reportStudentId ? 'pointer' : 'not-allowed',
                      opacity: reportStudentId ? 1 : 0.6,
                      display: 'flex',
                      alignItems: 'center',
                      gap: 6,
                    }}
                  >
                    {exportLoading ? 'Exporting...' : '⬇️ Export 360° JSON'}
                  </button>
                  <button
                    onClick={() => reportStudentId && handleExportStudentPdf(reportStudentId)}
                    disabled={exportLoading || pdfExportLoading || studentReportLoading || !reportStudentId}
                    style={{
                      padding: '7px 14px',
                      borderRadius: 8,
                      border: '1px solid #0284c7',
                      background: '#f0f9ff',
                      color: '#0284c7',
                      fontSize: 12,
                      fontWeight: 700,
                      cursor: reportStudentId ? 'pointer' : 'not-allowed',
                      opacity: reportStudentId ? 1 : 0.6,
                      display: 'flex',
                      alignItems: 'center',
                      gap: 6,
                    }}
                  >
                    {pdfExportLoading ? 'Generating PDF...' : '📄 Download PDF'}
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* VIEW A: COHORT ACADEMIC REPORT */}
          {reportView === 'cohort' && (
            <div>
              {cohortReportLoading ? (
                <div style={{ padding: 40, textAlign: 'center', color: '#64748b' }}>
                  Compiling institution cohort academic report...
                </div>
              ) : cohortReportError ? (
                <div style={{ padding: 20, background: '#fef2f2', color: '#dc2626', borderRadius: 12 }}>
                  ⚠️ {cohortReportError}
                </div>
              ) : !cohortReport ? (
                <div style={{ padding: 40, textAlign: 'center', color: '#94a3b8' }}>
                  No cohort data available for selected filters.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                  {/* Reporting Metadata Banner */}
                  <div style={{
                    background: '#f8fafc',
                    border: '1px solid #e2e8f0',
                    borderRadius: 14,
                    padding: '12px 16px',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    flexWrap: 'wrap',
                    gap: 12,
                    fontSize: 12,
                    color: '#475569',
                  }}>
                    <div>
                      Institution: <strong style={{ color: '#0f172a' }}>{cohortReport.institution_name}</strong> • Reporting Period: <strong style={{ color: '#0f172a' }}>{cohortReport.report_metadata.reporting_period}</strong>
                    </div>
                    <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
                      <span>Evaluations Analyzed: <strong>{cohortReport.report_metadata.evaluation_count}</strong></span>
                      <span style={{
                        padding: '2px 8px',
                        borderRadius: 6,
                        fontSize: 11,
                        fontWeight: 700,
                        background: cohortReport.report_metadata.data_sufficiency === 'sufficient' ? '#ecfdf5' : '#fffbeb',
                        color: cohortReport.report_metadata.data_sufficiency === 'sufficient' ? '#065f46' : '#92400e',
                      }}>
                        Data: {cohortReport.report_metadata.data_sufficiency.toUpperCase()}
                      </span>
                    </div>
                  </div>

                  {/* Summary Metric Cards */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 14 }}>
                    <div style={{ background: '#f8fafc', padding: 18, borderRadius: 16, border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 12, color: '#64748b', fontWeight: 600 }}>Total Students Enrolled</div>
                      <div style={{ fontSize: 28, fontWeight: 800, color: '#0f172a', marginTop: 4 }}>
                        {cohortReport.cohort_summary.total_students}
                      </div>
                      <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>In current filter scope</div>
                    </div>
                    <div style={{ background: '#ecfdf5', padding: 18, borderRadius: 16, border: '1px solid #bbf7d0' }}>
                      <div style={{ fontSize: 12, color: '#065f46', fontWeight: 600 }}>Sufficient Data Cohort</div>
                      <div style={{ fontSize: 28, fontWeight: 800, color: '#047857', marginTop: 4 }}>
                        {cohortReport.cohort_summary.students_with_sufficient_data}
                      </div>
                      <div style={{ fontSize: 12, color: '#065f46', marginTop: 2 }}>≥ 2 evaluation attempts</div>
                    </div>
                    <div style={{ background: '#fffbeb', padding: 18, borderRadius: 16, border: '1px solid #fde68a' }}>
                      <div style={{ fontSize: 12, color: '#92400e', fontWeight: 600 }}>Insufficient Data (Emerging)</div>
                      <div style={{ fontSize: 28, fontWeight: 800, color: '#b45309', marginTop: 4 }}>
                        {cohortReport.cohort_summary.students_with_insufficient_data}
                      </div>
                      <div style={{ fontSize: 12, color: '#92400e', marginTop: 2 }}>Awaiting more evaluations</div>
                    </div>
                    <div style={{ background: '#eff6ff', padding: 18, borderRadius: 16, border: '1px solid #bfdbfe' }}>
                      <div style={{ fontSize: 12, color: '#1e40af', fontWeight: 600 }}>Active Interventions</div>
                      <div style={{ fontSize: 28, fontWeight: 800, color: '#1d4ed8', marginTop: 4 }}>
                        {cohortReport.intervention_statistics.active_in_flight}
                      </div>
                      <div style={{ fontSize: 12, color: '#1e40af', marginTop: 2 }}>Of {cohortReport.intervention_statistics.total_recorded_interventions} recorded</div>
                    </div>
                  </div>

                  {/* Learner Distribution & Longitudinal Trends */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 16 }}>
                    {/* Learner Distribution */}
                    <div style={{ background: 'white', padding: 20, borderRadius: 16, border: '1px solid #e2e8f0' }}>
                      <h4 style={{ margin: '0 0 14px 0', fontSize: 14, fontWeight: 700, color: '#0f172a' }}>
                        👥 Learner Distribution
                      </h4>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        {Object.entries(cohortReport.learner_distribution).map(([cls, count]) => {
                          const badge = getClassificationBadge(cls)
                          const total = cohortReport.cohort_summary.total_students || 1
                          const pct = Math.round((count / total) * 100)
                          return (
                            <div key={cls} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 12px', background: badge.bg, borderRadius: 10 }}>
                              <span style={{ fontSize: 12, fontWeight: 700, color: badge.color }}>{badge.label}</span>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                <span style={{ fontSize: 11, color: badge.color }}>{pct}%</span>
                                <span style={{ fontSize: 14, fontWeight: 800, color: badge.color }}>{count}</span>
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    </div>

                    {/* Longitudinal Trends & Progress Loop */}
                    <div style={{ background: 'white', padding: 20, borderRadius: 16, border: '1px solid #e2e8f0' }}>
                      <h4 style={{ margin: '0 0 14px 0', fontSize: 14, fontWeight: 700, color: '#0f172a' }}>
                        📈 Trajectories & Progress Loop
                      </h4>
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 8, marginBottom: 16 }}>
                        <div style={{ background: '#ecfdf5', padding: 10, borderRadius: 10, textAlign: 'center' }}>
                          <div style={{ fontSize: 11, color: '#065f46', fontWeight: 600 }}>Improving</div>
                          <div style={{ fontSize: 18, fontWeight: 800, color: '#047857' }}>
                            {cohortReport.performance_trajectory_distribution.improving || 0}
                          </div>
                        </div>
                        <div style={{ background: '#eff6ff', padding: 10, borderRadius: 10, textAlign: 'center' }}>
                          <div style={{ fontSize: 11, color: '#1e40af', fontWeight: 600 }}>Stable</div>
                          <div style={{ fontSize: 18, fontWeight: 800, color: '#1d4ed8' }}>
                            {cohortReport.performance_trajectory_distribution.stable || 0}
                          </div>
                        </div>
                        <div style={{ background: '#fff1f2', padding: 10, borderRadius: 10, textAlign: 'center' }}>
                          <div style={{ fontSize: 11, color: '#9f1239', fontWeight: 600 }}>Declining</div>
                          <div style={{ fontSize: 18, fontWeight: 800, color: '#be123c' }}>
                            {cohortReport.performance_trajectory_distribution.declining || 0}
                          </div>
                        </div>
                      </div>

                      <div style={{ fontSize: 12, fontWeight: 700, color: '#475569', marginBottom: 8 }}>
                        Intervention Evaluation Outcomes ({cohortReport.intervention_outcome_summary.total_evaluated_interventions} completed):
                      </div>
                      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', fontSize: 11 }}>
                        <span style={{ padding: '3px 8px', borderRadius: 6, background: '#d1fae5', color: '#065f46', fontWeight: 700 }}>
                          Improved: {cohortReport.intervention_outcome_summary.improved_count}
                        </span>
                        <span style={{ padding: '3px 8px', borderRadius: 6, background: '#dbeafe', color: '#1e40af', fontWeight: 700 }}>
                          Stable: {cohortReport.intervention_outcome_summary.stable_count}
                        </span>
                        <span style={{ padding: '3px 8px', borderRadius: 6, background: '#fee2e2', color: '#991b1b', fontWeight: 700 }}>
                          Declined: {cohortReport.intervention_outcome_summary.declined_count}
                        </span>
                        <span style={{ padding: '3px 8px', borderRadius: 6, background: '#f1f5f9', color: '#475569', fontWeight: 600 }}>
                          Insufficient Data: {cohortReport.intervention_outcome_summary.insufficient_data_count}
                        </span>
                        {cohortReport.intervention_outcome_summary.average_score_delta !== null && cohortReport.intervention_outcome_summary.average_score_delta !== undefined && (
                          <span style={{ padding: '3px 8px', borderRadius: 6, background: '#e0e7ff', color: '#3730a3', fontWeight: 700 }}>
                            Avg Score Delta: {cohortReport.intervention_outcome_summary.average_score_delta > 0 ? '+' : ''}{cohortReport.intervention_outcome_summary.average_score_delta}%
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Common Learning Gaps */}
                  {cohortReport.common_learning_gaps.length > 0 && (
                    <div style={{ background: 'white', padding: 20, borderRadius: 16, border: '1px solid #e2e8f0' }}>
                      <h4 style={{ margin: '0 0 12px 0', fontSize: 14, fontWeight: 700, color: '#0f172a' }}>
                        🎯 Common Curricular Learning Needs
                      </h4>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                        {cohortReport.common_learning_gaps.map((gap, i) => (
                          <div key={i} style={{ background: '#f8fafc', padding: '12px 14px', borderRadius: 12, border: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
                            <div>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                <span style={{ fontSize: 13, fontWeight: 700, color: '#1e293b' }}>{gap.topic}</span>
                                <span style={{ fontSize: 11, padding: '2px 6px', borderRadius: 4, background: '#fee2e2', color: '#991b1b', fontWeight: 700 }}>{gap.severity}</span>
                                <span style={{ fontSize: 11, color: '#64748b' }}>({gap.gap_type.replace(/_/g, ' ')})</span>
                              </div>
                              {gap.recommended_action && (
                                <div style={{ fontSize: 12, color: '#475569', marginTop: 4 }}>
                                  💡 <strong>Guidance:</strong> {gap.recommended_action}
                                </div>
                              )}
                            </div>
                            <div style={{ fontSize: 12, fontWeight: 700, color: '#4f46e5', background: '#eef2ff', padding: '4px 10px', borderRadius: 8 }}>
                              {gap.affected_students_count} students affected
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Highlight Cohorts: Attention & Enrichment */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: 16 }}>
                    {/* Support Cohort */}
                    <div style={{ background: '#fffafa', border: '1px solid #fecaca', borderRadius: 16, padding: 18 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                        <h4 style={{ margin: 0, fontSize: 14, fontWeight: 700, color: '#991b1b' }}>
                          💡 Recommended for Faculty Support ({cohortReport.students_needing_attention.length})
                        </h4>
                      </div>
                      {cohortReport.students_needing_attention.length === 0 ? (
                        <div style={{ fontSize: 12, color: '#64748b' }}>No students currently flagged for immediate support in this filter scope.</div>
                      ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 260, overflowY: 'auto' }}>
                          {cohortReport.students_needing_attention.map((st) => (
                            <div
                              key={st.student_id}
                              onClick={() => openStudentDetail(st.student_id)}
                              style={{ padding: '8px 12px', background: 'white', border: '1px solid #fee2e2', borderRadius: 10, cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                            >
                              <div>
                                <div style={{ fontSize: 12, fontWeight: 700, color: '#1e293b' }}>{st.full_name} ({st.usn})</div>
                                <div style={{ fontSize: 11, color: '#b91c1c' }}>{st.primary_attention_reason}</div>
                              </div>
                              <div style={{ textAlign: 'right' }}>
                                <div style={{ fontSize: 12, fontWeight: 800, color: '#0f172a' }}>{st.overall_score !== null ? `${st.overall_score}%` : '—'}</div>
                                <div style={{ fontSize: 10, color: '#64748b' }}>{st.trend || 'stable'}</div>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>

                    {/* Enrichment Cohort */}
                    <div style={{ background: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: 16, padding: 18 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                        <h4 style={{ margin: 0, fontSize: 14, fontWeight: 700, color: '#166534' }}>
                          🌟 Recommended for Academic Enrichment ({cohortReport.high_performing_students.length})
                        </h4>
                      </div>
                      {cohortReport.high_performing_students.length === 0 ? (
                        <div style={{ fontSize: 12, color: '#64748b' }}>No high-performing students identified in this filter scope.</div>
                      ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 260, overflowY: 'auto' }}>
                          {cohortReport.high_performing_students.map((st) => (
                            <div
                              key={st.student_id}
                              onClick={() => openStudentDetail(st.student_id)}
                              style={{ padding: '8px 12px', background: 'white', border: '1px solid #bbf7d0', borderRadius: 10, cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                            >
                              <div>
                                <div style={{ fontSize: 12, fontWeight: 700, color: '#1e293b' }}>{st.full_name} ({st.usn})</div>
                                <div style={{ fontSize: 11, color: '#15803d' }}>{st.enrichment_opportunity}</div>
                              </div>
                              <div style={{ textAlign: 'right' }}>
                                <div style={{ fontSize: 12, fontWeight: 800, color: '#0f172a' }}>{st.overall_score !== null ? `${st.overall_score}%` : '—'}</div>
                                <div style={{ fontSize: 10, color: '#64748b' }}>{st.trend || 'improving'}</div>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* VIEW B: INDIVIDUAL STUDENT 360° REPORT */}
          {reportView === 'student' && (
            <div>
              {!reportStudentId ? (
                <div style={{ padding: 40, textAlign: 'center', color: '#94a3b8', background: '#f8fafc', borderRadius: 16 }}>
                  Select a student from the dropdown above to view their comprehensive 360° Academic Dossier.
                </div>
              ) : studentReportLoading ? (
                <div style={{ padding: 40, textAlign: 'center', color: '#64748b' }}>
                  Compiling 360° student academic report...
                </div>
              ) : studentReportError ? (
                <div style={{ padding: 20, background: '#fef2f2', color: '#dc2626', borderRadius: 12 }}>
                  ⚠️ {studentReportError}
                </div>
              ) : !studentReport ? (
                <div style={{ padding: 40, textAlign: 'center', color: '#94a3b8' }}>
                  No report data available for the selected student.
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
                  {/* Student Identity & Metadata Banner */}
                  <div style={{
                    background: 'linear-gradient(135deg, #f8fafc, #edf2f7)',
                    borderRadius: 16,
                    padding: 20,
                    border: '1px solid #e2e8f0',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    flexWrap: 'wrap',
                    gap: 14,
                  }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <h3 style={{ margin: 0, fontSize: 17, fontWeight: 800, color: '#0f172a' }}>
                          {studentReport.student_identity.full_name}
                        </h3>
                        <span style={{ fontSize: 12, padding: '2px 8px', borderRadius: 6, background: '#e2e8f0', color: '#334155', fontWeight: 700 }}>
                          USN: {studentReport.student_identity.usn}
                        </span>
                        <span style={{
                          fontSize: 11,
                          fontWeight: 700,
                          padding: '2px 8px',
                          borderRadius: 6,
                          background: studentReport.report_metadata.data_sufficiency === 'sufficient' ? '#ecfdf5' : '#fffbeb',
                          color: studentReport.report_metadata.data_sufficiency === 'sufficient' ? '#065f46' : '#92400e',
                        }}>
                          Data Sufficiency: {studentReport.report_metadata.data_sufficiency.toUpperCase()}
                        </span>
                      </div>
                      <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>
                        {studentReport.student_identity.institution_name} • {studentReport.student_identity.branch || 'General'}
                        {studentReport.student_identity.semester ? ` • Semester ${studentReport.student_identity.semester}` : ''}
                        {studentReport.student_identity.section ? ` • Section ${studentReport.student_identity.section}` : ''}
                      </div>
                    </div>

                    <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                      <button
                        onClick={() => handleExportStudent(studentReport.student_identity.id)}
                        disabled={exportLoading || pdfExportLoading}
                        style={{
                          padding: '8px 16px',
                          borderRadius: 8,
                          border: '1px solid #4f46e5',
                          background: '#4f46e5',
                          color: 'white',
                          fontSize: 12,
                          fontWeight: 700,
                          cursor: 'pointer',
                        }}
                      >
                        {exportLoading ? 'Exporting...' : '⬇️ Download 360° JSON'}
                      </button>
                      <button
                        onClick={() => handleExportStudentPdf(studentReport.student_identity.id)}
                        disabled={exportLoading || pdfExportLoading}
                        style={{
                          padding: '8px 16px',
                          borderRadius: 8,
                          border: '1px solid #0284c7',
                          background: '#0284c7',
                          color: 'white',
                          fontSize: 12,
                          fontWeight: 700,
                          cursor: 'pointer',
                        }}
                      >
                        {pdfExportLoading ? 'Generating PDF...' : '📄 Download PDF'}
                      </button>
                      <button
                        onClick={() => openStudentDetail(studentReport.student_identity.id)}
                        style={{
                          padding: '8px 14px',
                          borderRadius: 8,
                          border: '1px solid #cbd5e1',
                          background: 'white',
                          color: '#475569',
                          fontSize: 12,
                          fontWeight: 600,
                          cursor: 'pointer',
                        }}
                      >
                        Open Full Dossier →
                      </button>
                    </div>
                  </div>

                  {/* Key Intelligence Metrics Grid */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12 }}>
                    <div style={{ background: '#f8fafc', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 11, color: '#64748b', fontWeight: 600 }}>Overall Performance</div>
                      <div style={{ fontSize: 22, fontWeight: 800, color: '#0f172a', marginTop: 2 }}>
                        {studentReport.performance_summary.overall_score !== null && studentReport.performance_summary.overall_score !== undefined
                          ? `${studentReport.performance_summary.overall_score}%`
                          : '—'}
                      </div>
                      <div style={{ fontSize: 11, color: '#64748b' }}>Recent: {studentReport.performance_summary.recent_score !== null && studentReport.performance_summary.recent_score !== undefined ? `${studentReport.performance_summary.recent_score}%` : '—'}</div>
                    </div>
                    <div style={{ background: '#f8fafc', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 11, color: '#64748b', fontWeight: 600 }}>Longitudinal Trend</div>
                      <div style={{ fontSize: 18, fontWeight: 800, color: '#4f46e5', marginTop: 4, textTransform: 'capitalize' }}>
                        {studentReport.performance_summary.trend}
                      </div>
                      <div style={{ fontSize: 11, color: '#64748b' }}>{studentReport.performance_summary.evaluations_count} evaluations analyzed</div>
                    </div>
                    <div style={{ background: '#f8fafc', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 11, color: '#64748b', fontWeight: 600 }}>Classification</div>
                      <div style={{ fontSize: 16, fontWeight: 800, color: '#059669', marginTop: 4 }}>
                        {studentReport.learner_classification.classification_label}
                      </div>
                      <div style={{ fontSize: 11, color: '#64748b' }}>Confidence: {studentReport.learner_classification.confidence}</div>
                    </div>
                    <div style={{ background: '#f8fafc', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: 11, color: '#64748b', fontWeight: 600 }}>Diagnosed Needs</div>
                      <div style={{ fontSize: 22, fontWeight: 800, color: '#e11d48', marginTop: 2 }}>
                        {studentReport.learning_gaps.length}
                      </div>
                      <div style={{ fontSize: 11, color: '#64748b' }}>Active curriculum gaps</div>
                    </div>
                  </div>

                  {/* Learner Diagnostic Rationale */}
                  <div style={{ background: 'white', padding: 16, borderRadius: 14, border: '1px solid #e2e8f0' }}>
                    <div style={{ fontSize: 12, fontWeight: 700, color: '#334155', marginBottom: 4 }}>Explainable Diagnostic Rationale:</div>
                    <div style={{ fontSize: 13, color: '#475569', lineHeight: 1.5 }}>
                      {studentReport.learner_classification.rationale}
                    </div>
                  </div>

                  {/* Strengths & Focus Areas */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
                    <div style={{ background: '#f0fdf4', padding: 14, borderRadius: 12, border: '1px solid #bbf7d0' }}>
                      <div style={{ fontSize: 12, fontWeight: 700, color: '#166534', marginBottom: 6 }}>Academic Strengths:</div>
                      {studentReport.performance_summary.strengths.length > 0 ? (
                        <ul style={{ margin: 0, paddingLeft: 16, fontSize: 12, color: '#14532d' }}>
                          {studentReport.performance_summary.strengths.map((st, i) => <li key={i}>{st}</li>)}
                        </ul>
                      ) : (
                        <div style={{ fontSize: 12, color: '#64748b' }}>Baseline still developing</div>
                      )}
                    </div>
                    <div style={{ background: '#fffaf0', padding: 14, borderRadius: 12, border: '1px solid #feebc8' }}>
                      <div style={{ fontSize: 12, fontWeight: 700, color: '#9a3412', marginBottom: 6 }}>Focus Areas:</div>
                      {studentReport.performance_summary.attention_areas.length > 0 ? (
                        <ul style={{ margin: 0, paddingLeft: 16, fontSize: 12, color: '#7c2d12' }}>
                          {studentReport.performance_summary.attention_areas.map((ar, i) => <li key={i}>{ar}</li>)}
                        </ul>
                      ) : (
                        <div style={{ fontSize: 12, color: '#64748b' }}>No acute attention flags</div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* ─── Searchable & Filterable Student Directory ────────────────────── */}
        <div id="teacher-directory" style={{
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
                { key: 'interventions', label: `Directives (${studentInterventions?.total_interventions || 0})` },
                { key: 'outcomes', label: `Progress Loop & History (${studentHistory.length})` },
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

                  {/* TAB 5: FACULTY INTERVENTIONS */}
                  {activeTab === 'interventions' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                      {/* Summary Banner */}
                      <div style={{
                        background: 'linear-gradient(135deg, #f8fafc, #f1f5f9)',
                        borderRadius: 16,
                        padding: 16,
                        border: '1px solid #e2e8f0',
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        flexWrap: 'wrap',
                        gap: 12,
                      }}>
                        <div>
                          <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                            Academic Intervention Dossier
                          </div>
                          <div style={{ fontSize: 15, fontWeight: 700, color: '#0f172a', marginTop: 2 }}>
                            {studentInterventions?.total_interventions || 0} Recommended Faculty Action{studentInterventions?.total_interventions === 1 ? '' : 's'}
                          </div>
                        </div>
                        <div style={{ display: 'flex', gap: 10 }}>
                          <span style={{ fontSize: 12, padding: '4px 10px', borderRadius: 10, background: 'white', border: '1px solid #cbd5e1', color: '#334155', fontWeight: 600 }}>
                            State: <strong>{studentInterventions?.learner_classification.replace(/_/g, ' ') || '—'}</strong>
                          </span>
                          <span style={{ fontSize: 12, padding: '4px 10px', borderRadius: 10, background: 'white', border: '1px solid #cbd5e1', color: '#334155', fontWeight: 600 }}>
                            Average: <strong>{studentDetail?.performance_profile?.overall_performance_score !== undefined ? `${studentDetail.performance_profile.overall_performance_score}%` : '—'}</strong>
                          </span>
                          <span style={{ fontSize: 12, padding: '4px 10px', borderRadius: 10, background: 'white', border: '1px solid #cbd5e1', color: '#334155', fontWeight: 600 }}>
                            Trajectory: <strong>{studentDetail?.performance_profile?.improvement_trend || studentInterventions?.interventions[0]?.performance_trend || '—'}</strong>
                          </span>
                        </div>
                      </div>

                      {!studentInterventions || studentInterventions.interventions.length === 0 ? (
                        <div style={{ padding: 40, textAlign: 'center', color: '#059669', background: '#f0fdf4', borderRadius: 16, border: '1px solid #bbf7d0' }}>
                          ✨ No active faculty interventions required! The student's academic progress is well-aligned with curriculum milestones.
                        </div>
                      ) : (
                        studentInterventions.interventions.map((item: FacultyInterventionItem) => {
                          const sevBadge = getSeverityBadge(item.severity)
                          const typeBadge = getInterventionTypeBadge(item.intervention_type)
                          return (
                            <div
                              key={item.id}
                              style={{
                                padding: 20,
                                background: '#ffffff',
                                borderRadius: 18,
                                border: `1px solid ${item.severity === 'CRITICAL' ? '#fecaca' : item.severity === 'HIGH' ? '#fed7aa' : '#e2e8f0'}`,
                                borderLeft: `5px solid ${sevBadge.color}`,
                                boxShadow: '0 2px 10px rgba(0,0,0,0.03)',
                                display: 'flex',
                                flexDirection: 'column',
                                gap: 12,
                              }}
                            >
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 8 }}>
                                <div>
                                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginBottom: 4 }}>
                                    <span style={{
                                      fontSize: 11,
                                      fontWeight: 800,
                                      padding: '3px 8px',
                                      borderRadius: 8,
                                      background: sevBadge.bg,
                                      color: sevBadge.color,
                                      border: `1px solid ${sevBadge.border}`,
                                    }}>
                                      {sevBadge.label} SEVERITY
                                    </span>
                                    <span style={{
                                      fontSize: 11,
                                      fontWeight: 700,
                                      padding: '3px 8px',
                                      borderRadius: 8,
                                      background: '#f1f5f9',
                                      color: '#475569',
                                    }}>
                                      Priority Rank #{item.priority}
                                    </span>
                                    <span style={{
                                      fontSize: 12,
                                      fontWeight: 600,
                                      padding: '2px 8px',
                                      borderRadius: 6,
                                      background: typeBadge.bg,
                                      color: typeBadge.color,
                                    }}>
                                      {typeBadge.icon} {typeBadge.label}
                                    </span>
                                  </div>
                                  <h4 style={{ margin: '4px 0 0 0', fontSize: 16, fontWeight: 800, color: '#0f172a' }}>
                                    {typeBadge.label}
                                  </h4>
                                </div>
                              </div>

                              {/* Primary Reason & Evidence */}
                              <div style={{ background: '#f8fafc', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                                <div style={{ fontSize: 12, fontWeight: 700, color: '#334155', marginBottom: 4 }}>
                                  🔍 Academic Rationale & Diagnostic Evidence:
                                </div>
                                <p style={{ margin: '0 0 8px 0', fontSize: 13, color: '#475569', lineHeight: 1.5 }}>
                                  {item.reason}
                                </p>
                                {item.supporting_evidence.length > 0 && (
                                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: '#64748b' }}>
                                    {item.supporting_evidence.map((ev: string, ei: number) => <li key={ei}>{ev}</li>)}
                                  </ul>
                                )}
                              </div>

                              {/* Recommended Faculty Action Callout */}
                              <div style={{
                                background: '#eff6ff',
                                border: '1px solid #bfdbfe',
                                borderRadius: 14,
                                padding: 14,
                              }}>
                                <div style={{ fontSize: 12, fontWeight: 800, color: '#1e40af', textTransform: 'uppercase', letterSpacing: '0.4px', marginBottom: 4 }}>
                                  👨‍🏫 Recommended Faculty Action:
                                </div>
                                <div style={{ fontSize: 13, color: '#1e3a8a', fontWeight: 600, lineHeight: 1.5 }}>
                                  {item.recommended_faculty_action}
                                </div>
                              </div>

                              {/* Outcome & Recommendation Grid */}
                              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 12 }}>
                                <div style={{ background: '#ecfdf5', padding: 12, borderRadius: 12, border: '1px solid #a7f3d0' }}>
                                  <div style={{ fontSize: 11, fontWeight: 700, color: '#065f46', marginBottom: 4 }}>🎯 Target Learning Outcome:</div>
                                  <div style={{ fontSize: 12, color: '#064e3b', fontWeight: 600, lineHeight: 1.4 }}>{item.expected_academic_outcome}</div>
                                </div>
                                {item.related_recommendation && (
                                  <div style={{ background: '#fdf4ff', padding: 12, borderRadius: 12, border: '1px solid #f5d0fe' }}>
                                    <div style={{ fontSize: 11, fontWeight: 700, color: '#86198f', marginBottom: 4 }}>📚 Connected Action:</div>
                                    <div style={{ fontSize: 12, color: '#701a75', lineHeight: 1.4 }}>{item.related_recommendation}</div>
                                  </div>
                                )}
                              </div>

                              {item.related_learning_gap && (
                                <div style={{ display: 'flex', gap: 16, fontSize: 11, color: '#64748b', borderTop: '1px solid #f1f5f9', paddingTop: 8 }}>
                                  <span>Associated Gap: <strong>{item.related_learning_gap}</strong></span>
                                </div>
                              )}
                            </div>
                          )
                        })
                      )}
                    </div>
                  )}

                  {/* TAB 6: PROGRESS LOOP & INTERVENTION OUTCOMES */}
                  {activeTab === 'outcomes' && (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
                      {/* Outcomes Overview Card */}
                      <div style={{
                        background: 'linear-gradient(135deg, #f8fafc, #edf2f7)',
                        borderRadius: 18,
                        padding: 20,
                        border: '1px solid #e2e8f0',
                      }}>
                        <div style={{ fontSize: 13, fontWeight: 700, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 12 }}>
                          📊 Empirical Progress Loop Summary
                        </div>

                        {/* Phase 48: Non-Causal Safeguard Alert */}
                        <div style={{
                          marginBottom: 16,
                          padding: '12px 16px',
                          borderRadius: 12,
                          background: '#eff6ff',
                          border: '1px solid #bfdbfe',
                          color: '#1e40af',
                          fontSize: 12.5,
                          display: 'flex',
                          alignItems: 'center',
                          gap: 10,
                        }}>
                          <span style={{ fontSize: 16 }}>ℹ️</span>
                          <div>
                            <strong>Observational Evidence:</strong> {studentOutcomes?.causal_disclaimer || "Observed change following intervention — observational; does not establish causation."}
                          </div>
                        </div>

                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 12 }}>
                          <div style={{ background: 'white', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                            <div style={{ fontSize: 11, color: '#64748b' }}>Completed Actions</div>
                            <div style={{ fontSize: 22, fontWeight: 800, color: '#0f172a', marginTop: 2 }}>
                              {studentOutcomes?.completed_intervention_count ?? 0}
                            </div>
                            <div style={{ fontSize: 10, color: '#94a3b8', marginTop: 2 }}>Lifecycle delivered</div>
                          </div>

                          <div style={{ background: 'white', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                            <div style={{ fontSize: 11, color: '#047857' }}>Demonstrated Improvement</div>
                            <div style={{ fontSize: 22, fontWeight: 800, color: '#059669', marginTop: 2 }}>
                              {studentOutcomes?.improved_count ?? 0}
                            </div>
                            <div style={{ fontSize: 10, color: '#10b981', marginTop: 2 }}>Score delta &ge; +3%</div>
                          </div>

                          <div style={{ background: 'white', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                            <div style={{ fontSize: 11, color: '#1d4ed8' }}>Stable Performance</div>
                            <div style={{ fontSize: 22, fontWeight: 800, color: '#2563eb', marginTop: 2 }}>
                              {studentOutcomes?.stable_count ?? 0}
                            </div>
                            <div style={{ fontSize: 10, color: '#3b82f6', marginTop: 2 }}>Delta within &plusmn;3%</div>
                          </div>

                          <div style={{ background: 'white', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                            <div style={{ fontSize: 11, color: '#b91c1c' }}>Score Regression</div>
                            <div style={{ fontSize: 22, fontWeight: 800, color: '#dc2626', marginTop: 2 }}>
                              {studentOutcomes?.declined_count ?? 0}
                            </div>
                            <div style={{ fontSize: 10, color: '#ef4444', marginTop: 2 }}>Delta &lt; -3%</div>
                          </div>

                          <div style={{ background: 'white', padding: 14, borderRadius: 12, border: '1px solid #e2e8f0' }}>
                            <div style={{ fontSize: 11, color: '#475569' }}>Data Sufficiency</div>
                            <div style={{ fontSize: 16, fontWeight: 800, color: studentOutcomes?.data_sufficiency === 'sufficient' ? '#059669' : '#64748b', marginTop: 6, textTransform: 'capitalize' }}>
                              {studentOutcomes?.data_sufficiency ?? 'insufficient'}
                            </div>
                            <div style={{ fontSize: 10, color: '#94a3b8', marginTop: 2 }}>Post-attempt count</div>
                          </div>
                        </div>

                        {studentOutcomes?.average_score_before !== null && studentOutcomes?.average_score_after !== null && (
                          <div style={{ marginTop: 14, padding: 12, background: 'white', borderRadius: 12, border: '1px solid #cbd5e1', display: 'flex', alignItems: 'center', gap: 14, fontSize: 13 }}>
                            <span>Pre-Intervention Baseline: <strong>{studentOutcomes?.average_score_before}%</strong></span>
                            <span>→</span>
                            <span>Post-Intervention Average: <strong>{studentOutcomes?.average_score_after}%</strong></span>
                            <span style={{
                              fontWeight: 800,
                              color: (studentOutcomes?.average_delta ?? 0) >= 0 ? '#059669' : '#dc2626',
                              background: (studentOutcomes?.average_delta ?? 0) >= 0 ? '#ecfdf5' : '#fef2f2',
                              padding: '2px 8px',
                              borderRadius: 6,
                            }}>
                              {(studentOutcomes?.average_delta ?? 0) >= 0 ? `+${studentOutcomes?.average_delta}%` : `${studentOutcomes?.average_delta}%`}
                            </span>
                          </div>
                        )}
                      </div>

                      {/* Completed Interventions & Empirical Outcomes */}
                      <div>
                        <h4 style={{ margin: '0 0 12px 0', fontSize: 15, fontWeight: 800, color: '#0f172a' }}>
                          🎯 Completed Interventions & Post-Evaluation Outcomes
                        </h4>

                        {!studentOutcomes || studentOutcomes.outcomes.length === 0 ? (
                          <div style={{ padding: 24, textAlign: 'center', background: '#f8fafc', borderRadius: 14, color: '#94a3b8', fontSize: 13 }}>
                            No completed interventions recorded for this student yet. As interventions are marked COMPLETED and subsequent mock exams are taken, progress evaluations will appear here.
                          </div>
                        ) : (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                            {studentOutcomes.outcomes.map((outc) => {
                              const isImproved = outc.outcome_category === 'IMPROVED'
                              const isDeclined = outc.outcome_category === 'DECLINED'
                              const isStable = outc.outcome_category === 'STABLE'

                              return (
                                <div
                                  key={outc.intervention_id}
                                  style={{
                                    background: 'white',
                                    border: '1px solid #e2e8f0',
                                    borderRadius: 14,
                                    padding: 16,
                                    display: 'flex',
                                    flexDirection: 'column',
                                    gap: 10,
                                  }}
                                >
                                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
                                    <div>
                                      <span style={{ fontSize: 13, fontWeight: 800, color: '#1e293b' }}>
                                        {outc.intervention_type.replace(/_/g, ' ')}
                                      </span>
                                      {outc.topic && (
                                        <span style={{ fontSize: 12, color: '#64748b', marginLeft: 8 }}>
                                          • Topic: <strong>{outc.topic}</strong>
                                        </span>
                                      )}
                                    </div>

                                    <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                                      {outc.evidence_quality && (
                                        <span style={{
                                          fontSize: 10.5,
                                          fontWeight: 700,
                                          padding: '2px 7px',
                                          borderRadius: 6,
                                          background: outc.evidence_quality === 'HIGH' ? '#ecfdf5' : outc.evidence_quality === 'MODERATE' ? '#eff6ff' : '#f8fafc',
                                          color: outc.evidence_quality === 'HIGH' ? '#047857' : outc.evidence_quality === 'MODERATE' ? '#1d4ed8' : '#64748b',
                                          border: '1px solid currentColor',
                                        }}>
                                          Evidence: {outc.evidence_quality}
                                        </span>
                                      )}
                                      <span style={{
                                        fontSize: 11,
                                        fontWeight: 800,
                                        padding: '3px 8px',
                                        borderRadius: 6,
                                        background: isImproved ? '#ecfdf5' : isDeclined ? '#fef2f2' : isStable ? '#eff6ff' : '#f1f5f9',
                                        color: isImproved ? '#047857' : isDeclined ? '#b91c1c' : isStable ? '#1d4ed8' : '#475569',
                                      }}>
                                        {outc.outcome_category}
                                      </span>
                                      {outc.trajectory_change && (
                                        <span style={{ fontSize: 11, padding: '3px 8px', borderRadius: 6, background: '#f8fafc', border: '1px solid #cbd5e1', color: '#475569' }}>
                                          Trajectory: {outc.trajectory_change}
                                        </span>
                                      )}
                                    </div>
                                  </div>

                                  {/* Score comparison & Evidence Observations */}
                                  <div style={{
                                    display: 'flex',
                                    flexWrap: 'wrap',
                                    alignItems: 'center',
                                    gap: 16,
                                    padding: '10px 14px',
                                    background: '#f8fafc',
                                    borderRadius: 10,
                                    fontSize: 13,
                                  }}>
                                    <span>Baseline: <strong>{outc.average_score_before !== null ? `${outc.average_score_before}%` : 'N/A'}</strong> ({outc.attempts_before_count} attempts)</span>
                                    <span>→</span>
                                    <span>Follow-up: <strong>{outc.average_score_after !== null ? `${outc.average_score_after}%` : 'Awaiting evaluations'}</strong> ({outc.attempts_after_count} attempts)</span>
                                    {typeof outc.score_delta === 'number' && (
                                      <span style={{
                                        fontWeight: 800,
                                        color: outc.score_delta >= 0 ? '#059669' : '#dc2626',
                                        background: outc.score_delta >= 0 ? '#d1fae5' : '#fee2e2',
                                        padding: '2px 8px',
                                        borderRadius: 6,
                                      }}>
                                        {outc.score_delta >= 0 ? `+${outc.score_delta}%` : `${outc.score_delta}%`}
                                      </span>
                                    )}
                                    {outc.days_between_baseline_and_followup !== null && outc.days_between_baseline_and_followup !== undefined && (
                                      <span style={{ fontSize: 11.5, color: '#64748b' }}>
                                        ⏱️ {outc.days_between_baseline_and_followup} days between baseline and follow-up
                                      </span>
                                    )}
                                    {outc.comparison_non_target_delta !== null && outc.comparison_non_target_delta !== undefined && (
                                      <span style={{ fontSize: 11.5, color: '#6366f1', background: '#eef2ff', padding: '2px 6px', borderRadius: 4 }}>
                                        Non-target topic ref: {outc.comparison_non_target_delta >= 0 ? `+${outc.comparison_non_target_delta}%` : `${outc.comparison_non_target_delta}%`}
                                      </span>
                                    )}
                                  </div>

                                  {/* Non-causal observation */}
                                  <div style={{ fontSize: 12, color: '#475569', fontStyle: 'italic', display: 'flex', flexDirection: 'column', gap: 2 }}>
                                    <div>ℹ️ {outc.explanation}</div>
                                    <div style={{ fontSize: 11, color: '#94a3b8' }}>
                                      {outc.causal_disclaimer || "Observed change following intervention — observational; does not establish causation."}
                                    </div>
                                  </div>
                                </div>
                              )
                            })}
                          </div>
                        )}
                      </div>

                      {/* Chronological History Timeline */}
                      <div>
                        <h4 style={{ margin: '0 0 12px 0', fontSize: 15, fontWeight: 800, color: '#0f172a' }}>
                          📜 Chronological Intervention History
                        </h4>

                        {studentHistory.length === 0 ? (
                          <div style={{ padding: 24, textAlign: 'center', background: '#f8fafc', borderRadius: 14, color: '#94a3b8', fontSize: 13 }}>
                            No tracked interventions recorded for this student yet.
                          </div>
                        ) : (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                            {studentHistory.map((item) => {
                              const stBadge = getStatusBadge(item.status)
                              const sevBadge = getSeverityBadge(item.severity)

                              return (
                                <div
                                  key={item.id}
                                  style={{
                                    background: 'white',
                                    border: '1px solid #e2e8f0',
                                    borderRadius: 14,
                                    padding: 16,
                                    display: 'flex',
                                    flexDirection: 'column',
                                    gap: 10,
                                  }}
                                >
                                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                      <span style={{
                                        fontSize: 11,
                                        fontWeight: 800,
                                        padding: '2px 8px',
                                        borderRadius: 6,
                                        background: stBadge.bg,
                                        color: stBadge.color,
                                        border: `1px solid ${stBadge.border}`,
                                      }}>
                                        {stBadge.label}
                                      </span>
                                      <span style={{
                                        fontSize: 11,
                                        fontWeight: 800,
                                        padding: '2px 8px',
                                        borderRadius: 6,
                                        background: sevBadge.bg,
                                        color: sevBadge.color,
                                      }}>
                                        {sevBadge.label}
                                      </span>
                                      <span style={{ fontSize: 13, fontWeight: 800, color: '#1e293b' }}>
                                        {item.intervention_type.replace(/_/g, ' ')}
                                      </span>
                                      {item.topic && (
                                        <span style={{ fontSize: 12, color: '#64748b' }}>
                                          • {item.topic}
                                        </span>
                                      )}
                                    </div>

                                    {/* Action controls */}
                                    <div style={{ display: 'flex', gap: 6 }}>
                                      {item.status === 'RECOMMENDED' && (
                                        <button
                                          onClick={() => handleStatusTransition(item, 'ACKNOWLEDGED')}
                                          style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid #f59e0b', background: '#fef3c7', color: '#b45309', fontSize: 11, fontWeight: 700, cursor: 'pointer' }}
                                        >
                                          Acknowledge
                                        </button>
                                      )}
                                      {item.status === 'ACKNOWLEDGED' && (
                                        <button
                                          onClick={() => handleStatusTransition(item, 'IN_PROGRESS')}
                                          style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid #6366f1', background: '#e0e7ff', color: '#4338ca', fontSize: 11, fontWeight: 700, cursor: 'pointer' }}
                                        >
                                          Start
                                        </button>
                                      )}
                                      {(item.status === 'ACKNOWLEDGED' || item.status === 'IN_PROGRESS') && (
                                        <button
                                          onClick={() => handleStatusTransition(item, 'COMPLETED')}
                                          style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid #10b981', background: '#d1fae5', color: '#065f46', fontSize: 11, fontWeight: 700, cursor: 'pointer' }}
                                        >
                                          Complete
                                        </button>
                                      )}
                                      <button
                                        onClick={() => { setNoteModalItem(item); setNoteModalText(item.faculty_note || ''); }}
                                        style={{ padding: '4px 8px', borderRadius: 6, border: '1px solid #cbd5e1', background: 'white', color: '#334155', fontSize: 11, fontWeight: 600, cursor: 'pointer' }}
                                      >
                                        {item.faculty_note ? 'Edit Note' : '+ Note'}
                                      </button>
                                    </div>
                                  </div>

                                  <div style={{ fontSize: 13, color: '#475569' }}>
                                    {item.recommended_action}
                                  </div>

                                  {item.faculty_note && (
                                    <div style={{ background: '#fffbeb', border: '1px solid #fef3c7', padding: '6px 10px', borderRadius: 8, fontSize: 12, color: '#92400e' }}>
                                      <strong>Note: </strong> {item.faculty_note}
                                    </div>
                                  )}

                                  <div style={{ display: 'flex', gap: 14, fontSize: 11, color: '#94a3b8' }}>
                                    <span>Logged: {new Date(item.created_at).toLocaleDateString()}</span>
                                    {item.completed_at && <span>Completed: {new Date(item.completed_at).toLocaleDateString()}</span>}
                                  </div>
                                </div>
                              )
                            })}
                          </div>
                        )}
                      </div>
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

      {/* Faculty Note Modal */}
      {noteModalItem && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(15, 23, 42, 0.6)',
          backdropFilter: 'blur(4px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1100,
          padding: 20,
        }}>
          <div style={{
            background: 'white',
            borderRadius: 20,
            width: '100%',
            maxWidth: 520,
            padding: 24,
            boxShadow: '0 20px 40px rgba(0,0,0,0.15)',
            display: 'flex',
            flexDirection: 'column',
            gap: 16,
          }}>
            <div>
              <h3 style={{ margin: '0 0 4px 0', fontSize: 16, fontWeight: 800, color: '#0f172a' }}>
                Academic Intervention Note
              </h3>
              <p style={{ margin: 0, fontSize: 13, color: '#64748b' }}>
                Record concise pedagogical notes or 1-on-1 check-in observations for {noteModalItem.student_name}.
              </p>
            </div>

            <textarea
              rows={4}
              value={noteModalText}
              onChange={(e) => setNoteModalText(e.target.value)}
              placeholder="e.g. Reviewed VTU Step-Marking Scheme for Module 2. Student responded well to morphological operation definitions..."
              style={{
                width: '100%',
                padding: 12,
                borderRadius: 10,
                border: '1px solid #cbd5e1',
                fontSize: 13,
                fontFamily: 'inherit',
                outline: 'none',
              }}
            />

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
              <button
                onClick={() => setNoteModalItem(null)}
                style={{
                  padding: '8px 16px',
                  borderRadius: 8,
                  border: '1px solid #cbd5e1',
                  background: 'white',
                  color: '#475569',
                  fontSize: 13,
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleSaveFacultyNote}
                style={{
                  padding: '8px 18px',
                  borderRadius: 8,
                  border: 'none',
                  background: '#4f46e5',
                  color: 'white',
                  fontSize: 13,
                  fontWeight: 700,
                  cursor: 'pointer',
                }}
              >
                Save Academic Note
              </button>
            </div>
          </div>
        </div>
      )}

    </AppShell>
  )
}
