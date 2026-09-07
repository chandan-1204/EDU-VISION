/**
 * src/services/api.ts
 * --------------------
 * Phase 28 / 28.1 — Typed API client for EDU VISION backend.
 *
 * All functions:
 *  - Inject the Bearer token automatically from sessionStorage.
 *  - Return typed response objects matching backend Pydantic schemas.
 *  - Throw a plain Error with a safe user-facing message on failure.
 *  - Never surface internal prompts, embeddings, or raw backend details.
 *
 * Endpoints used (Phases 19–27, no new backend code required):
 *  GET  /auth/me
 *  POST /rag/mock-exam/evaluate          (Phase 28.1)
 *  POST /rag/mock-exam/full/evaluate     (Phase 28.1)
 *  POST /rag/performance/track
 *  POST /rag/adaptive/recommendations
 *  POST /rag/exam/readiness
 *  POST /rag/exam/final-revision
 *  GET  /documents
 */

// ---------------------------------------------------------------------------
// Config
// ---------------------------------------------------------------------------

const BASE = (import.meta as any).env?.VITE_API_URL ?? 'http://localhost:8000/api/v1'
const TOKEN_KEY = 'edu_vision_token'

/**
 * The backend server origin (scheme + host + port).
 * Used to resolve relative /uploads/ image URLs from diagram responses.
 * e.g. "http://localhost:8000"
 */
export const BACKEND_ORIGIN: string = (() => {
  try {
    return new URL(BASE).origin
  } catch {
    return 'http://localhost:8000'
  }
})()

/**
 * Resolve a diagram image_url from the backend into an absolute URL
 * the browser can fetch. The backend returns paths like:
 *   /uploads/diagrams/<doc_id>/p1_i0.png
 * These are served as static files at BACKEND_ORIGIN/uploads/...
 */
export function resolveImageUrl(url: string): string {
  if (!url) return ''
  // Already absolute
  if (/^https?:\/\//.test(url)) return url
  // Relative path starting with / — prepend backend origin
  if (url.startsWith('/')) return `${BACKEND_ORIGIN}${url}`
  // Fallback: prepend as-is
  return `${BACKEND_ORIGIN}/${url}`
}


// ---------------------------------------------------------------------------
// Low-level fetch helper
// ---------------------------------------------------------------------------

async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = sessionStorage.getItem(TOKEN_KEY)
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  }
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${BASE}${path}`, { ...options, headers })

  if (res.status === 401) throw new Error('__401__')
  if (res.status === 403) throw new Error('__403__')

  if (!res.ok) {
    // Do NOT expose backend detail message to the user
    throw new Error(`Request failed (${res.status}).`)
  }

  // 204 No Content
  if (res.status === 204) return undefined as T

  return res.json() as Promise<T>
}

// ---------------------------------------------------------------------------
// Response types (matching backend Pydantic schemas)
// ---------------------------------------------------------------------------

export interface UserProfile {
  id: string
  full_name: string
  email: string
  role: 'student' | 'teacher' | 'admin' | 'super_admin'
  is_active: boolean
  is_verified: boolean
}

export interface PerformanceSummary {
  total_attempts: number
  total_questions: number
  total_marks_obtained: number
  total_maximum_marks: number
  average_percentage: number
  topic_performance: Array<{
    topic: string
    marks_obtained: number
    maximum_marks: number
    percentage: number
    attempts: number
  }>
  strong_topics: string[]
  moderate_topics: string[]
  weak_topics: string[]
  repeated_missing_requirements: string[]
  diagram_performance: Record<string, unknown>
  equation_performance: Record<string, unknown>
  improvement_trend: string
}

export interface AdaptiveRecommendations {
  priority_topics: string[]
  revision_topics: string[]
  recommended_questions: string[]
  recommended_mark_levels: number[]
  focus_areas: string[]
  improvement_actions: string[]
}

export interface ExamReadiness {
  readiness_score: number
  readiness_percentage: number
  readiness_level: string
  overall_percentage: number
  module_readiness: Array<{
    module: string
    score: number
    percentage: number
  }>
  strong_topics: string[]
  weak_topics: string[]
  must_revise: string[]
  must_practice_questions: string[]
  must_practice_diagrams: string[]
  scheme_coverage: number
  previous_question_preparation: number
  recommended_final_revision_days: number
  improvement_priorities: string[]
}

export interface FinalRevision {
  revision_plan?: string
  priority_topics?: string[]
  daily_schedule?: Array<{ day: number; tasks: string[] }>
  quick_tips?: string[]
  [key: string]: unknown
}

/**
 * MockEvaluateResponse — matches backend MockEvaluateResponse schema (Phase 24).
 * This is the shape stored per-attempt in edu_vision_evaluations.
 */
export interface MockEvaluateResponse {
  question: string
  maximum_marks: number
  estimated_marks: number
  score_percentage: number
  evaluation: Record<string, unknown>
  feedback: Record<string, unknown>
}

/**
 * FullMockEvaluateResponse — matches backend FullMockEvaluateResponse schema (Phase 26).
 * question_evaluations contains individual MockEvaluateResponse-shaped dicts.
 */
export interface FullMockEvaluateResponse {
  title: string
  subject: string
  total_marks_obtained: number
  total_maximum_marks: number
  overall_percentage: number
  module_wise_scores: Record<string, unknown>
  question_evaluations: MockEvaluateResponse[]
  missing_requirements: string[]
  diagram_deficiencies: string[]
  equation_deficiencies: string[]
  scheme_coverage: number
  strong_areas: string[]
  weak_areas: string[]
}

export interface DocumentItem {
  id: string
  owner_id?: string
  college_id?: string | null
  college_name?: string | null
  filename: string
  original_name?: string
  title?: string
  subject?: string
  semester?: string
  branch?: string
  module?: number | null
  academic_year?: string | null
  owner_type?: string
  visibility?: string
  access_scope?: string
  file_size?: number
  total_pages?: number | null
  uploaded_at?: string
  updated_at?: string
  created_at?: string
  status?: string
}

export interface DocumentFilterParams {
  branch?: string
  semester?: string
  subject?: string
  module?: number
  access_scope?: string
  mine_only?: boolean
}

export interface DocumentMetadataUpdatePayload {
  title?: string
  subject?: string
  semester?: string
  branch?: string
  module?: number
  academic_year?: string
  access_scope?: string
  visibility?: string
}

export interface DocumentList {
  documents: DocumentItem[]
  total: number
}

export type EvaluationResult = Record<string, unknown>

// ---------------------------------------------------------------------------
// RAG Ask types (Phase 14 AskResponse schema)
// ---------------------------------------------------------------------------

export interface AskSourceItem {
  source: string
  page: number
  document_id?: string | null
  score?: number | null
  /** Phase 29: First ~300 chars of the retrieved chunk — evidence excerpt. */
  snippet?: string | null
}

export interface AskDiagram {
  diagram_id: string
  document_id: string
  page: number
  caption?: string | null
  image_url: string
  topic?: string | null
  is_full_page: boolean
  source_filename?: string | null
  relevance_score: number
  /** Phase 29: Surrounding page text extracted near this figure. */
  context_text?: string | null
}

export interface AskResponse {
  answer: string
  sources: AskSourceItem[]
  document_id?: string | null
  marks?: number | null
  subject?: string | null
  module?: string | null
  topic?: string | null
  question_type?: string | null
  important_keywords: string[]
  diagrams: AskDiagram[]
  study_intelligence: Record<string, unknown>
  exam_prediction: Record<string, unknown>
  study_plan?: Record<string, unknown> | null
  answer_quality: Record<string, unknown>
}

// ---------------------------------------------------------------------------
// API functions
// ---------------------------------------------------------------------------

/** GET /auth/me */
export const getMe = (): Promise<UserProfile> =>
  apiFetch<UserProfile>('/auth/me')

/**
 * POST /rag/ask
 * Ask a RAG question against the student's uploaded documents.
 * document_id narrows retrieval to one specific document (optional).
 */
export const ragAsk = (
  question: string,
  document_id?: string | null,
  top_k = 5,
  marks?: number | null,
): Promise<AskResponse> =>
  apiFetch<AskResponse>('/rag/ask', {
    method: 'POST',
    body: JSON.stringify({ question, document_id: document_id ?? undefined, top_k, marks: marks ?? undefined }),
  })

/**
 * POST /rag/performance/track
 * Summarise performance across a list of evaluation results.
 */
export const trackPerformance = (
  evaluations: EvaluationResult[],
): Promise<PerformanceSummary> =>
  apiFetch<PerformanceSummary>('/rag/performance/track', {
    method: 'POST',
    body: JSON.stringify({ evaluations }),
  })

/**
 * POST /rag/adaptive/recommendations
 * Generate adaptive study recommendations from past evaluations.
 */
export const getAdaptiveRecommendations = (
  evaluations: EvaluationResult[],
  subject = 'Computer Vision',
  module = 'Module 5',
): Promise<AdaptiveRecommendations> =>
  apiFetch<AdaptiveRecommendations>('/rag/adaptive/recommendations', {
    method: 'POST',
    body: JSON.stringify({ evaluations, subject, module }),
  })

/**
 * POST /rag/exam/readiness
 * Compute deterministic exam readiness metrics.
 */
export const getExamReadiness = (
  evaluations: EvaluationResult[],
  performance_summary?: PerformanceSummary,
): Promise<ExamReadiness> =>
  apiFetch<ExamReadiness>('/rag/exam/readiness', {
    method: 'POST',
    body: JSON.stringify({ evaluations, performance_summary }),
  })

/**
 * POST /rag/exam/final-revision
 * Generate evidence-grounded final revision roadmap.
 */
export const getFinalRevision = (
  evaluations: EvaluationResult[],
): Promise<FinalRevision> =>
  apiFetch<FinalRevision>('/rag/exam/final-revision', {
    method: 'POST',
    body: JSON.stringify({ evaluations }),
  })

/** GET /documents — lists documents accessible to the authenticated user */
export const listDocuments = (params?: DocumentFilterParams): Promise<DocumentList> => {
  const qs = new URLSearchParams()
  if (params?.branch) qs.append('branch', params.branch)
  if (params?.semester) qs.append('semester', params.semester)
  if (params?.subject) qs.append('subject', params.subject)
  if (params?.module !== undefined && params?.module !== null) qs.append('module', String(params.module))
  if (params?.access_scope) qs.append('access_scope', params.access_scope)
  if (params?.mine_only) qs.append('mine_only', 'true')
  const query = qs.toString() ? `?${qs.toString()}` : ''
  return apiFetch<DocumentList>(`/documents${query}`)
}

/** PATCH /documents/{id} — update metadata and access scope */
export const updateDocumentMetadata = (
  documentId: string,
  data: DocumentMetadataUpdatePayload
): Promise<DocumentItem> =>
  apiFetch<DocumentItem>(`/documents/${documentId}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  })

/** DELETE /documents/{id} — delete document and chunks */
export const deleteDocument = (documentId: string): Promise<void> =>
  apiFetch<void>(`/documents/${documentId}`, {
    method: 'DELETE',
  })

/** POST /rag/upload — upload and index PDF with Phase 32 metadata */
export const uploadDocument = async (
  formData: FormData
): Promise<{ message: string; document_id: string; total_chunks?: number }> => {
  const token = sessionStorage.getItem(TOKEN_KEY)
  const res = await fetch('/api/v1/rag/upload', {
    method: 'POST',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: formData,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Upload failed')
  }
  return res.json()
}

/**
 * POST /rag/mock-exam/evaluate
 * Evaluate a single student answer against the RAG-grounded marking scheme.
 * The returned object should be stored in edu_vision_evaluations via evalStore.
 */
export const evaluateMockAnswer = (
  question: string,
  maximum_marks: number,
  student_answer: string,
  document_id?: string,
): Promise<MockEvaluateResponse> =>
  apiFetch<MockEvaluateResponse>('/rag/mock-exam/evaluate', {
    method: 'POST',
    body: JSON.stringify({ question, maximum_marks, student_answer, document_id }),
  })

/**
 * POST /rag/mock-exam/full/evaluate
 * Evaluate a complete VTU mock exam submission.
 * question_evaluations contains individual evaluation dicts storable in evalStore.
 */
export const evaluateFullMockExam = (
  exam_paper: Record<string, unknown>,
  student_answers: Array<{ question_number: number; student_answer: string }>,
  document_id?: string,
): Promise<FullMockEvaluateResponse> =>
  apiFetch<FullMockEvaluateResponse>('/rag/mock-exam/full/evaluate', {
    method: 'POST',
    body: JSON.stringify({ exam_paper, student_answers, document_id }),
  })

// ---------------------------------------------------------------------------
// Phase 31: Identity, OTP & Provisioning APIs
// ---------------------------------------------------------------------------

export interface OTPResponse {
  success: boolean
  message: string
  status: string
}

export interface StudentProvisionData {
  full_name: string
  email: string
  usn: string
  phone_number?: string
  branch?: string
  semester?: number
  section?: string
  college_id?: string
}

export interface TeacherProvisionData {
  full_name: string
  email: string
  teacher_id: string
  phone_number?: string
  department?: string
  designation?: string
  college_id?: string
}

export interface AdminProvisionData {
  full_name: string
  email: string
  college_id: string
  phone_number?: string
}

/** POST /auth/verify-otp — verify OTP for invited or pending accounts */
export const verifyOtp = (email: string, otp: string): Promise<OTPResponse> =>
  apiFetch<OTPResponse>('/auth/verify-otp', {
    method: 'POST',
    body: JSON.stringify({ email, otp }),
  })

/** POST /auth/resend-otp — resend verification OTP */
export const resendOtp = (email: string): Promise<OTPResponse> =>
  apiFetch<OTPResponse>('/auth/resend-otp', {
    method: 'POST',
    body: JSON.stringify({ email }),
  })

/** POST /admin/provision/student — provision student account */
export const provisionStudent = (data: StudentProvisionData): Promise<UserProfile> =>
  apiFetch<UserProfile>('/admin/provision/student', {
    method: 'POST',
    body: JSON.stringify(data),
  })

/** POST /admin/provision/teacher — provision teacher account */
export const provisionTeacher = (data: TeacherProvisionData): Promise<UserProfile> =>
  apiFetch<UserProfile>('/admin/provision/teacher', {
    method: 'POST',
    body: JSON.stringify(data),
  })

/** PATCH /admin/users/:userId/status — update user status */
export const updateUserStatus = (userId: string, status: string): Promise<UserProfile> =>
  apiFetch<UserProfile>(`/admin/users/${userId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  })

// ---------------------------------------------------------------------------
// Phase 33: Student Performance Intelligence Profile
// ---------------------------------------------------------------------------

export interface TopicPerformanceMetric {
  topic: string
  attempts: number
  questions_attempted: number
  average_score: number | null
  accuracy_percentage: number | null
  /** 'strong' | 'moderate' | 'weak' | 'insufficient_data' */
  strength_indicator: string
  trend: string | null
}

/**
 * StudentPerformanceProfile — matches backend Phase 33 Pydantic schema.
 *
 * All core metric fields are nullable: null means no data exists,
 * not that the student scored zero.
 *
 * The improvement_trend_explanation field always contains a human-readable
 * sentence explaining how the trend was calculated and its data basis.
 */
export interface StudentPerformanceProfile {
  // Identity
  student_id: string
  full_name: string
  usn: string | null
  branch: string | null
  semester: number | null
  college_id: string | null
  college_name: string | null

  // Activity
  total_attempts: number
  total_questions_attempted: number
  /** 'none' | 'limited' | 'sufficient' */
  data_availability: string

  // Core Metrics (null = no data)
  overall_performance_score: number | null
  average_mock_score: number | null
  recent_performance_score: number | null
  scheme_alignment_score: number | null
  answer_quality_average: number | null
  consistency_score: number | null

  // Trend
  /** 'improving' | 'stable' | 'declining' | 'insufficient_data' */
  improvement_trend: string
  improvement_trend_explanation: string

  // Breakdowns
  topic_performance: TopicPerformanceMetric[]
  strong_areas: string[]
  areas_needing_attention: string[]

  // Meta
  profile_generated_at: string
  most_recent_attempt_at: string | null
}

/**
 * GET /students/me/performance-profile
 * Fetch the authenticated student's Performance Intelligence Profile.
 * Returns null metrics when no evaluation attempts exist.
 */
export const getPerformanceProfile = (): Promise<StudentPerformanceProfile> =>
  apiFetch<StudentPerformanceProfile>('/students/me/performance-profile')

// ---------------------------------------------------------------------------
// Phase 34: Learner Profile
// ---------------------------------------------------------------------------

export interface LearnerProfile {
  student_id: string
  full_name: string
  /** 'NEEDS_IMPROVEMENT' | 'DEVELOPING' | 'GOOD' | 'HIGH_PERFORMING' | 'INSUFFICIENT_DATA' */
  classification: string
  display_label: string
  /** 'HIGH' | 'MEDIUM' | 'LOW' | 'INSUFFICIENT' */
  confidence: string
  /** 'none' | 'limited' | 'sufficient' */
  data_sufficiency: string
  overall_score: number | null
  recent_score: number | null
  trend: string | null
  strengths: string[]
  areas_needing_attention: string[]
  reasons: string[]
  evidence_count: number
  generated_at: string
}

/**
 * GET /students/me/learner-profile
 * Fetch the authenticated student's explainable Learner Profile.
 */
export const getLearnerProfile = (): Promise<LearnerProfile> =>
  apiFetch<LearnerProfile>('/students/me/learner-profile')

// ---------------------------------------------------------------------------
// Phase 35: Learning Gaps
// ---------------------------------------------------------------------------

export interface LearningGapItem {
  topic: string
  module: string | null
  /** 'CONCEPT_GAP' | 'ANSWER_WRITING_GAP' | 'SCHEME_ALIGNMENT_GAP' | 'APPLICATION_GAP' | 'REVISION_GAP' | 'CONSISTENCY_GAP' */
  gap_type: string
  gap_type_label: string
  /** 'HIGH' | 'MODERATE' | 'LOW' */
  severity: string
  performance_score: number | null
  evidence_count: number
  trend: string | null
  /** 'HIGH' | 'MEDIUM' | 'LOW' */
  confidence: string
  priority_score: number
  evidence: string[]
  explanation: string
}

export interface StudentLearningGapsResponse {
  student_id: string
  full_name: string
  total_gaps: number
  high_severity_count: number
  moderate_severity_count: number
  low_severity_count: number
  primary_gap_type: string | null
  gaps: LearningGapItem[]
  generated_at: string
}

/**
 * GET /students/me/learning-gaps
 * Fetch diagnosed academic learning gaps for the authenticated student.
 */
export const getLearningGaps = (): Promise<StudentLearningGapsResponse> =>
  apiFetch<StudentLearningGapsResponse>('/students/me/learning-gaps')

// ---------------------------------------------------------------------------
// Phase 36: Personalized Learning Recommendations
// ---------------------------------------------------------------------------

export interface RecommendedResource {
  document_id: string
  title: string
  subject: string | null
  module: number | null
  access_scope: string | null
}

export interface TextbookEvidence {
  excerpt: string
  page: number | null
  figure_caption: string | null
  figure_url: string | null
  context: string | null
}

export interface LearningAid {
  type: string
  visualizer_key: string | null
  has_interactive_visualizer: boolean
  guidance: string
}

export interface PracticeQuestion {
  question: string
  marks: number
  question_type: string
  difficulty: 'FOUNDATIONAL' | 'INTERMEDIATE' | 'ADVANCED'
}

export interface RecommendationItem {
  id: string
  priority: number
  recommendation_type:
    | 'STUDY_CONCEPT'
    | 'REVIEW_TEXTBOOK'
    | 'STUDY_EXAMPLE'
    | 'PRACTICE_QUESTION'
    | 'ANSWER_WRITING_TRAINING'
    | 'SCHEME_ALIGNMENT_TRAINING'
    | 'APPLICATION_PRACTICE'
    | 'REVISION'
    | 'ADVANCED_LEARNING'
  title: string
  reason: string
  learning_gap: string | null
  topic: string
  module: string | null
  difficulty: 'FOUNDATIONAL' | 'INTERMEDIATE' | 'ADVANCED'
  estimated_effort: string
  resource: RecommendedResource | null
  textbook_evidence: TextbookEvidence | null
  learning_aid: LearningAid | null
  practice_question: PracticeQuestion | null
  expected_outcome: string
}

export interface StudentRecommendationsResponse {
  student_id: string
  full_name: string
  learner_state: string
  total_recommendations: number
  recommendations: RecommendationItem[]
  generated_at: string
}

/**
 * GET /students/me/recommendations
 * Fetch personalized learning recommendations for the authenticated student.
 */
export const getPersonalizedRecommendations = (): Promise<StudentRecommendationsResponse> =>
  apiFetch<StudentRecommendationsResponse>('/students/me/recommendations')

/**
 * GET /students/me/recommendations/:id
 * Fetch single recommendation detail by ID.
 */
export const getRecommendationDetail = (id: string): Promise<RecommendationItem> =>
  apiFetch<RecommendationItem>(`/students/me/recommendations/${id}`)

// ---------------------------------------------------------------------------
// Phase 37: Teacher Intelligence Dashboard
// ---------------------------------------------------------------------------

export interface LearnerDistribution {
  needs_improvement: number
  developing: number
  good: number
  high_performing: number
  insufficient_data: number
}

export interface LearningGapsDistribution {
  total_active_gaps: number
  concept_gaps: number
  answer_writing_gaps: number
  scheme_alignment_gaps: number
  application_gaps: number
  revision_gaps: number
  consistency_gaps: number
}

export interface TrendDistribution {
  improving: number
  stable: number
  declining: number
  insufficient_data: number
}

export interface TeacherStudentAttentionItem {
  id: string
  full_name: string
  usn: string
  branch: string | null
  semester: number | null
  section: string | null
  classification: string
  overall_score: number | null
  recent_score: number | null
  improvement_trend: string
  high_severity_gaps_count: number
  support_reason: string
}

export interface TeacherHighPerformingStudentItem {
  id: string
  full_name: string
  usn: string
  branch: string | null
  semester: number | null
  section: string | null
  overall_score: number | null
  recent_score: number | null
  strength_summary: string
}

export interface TeacherDashboardSummaryResponse {
  institution_id: string | null
  institution_name: string | null
  total_students: number
  students_with_sufficient_data: number
  students_with_insufficient_data: number
  learner_distribution: LearnerDistribution
  learning_gaps_distribution: LearningGapsDistribution
  performance_trends: TrendDistribution
  students_needing_attention: TeacherStudentAttentionItem[]
  high_performing_students: TeacherHighPerformingStudentItem[]
  generated_at: string
}

export interface TeacherStudentListItem {
  id: string
  full_name: string
  email: string
  usn: string
  branch: string | null
  semester: number | null
  section: string | null
  academic_year: string | null
  learner_classification: string
  confidence: string
  data_sufficiency: string
  overall_performance: number | null
  recent_performance: number | null
  improvement_trend: string
  learning_gap_count: number
  primary_gap: string | null
  total_attempts: number
}

export interface TeacherStudentListResponse {
  total_count: number
  filtered_count: number
  students: TeacherStudentListItem[]
}

export interface AcademicProfileData {
  id: string
  full_name: string
  email: string
  usn: string
  branch: string | null
  semester: number | null
  section: string | null
  academic_year: string | null
  college_id: string | null
  college_name: string | null
}

export interface ProgressMetrics {
  previous_score: number | null
  recent_score: number | null
  score_change: number | null
  total_evaluations: number
  active_gaps_count: number
  high_priority_actions_count: number
}

export interface TeacherStudentDetailResponse {
  academic_profile: AcademicProfileData
  performance_profile: StudentPerformanceProfile
  learner_profile: LearnerProfile
  learning_gaps: StudentLearningGapsResponse
  recommendations: StudentRecommendationsResponse
  progress: ProgressMetrics
  generated_at: string
}

/**
 * GET /teacher/dashboard/summary
 * Fetch cohort overview, distributions, attention and high-performing student lists for the teacher's institution.
 */
export const getTeacherDashboardSummary = (): Promise<TeacherDashboardSummaryResponse> =>
  apiFetch<TeacherDashboardSummaryResponse>('/teacher/dashboard/summary')

/**
 * GET /teacher/students
 * Fetch searchable and filterable list of students belonging to the teacher's institution.
 */
export const getTeacherStudents = (
  params?: {
    branch?: string
    semester?: number
    section?: string
    classification?: string
    min_score?: number
    max_score?: number
    has_gaps?: boolean
    search?: string
    page?: number
    page_size?: number
  }
): Promise<TeacherStudentListResponse> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  return apiFetch<TeacherStudentListResponse>(`/teacher/students${qs ? `?${qs}` : ''}`)
}

/**
 * GET /teacher/students/:student_id
 * Fetch 360-degree academic intelligence profile for a single student belonging to the teacher's institution.
 */
export const getTeacherStudentDetail = (studentId: string): Promise<TeacherStudentDetailResponse> =>
  apiFetch<TeacherStudentDetailResponse>(`/teacher/students/${studentId}`)




