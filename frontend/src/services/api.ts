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

export function validateApiBaseUrl(rawUrl: string): string | null {
  const trimmed = rawUrl.trim().replace(/\/$/, '')
  if (!trimmed) return ''
  let parsed: URL
  try {
    parsed = new URL(trimmed)
  } catch {
    return null
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    return null
  }
  const isLocalHost =
    parsed.hostname === 'localhost' ||
    parsed.hostname === '127.0.0.1' ||
    parsed.hostname === '10.0.2.2'
  const isProd = Boolean((import.meta as any).env?.PROD)
  if (isProd && parsed.protocol !== 'https:' && !isLocalHost) {
    return null
  }
  const path = parsed.pathname.replace(/\/$/, '')
  const normalizedPath = path.endsWith('/api/v1') ? path : `${path}/api/v1`
  return `${parsed.origin}${normalizedPath}`
}

export function getApiBaseUrl(): string {
  try {
    const custom = localStorage.getItem('edu_vision_custom_api_url')
    if (custom) {
      const validated = validateApiBaseUrl(custom)
      if (validated) return validated
    }
  } catch {}

  const envUrl = (import.meta as any).env?.VITE_API_URL
  if (envUrl) return envUrl.trim().replace(/\/$/, '')

  // On production web builds (non-Capacitor), default to same-origin proxy
  const isCapacitor = typeof window !== 'undefined' && typeof (window as any)?.Capacitor !== 'undefined'
  const isProd = Boolean((import.meta as any).env?.PROD)
  if (typeof window !== 'undefined' && isProd && !isCapacitor) {
    return `${window.location.origin}/api/v1`
  }

  return 'http://localhost:8000/api/v1'
}

export function setCustomApiUrl(url: string): boolean {
  try {
    if (!url || !url.trim()) {
      localStorage.removeItem('edu_vision_custom_api_url')
      return true
    }
    const validated = validateApiBaseUrl(url)
    if (!validated) return false
    localStorage.setItem('edu_vision_custom_api_url', validated)
    return true
  } catch {
    return false
  }
}

export const BASE = getApiBaseUrl()
const TOKEN_KEY = 'edu_vision_token'

function parseContentDispositionFilename(disposition: string | null, fallback: string): string {
  if (!disposition) return fallback
  // RFC 5987 filename*=UTF-8''...
  const starMatch = disposition.match(/filename\*\s*=\s*UTF-8''([^;]+)/i)
  if (starMatch && starMatch[1]) {
    try {
      return decodeURIComponent(starMatch[1].trim())
    } catch {
      return starMatch[1].trim()
    }
  }
  const plainMatch = disposition.match(/filename\s*=\s*"?([^";]+)"?/i)
  if (plainMatch && plainMatch[1]) {
    return plainMatch[1].trim()
  }
  return fallback
}

/**
 * The backend server origin (scheme + host + port).
 * Used to resolve relative image/content URLs from diagram responses.
 */
export function getBackendOrigin(): string {
  try {
    return new URL(getApiBaseUrl()).origin
  } catch {
    return 'http://localhost:8000'
  }
}

export const BACKEND_ORIGIN: string = getBackendOrigin()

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
  const origin = getBackendOrigin()
  // Relative path starting with / — prepend backend origin
  if (url.startsWith('/')) return `${origin}${url}`
  // Fallback: prepend as-is
  return `${origin}/${url}`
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

  const baseUrl = getApiBaseUrl()
  const res = await fetch(`${baseUrl}${path}`, { ...options, headers })

  if (res.status === 401) {
    if (typeof window !== 'undefined' && path !== '/auth/login') {
      window.dispatchEvent(new Event('edu-vision:unauthorized'))
    }
    throw new Error('__401__')
  }
  if (res.status === 403) throw new Error('__403__')

  if (!res.ok) {
    // Surface safe validation/error messages when explicitly JSON detail strings
    const errBody = await res.json().catch(() => null)
    const msg = typeof errBody?.detail === 'string' && errBody.detail.length < 220
      ? errBody.detail
      : `Request failed (${res.status}).`
    throw new Error(msg)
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
  phone_number?: string | null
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
  const baseUrl = getApiBaseUrl()
  const res = await fetch(`${baseUrl}/rag/upload`, {
    method: 'POST',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: formData,
  })
  if (res.status === 401 && typeof window !== 'undefined') {
    window.dispatchEvent(new Event('edu-vision:unauthorized'))
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Upload failed')
  }
  return res.json()
}

/** GET /documents/{id}/download — download or view document PDF file */
export const downloadDocumentFile = async (
  documentId: string,
  defaultName: string = 'document.pdf'
): Promise<void> => {
  const token = sessionStorage.getItem(TOKEN_KEY)
  const baseUrl = getApiBaseUrl()
  const res = await fetch(`${baseUrl}/documents/${documentId}/download`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (res.status === 401 && typeof window !== 'undefined') {
    window.dispatchEvent(new Event('edu-vision:unauthorized'))
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Failed to download document.')
  }
  const blob = await res.blob()
  const filename = parseContentDispositionFilename(res.headers.get('Content-Disposition'), defaultName)
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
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
    offering_id?: string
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

// ─── Phase 38: Academic Intervention & Faculty Action Center ─────────────────

export interface FacultyInterventionItem {
  id: string
  student_id: string
  student_name: string
  usn: string
  branch?: string | null
  semester?: number | null
  section?: string | null
  learner_classification: string
  intervention_type:
    | 'CONCEPT_SUPPORT'
    | 'ANSWER_WRITING_SUPPORT'
    | 'SCHEME_ALIGNMENT_SUPPORT'
    | 'APPLICATION_PRACTICE'
    | 'REVISION_SUPPORT'
    | 'CONSISTENCY_SUPPORT'
    | 'GENERAL_DIAGNOSTIC_ASSESSMENT'
    | 'ENRICHMENT_FOR_HIGH_PERFORMER'
  priority: number
  severity: 'CRITICAL' | 'HIGH' | 'MODERATE' | 'LOW'
  reason: string
  supporting_evidence: string[]
  recommended_faculty_action: string
  topic?: string | null
  related_learning_gap?: string | null
  related_recommendation?: string | null
  expected_academic_outcome: string
  performance_trend?: string | null
  generated_at: string
}

export interface StudentInterventionsResponse {
  student_id: string
  full_name: string
  usn: string
  branch?: string | null
  semester?: number | null
  section?: string | null
  college_name?: string | null
  learner_classification: string
  total_interventions: number
  interventions: FacultyInterventionItem[]
  generated_at: string
}

export interface CohortInterventionSummary {
  total_active_interventions: number
  immediate_attention_count: number
  monitoring_count: number
  enrichment_count: number
  most_common_gap?: string | null
  most_common_intervention?: string | null
  declining_students_count: number
}

export interface CohortInterventionsResponse {
  institution_id?: string | null
  institution_name?: string | null
  summary: CohortInterventionSummary
  total_count: number
  filtered_count: number
  interventions: FacultyInterventionItem[]
}

/**
 * GET /teacher/students/:student_id/interventions
 * Fetch prioritized faculty intervention directives for an individual student.
 */
export const getStudentInterventions = (studentId: string): Promise<StudentInterventionsResponse> =>
  apiFetch<StudentInterventionsResponse>(`/teacher/students/${studentId}/interventions`)

/**
 * GET /teacher/interventions
 * Fetch cohort-level faculty intervention directives with filtering and summary metrics.
 */
export const getTeacherInterventions = (
  params?: {
    branch?: string
    semester?: number
    section?: string
    intervention_type?: string
    severity?: string
    priority?: number
    learner_classification?: string
    search?: string
    limit?: number
    offset?: number
  }
): Promise<CohortInterventionsResponse> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  return apiFetch<CohortInterventionsResponse>(`/teacher/interventions${qs ? `?${qs}` : ''}`)
}

// ---------------------------------------------------------------------------
// Phase 39: Faculty Intervention Tracking & Student Progress Loop
// ---------------------------------------------------------------------------

export type InterventionStatus = 'RECOMMENDED' | 'ACKNOWLEDGED' | 'IN_PROGRESS' | 'COMPLETED' | 'DISMISSED'

export interface TrackedInterventionItem {
  id: string
  student_id: string
  student_name: string
  usn: string
  branch?: string | null
  semester?: number | null
  section?: string | null
  college_id?: string | null
  created_by?: string | null
  created_by_name?: string | null
  intervention_type: string
  severity: string
  priority: number
  topic?: string | null
  reason: string
  evidence?: string[]
  recommended_action: string
  expected_outcome: string
  status: InterventionStatus
  faculty_note?: string | null
  created_at: string
  acknowledged_at?: string | null
  completed_at?: string | null
  updated_at?: string | null
}

export interface CreateInterventionPayload {
  intervention_type: string
  severity: string
  priority?: number
  topic?: string | null
  reason: string
  evidence?: string[]
  recommended_action: string
  expected_outcome: string
  status?: InterventionStatus
  faculty_note?: string | null
}

export interface UpdateInterventionPayload {
  status?: InterventionStatus
  faculty_note?: string | null
}

export interface StudentInterventionHistoryResponse {
  student_id: string
  full_name: string
  usn: string
  total_interventions: number
  active_count: number
  completed_count: number
  dismissed_count: number
  interventions: TrackedInterventionItem[]
}

export interface InstitutionInterventionHistoryResponse {
  institution_id?: string | null
  total_count: number
  filtered_count: number
  interventions: TrackedInterventionItem[]
}

export interface InterventionOutcomeItem {
  intervention_id: string
  intervention_type: string
  topic?: string | null
  severity: string
  status: string
  completed_at?: string | null
  attempts_before_count: number
  attempts_after_count: number
  baseline_evaluations_count?: number
  followup_evaluations_count?: number
  average_score_before?: number | null
  average_score_after?: number | null
  score_delta?: number | null
  percentage_point_delta?: number | null
  days_between_baseline_and_followup?: number | null
  evidence_quality?: 'HIGH' | 'MODERATE' | 'LIMITED' | 'INSUFFICIENT'
  target_gap_resolved?: boolean | null
  comparison_non_target_delta?: number | null
  outcome_category: 'IMPROVED' | 'STABLE' | 'DECLINED' | 'INSUFFICIENT_DATA'
  trajectory_change?: string | null
  topic_score_before?: number | null
  topic_score_after?: number | null
  topic_delta?: number | null
  explanation: string
  causal_disclaimer?: string
  methodology_note?: string
}

export interface StudentInterventionOutcomesResponse {
  student_id: string
  full_name: string
  usn: string
  completed_intervention_count: number
  improved_count: number
  stable_count: number
  declined_count: number
  insufficient_data_count: number
  average_score_before?: number | null
  average_score_after?: number | null
  average_delta?: number | null
  outcome_confidence: 'HIGH' | 'MEDIUM' | 'LOW' | 'INSUFFICIENT_DATA'
  overall_evidence_quality?: 'HIGH' | 'MODERATE' | 'LIMITED' | 'INSUFFICIENT'
  data_sufficiency: 'sufficient' | 'moderate' | 'insufficient'
  causal_disclaimer?: string
  methodology_note?: string
  outcomes: InterventionOutcomeItem[]
  evaluated_at: string
}

export interface FacultyTrackingKpisResponse {
  active_interventions_count: number
  completed_count: number
  students_improved_count: number
  students_requiring_followup_count: number
  insufficient_followup_count: number
  causal_disclaimer?: string
}

/**
 * GET /teacher/students/:student_id/interventions/history
 * Fetch chronological intervention history for an individual student.
 */
export const getStudentInterventionHistory = (studentId: string): Promise<StudentInterventionHistoryResponse> =>
  apiFetch<StudentInterventionHistoryResponse>(`/teacher/students/${studentId}/interventions/history`)

/**
 * POST /teacher/students/:student_id/interventions
 * Record a faculty intervention for an individual student.
 */
export const createFacultyIntervention = (
  studentId: string,
  payload: CreateInterventionPayload
): Promise<TrackedInterventionItem> =>
  apiFetch<TrackedInterventionItem>(`/teacher/students/${studentId}/interventions`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })

/**
 * PATCH /teacher/interventions/:intervention_id
 * Update lifecycle state or faculty academic notes.
 */
export const updateFacultyIntervention = (
  interventionId: string,
  payload: UpdateInterventionPayload
): Promise<TrackedInterventionItem> =>
  apiFetch<TrackedInterventionItem>(`/teacher/interventions/${interventionId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })

/**
 * GET /teacher/interventions/history
 * Fetch filterable institution-scoped intervention history.
 */
export const getInstitutionInterventionHistory = (
  params?: {
    status?: string
    intervention_type?: string
    severity?: string
    branch?: string
    semester?: number
    start_date?: string
    end_date?: string
    search?: string
    limit?: number
    offset?: number
  }
): Promise<InstitutionInterventionHistoryResponse> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  return apiFetch<InstitutionInterventionHistoryResponse>(`/teacher/interventions/history${qs ? `?${qs}` : ''}`)
}

/**
 * GET /teacher/students/:student_id/intervention-outcomes
 * Evaluate empirical academic progress and before/after performance shifts.
 */
export const getStudentInterventionOutcomes = (studentId: string): Promise<StudentInterventionOutcomesResponse> =>
  apiFetch<StudentInterventionOutcomesResponse>(`/teacher/students/${studentId}/intervention-outcomes`)

/**
 * GET /teacher/interventions/tracking-kpis
 * Fetch cohort-level intervention tracking KPIs.
 */
export const getFacultyTrackingKpis = (): Promise<FacultyTrackingKpisResponse> =>
  apiFetch<FacultyTrackingKpisResponse>(`/teacher/interventions/tracking-kpis`)

// ---------------------------------------------------------------------------
// Phase 40: Academic Reporting & Intelligence Export
// ---------------------------------------------------------------------------

export interface ReportMetadata {
  report_type: 'STUDENT_360_ACADEMIC_REPORT' | 'COHORT_ACADEMIC_REPORT'
  generated_at: string
  reporting_period: string
  from_date?: string | null
  to_date?: string | null
  data_sufficiency: 'sufficient' | 'moderate' | 'insufficient'
  evaluation_count: number
}

export interface StudentAcademicIdentity {
  id: string
  full_name: string
  institution_id?: string | null
  institution_name?: string | null
  usn: string
  branch?: string | null
  semester?: number | null
  section?: string | null
  academic_year?: string | null
}

export interface StudentPerformanceSummary {
  overall_score?: number | null
  recent_score?: number | null
  trend: string
  evaluations_count: number
  topic_mastery: Record<string, any>
  strengths: string[]
  attention_areas: string[]
}

export interface LearnerClassificationReport {
  classification: string
  classification_label: string
  confidence: number
  rationale: string
}

export interface StudentAcademicReportResponse {
  report_metadata: ReportMetadata
  student_identity: StudentAcademicIdentity
  performance_summary: StudentPerformanceSummary
  learner_classification: LearnerClassificationReport
  learning_gaps: Array<Record<string, any>>
  personalized_recommendations: Array<Record<string, any>>
  faculty_interventions: Array<Record<string, any>>
  intervention_history: TrackedInterventionItem[]
  intervention_outcomes?: StudentInterventionOutcomesResponse | null
}

export interface CohortAcademicReportResponse {
  report_metadata: ReportMetadata
  institution_id: string
  institution_name: string
  filters_applied: Record<string, any>
  cohort_summary: {
    total_students: number
    students_with_sufficient_data: number
    students_with_insufficient_data: number
  }
  learner_distribution: Record<string, number>
  common_learning_gaps: Array<{
    topic: string
    gap_type: string
    severity: string
    affected_students_count: number
    recommended_action?: string
  }>
  performance_trajectory_distribution: Record<string, number>
  intervention_statistics: {
    total_recorded_interventions: number
    active_in_flight: number
    completed: number
    dismissed: number
  }
  students_needing_attention: Array<{
    student_id: string
    full_name: string
    usn: string
    branch?: string | null
    semester?: number | null
    section?: string | null
    overall_score?: number | null
    trend?: string | null
    primary_attention_reason: string
  }>
  high_performing_students: Array<{
    student_id: string
    full_name: string
    usn: string
    branch?: string | null
    semester?: number | null
    section?: string | null
    overall_score?: number | null
    trend?: string | null
    enrichment_opportunity: string
  }>
  intervention_outcome_summary: {
    total_evaluated_interventions: number
    improved_count: number
    stable_count: number
    declined_count: number
    insufficient_data_count: number
    average_score_delta?: number | null
  }
}

/**
 * GET /teacher/students/:student_id/academic-report
 * Retrieve comprehensive 360° academic report for student.
 */
export const getStudentAcademicReport = (
  studentId: string,
  fromDate?: string,
  toDate?: string
): Promise<StudentAcademicReportResponse> => {
  const query = new URLSearchParams()
  if (fromDate) query.append('from_date', fromDate)
  if (toDate) query.append('to_date', toDate)
  const qs = query.toString()
  return apiFetch<StudentAcademicReportResponse>(
    `/teacher/students/${studentId}/academic-report${qs ? `?${qs}` : ''}`
  )
}

/**
 * GET /teacher/reports/cohort
 * Retrieve institution-scoped cohort intelligence report with filters.
 */
export const getCohortAcademicReport = (params?: {
  branch?: string
  semester?: number
  section?: string
  classification?: string
  from_date?: string
  to_date?: string
}): Promise<CohortAcademicReportResponse> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  return apiFetch<CohortAcademicReportResponse>(`/teacher/reports/cohort${qs ? `?${qs}` : ''}`)
}

/**
 * Download student 360° academic report as formatted JSON file.
 */
export const exportStudentAcademicReportJson = async (
  studentId: string,
  fromDate?: string,
  toDate?: string
): Promise<void> => {
  const query = new URLSearchParams()
  if (fromDate) query.append('from_date', fromDate)
  if (toDate) query.append('to_date', toDate)
  const qs = query.toString()
  const token = sessionStorage.getItem(TOKEN_KEY)
  const baseUrl = getApiBaseUrl()
  const res = await fetch(`${baseUrl}/teacher/students/${studentId}/academic-report/export${qs ? `?${qs}` : ''}`, {
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  })
  if (res.status === 401 && typeof window !== 'undefined') {
    window.dispatchEvent(new Event('edu-vision:unauthorized'))
  }
  if (!res.ok) throw new Error('Export failed')
  const blob = await res.blob()
  const filename = parseContentDispositionFilename(
    res.headers.get('Content-Disposition'),
    `academic_report_${studentId}.json`,
  )
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
}

/**
 * Download institution cohort academic report as formatted JSON file.
 */
export const exportCohortAcademicReportJson = async (params?: {
  branch?: string
  semester?: number
  section?: string
  classification?: string
  from_date?: string
  to_date?: string
}): Promise<void> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  const token = sessionStorage.getItem(TOKEN_KEY)
  const baseUrl = getApiBaseUrl()
  const res = await fetch(`${baseUrl}/teacher/reports/cohort/export${qs ? `?${qs}` : ''}`, {
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  })
  if (res.status === 401 && typeof window !== 'undefined') {
    window.dispatchEvent(new Event('edu-vision:unauthorized'))
  }
  if (!res.ok) throw new Error('Cohort export failed')
  const blob = await res.blob()
  const filename = parseContentDispositionFilename(
    res.headers.get('Content-Disposition'),
    'cohort_report.json',
  )
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
}

/**
 * Phase 49: Download student 360° academic report as styled PDF file.
 */
export const exportStudentAcademicReportPdf = async (
  studentId: string,
  fromDate?: string,
  toDate?: string
): Promise<void> => {
  const query = new URLSearchParams()
  if (fromDate) query.append('from_date', fromDate)
  if (toDate) query.append('to_date', toDate)
  const qs = query.toString()
  const token = sessionStorage.getItem(TOKEN_KEY)
  const baseUrl = getApiBaseUrl()
  const res = await fetch(`${baseUrl}/teacher/students/${studentId}/academic-report/pdf${qs ? `?${qs}` : ''}`, {
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  })
  if (res.status === 401 && typeof window !== 'undefined') {
    window.dispatchEvent(new Event('edu-vision:unauthorized'))
  }
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to download student PDF report')
  }
  const blob = await res.blob()
  const filename = parseContentDispositionFilename(
    res.headers.get('Content-Disposition'),
    `academic_report_${studentId}.pdf`,
  )
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
}

/**
 * Phase 49: Download institution cohort academic report as styled PDF file.
 */
export const exportCohortAcademicReportPdf = async (params?: {
  branch?: string
  semester?: number
  section?: string
  classification?: string
  from_date?: string
  to_date?: string
}): Promise<void> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  const token = sessionStorage.getItem(TOKEN_KEY)
  const baseUrl = getApiBaseUrl()
  const res = await fetch(`${baseUrl}/teacher/reports/cohort/pdf${qs ? `?${qs}` : ''}`, {
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  })
  if (res.status === 401 && typeof window !== 'undefined') {
    window.dispatchEvent(new Event('edu-vision:unauthorized'))
  }
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to download cohort PDF report')
  }
  const blob = await res.blob()
  const filename = parseContentDispositionFilename(
    res.headers.get('Content-Disposition'),
    'cohort_report.pdf',
  )
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
}



// ---------------------------------------------------------------------------
// Phase 41: Institution & Academic Administration Types & Client
// ---------------------------------------------------------------------------

export interface AdminInstitution {
  id: string
  code: string
  name: string
  active: boolean
  created_at: string
  student_count: number
  teacher_count: number
}

export interface UpdateInstitutionPayload {
  name?: string
  active?: boolean
}

export interface AdminUser {
  id: string
  name: string
  email: string
  phone_number?: string
  role: string
  account_status: string
  is_active: boolean
  is_verified: boolean
  college_id?: string
  college_name?: string
  usn?: string
  branch?: string
  semester?: number
  section?: string
  teacher_id?: string
  department?: string
  created_at: string
}

export interface AdminUserDetail {
  id: string
  name: string
  email: string
  phone_number?: string
  role: string
  account_status: string
  is_active: boolean
  is_verified: boolean
  institution?: {
    id: string
    code: string
    name: string
  }
  academic_profile?: {
    usn?: string
    branch?: string
    semester?: number
    section?: string
    academic_year?: string
    teacher_id?: string
    department?: string
    bio?: string
  }
  created_at: string
}

export interface AdminStudent {
  id: string
  student_id: string
  name: string
  email: string
  usn: string
  branch?: string
  semester?: number
  section?: string
  academic_year?: string
  status: string
  is_active: boolean
  created_at: string
}

export interface AdminTeacher {
  id: string
  teacher_id_str?: string
  name: string
  email: string
  department: string
  status: string
  is_active: boolean
  created_at: string
}

export interface AdminAcademicOverview {
  institution_id?: string
  institution_name?: string
  branches: string[]
  semesters: number[]
  sections: string[]
  academic_years: string[]
  total_students: number
  total_teachers: number
  total_active_users: number
  pending_verification_accounts: number
  student_counts: {
    total: number
    by_branch: Record<string, number>
    by_semester: Record<string, number>
  }
  teacher_counts: {
    total: number
    by_department: Record<string, number>
  }
}

export const getAdminInstitutions = async (): Promise<AdminInstitution[]> => {
  return apiFetch<AdminInstitution[]>('/admin/institutions')
}

export const getAdminInstitution = async (id: string): Promise<AdminInstitution> => {
  return apiFetch<AdminInstitution>(`/admin/institutions/${id}`)
}

export const updateAdminInstitution = async (
  id: string,
  payload: UpdateInstitutionPayload,
): Promise<AdminInstitution> => {
  return apiFetch<AdminInstitution>(`/admin/institutions/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export const getAdminUsers = async (params?: {
  role?: string
  status?: string
  branch?: string
  semester?: number
  section?: string
  search?: string
}): Promise<AdminUser[]> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  return apiFetch<AdminUser[]>(`/admin/users${qs ? `?${qs}` : ''}`)
}

export const getAdminUserDetail = async (userId: string): Promise<AdminUserDetail> => {
  return apiFetch<AdminUserDetail>(`/admin/users/${userId}`)
}

export const getAdminStudents = async (params?: {
  branch?: string
  semester?: number
  section?: string
  academic_year?: string
  status?: string
  search?: string
}): Promise<AdminStudent[]> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  return apiFetch<AdminStudent[]>(`/admin/students${qs ? `?${qs}` : ''}`)
}

export const updateAdminStudentStatus = async (
  studentId: string,
  status: string,
): Promise<AdminStudent> => {
  return apiFetch<AdminStudent>(`/admin/students/${studentId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  })
}

export const getAdminTeachers = async (params?: {
  status?: string
  search?: string
  branch?: string
}): Promise<AdminTeacher[]> => {
  const query = new URLSearchParams()
  if (params) {
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        query.append(key, String(val))
      }
    })
  }
  const qs = query.toString()
  return apiFetch<AdminTeacher[]>(`/admin/teachers${qs ? `?${qs}` : ''}`)
}

export const updateAdminTeacherStatus = async (
  teacherId: string,
  status: string,
): Promise<AdminTeacher> => {
  return apiFetch<AdminTeacher>(`/admin/teachers/${teacherId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  })
}

export const getAdminAcademicOverview = async (): Promise<AdminAcademicOverview> => {
  return apiFetch<AdminAcademicOverview>('/admin/academic-overview')
}

// ---------------------------------------------------------------------------
// Phase 42: Notifications & Academic Alerts
// ---------------------------------------------------------------------------

export interface NotificationItem {
  id: string
  user_id: string
  college_id?: string | null
  notification_type:
    | 'STUDENT_PERFORMANCE'
    | 'LEARNING_GAP'
    | 'RECOMMENDATION'
    | 'INTERVENTION'
    | 'INTERVENTION_OUTCOME'
    | 'FACULTY_ATTENTION'
    | 'ACADEMIC_REMINDER'
    | 'SYSTEM'
    | string
  title: string
  message: string
  severity: 'INFO' | 'LOW' | 'MEDIUM' | 'HIGH' | string
  is_read: boolean
  related_student_id?: string | null
  related_intervention_id?: string | null
  created_at: string
  read_at?: string | null
}

export interface UnreadCountResponse {
  unread_count: number
}

export interface MarkAllReadResponse {
  marked_count: number
}

export const getNotifications = async (params?: {
  unread_only?: boolean
  notification_type?: string
  severity?: string
  limit?: number
  offset?: number
}): Promise<NotificationItem[]> => {
  const query = new URLSearchParams()
  if (params) {
    if (params.unread_only !== undefined) query.append('unread_only', String(params.unread_only))
    if (params.notification_type) query.append('notification_type', params.notification_type)
    if (params.severity) query.append('severity', params.severity)
    if (params.limit !== undefined) query.append('limit', String(params.limit))
    if (params.offset !== undefined) query.append('offset', String(params.offset))
  }
  const qs = query.toString()
  return apiFetch<NotificationItem[]>(`/notifications${qs ? `?${qs}` : ''}`)
}

export const getUnreadNotificationCount = async (): Promise<UnreadCountResponse> => {
  return apiFetch<UnreadCountResponse>('/notifications/unread-count')
}

export const markNotificationAsRead = async (
  notificationId: string,
): Promise<NotificationItem> => {
  return apiFetch<NotificationItem>(`/notifications/${notificationId}/read`, {
    method: 'PATCH',
  })
}

export const markAllNotificationsAsRead = async (): Promise<MarkAllReadResponse> => {
  return apiFetch<MarkAllReadResponse>('/notifications/read-all', {
    method: 'PATCH',
  })
}

// ---------------------------------------------------------------------------
// Phase 43: System-Wide Analytics
// ---------------------------------------------------------------------------

export interface AnalyticsFilterParams {
  branch?: string
  semester?: number | string
  section?: string
  academic_year?: string
  from_date?: string
  to_date?: string
  college_id?: string
}

export interface AnalyticsDataCoverage {
  total_students: number
  students_with_evaluations: number
  students_without_evaluations: number
  evaluation_count: number
  evaluation_coverage_percentage: number
  intervention_count: number
  earliest_evaluation_date?: string | null
  latest_evaluation_date?: string | null
  time_span_days?: number | null
  minimum_sample_threshold: number
  data_completeness_status: 'NO_DATA' | 'INSUFFICIENT_DATA' | 'LIMITED_DATA' | 'SUFFICIENT_DATA' | 'HIGH_COVERAGE'
  analytics_confidence: 'NONE' | 'INSUFFICIENT' | 'LOW' | 'MEDIUM' | 'HIGH'
  confidence_rationale: string
}

export interface CohortLongitudinalPoint {
  period: string
  period_start: string
  period_end: string
  evaluations_count: number
  participating_students_count: number
  average_score: number
  min_score: number
  max_score: number
}

export interface AnalyticsOverviewResponse {
  institution_id?: string | null
  institution_name: string
  data_coverage?: AnalyticsDataCoverage
  total_students: number
  total_teachers: number
  students_with_sufficient_data: number
  students_with_insufficient_data: number
  average_overall_performance?: number | null
  learner_classification_distribution: {
    high_performing: number
    good: number
    developing: number
    needs_improvement: number
    insufficient_data: number
  }
  performance_trajectory_distribution: {
    improving: number
    stable: number
    declining: number
    insufficient_data: number
  }
  learning_gap_distribution: Record<string, number>
  intervention_statistics: {
    recommended: number
    acknowledged: number
    in_progress: number
    completed: number
    dismissed: number
    active_in_flight: number
  }
  intervention_outcome_distribution: {
    improved: number
    stable: number
    declined: number
    insufficient_followup_data: number
  }
  notification_statistics: {
    total: number
    unread: number
    high_severity: number
    medium_severity: number
    low_severity: number
    info_severity: number
  }
  students_needing_attention: Array<{
    student_id: string
    full_name: string
    usn?: string
    branch?: string
    semester?: number
    section?: string
    average_score?: number
    trajectory?: string
    recommendation?: string
  }>
  high_performing_students: Array<{
    student_id: string
    full_name: string
    usn?: string
    branch?: string
    semester?: number
    section?: string
    average_score?: number
    trajectory?: string
    enrichment_opportunity?: string
  }>
  academic_activity_summary: {
    evaluations_count: number
    interventions_count: number
    recommendations_count: number
    notifications_count: number
    reports_generated_count: number
  }
  filters_applied: Record<string, any>
}

export interface PerformanceAnalyticsResponse {
  institution_id?: string | null
  institution_name: string
  data_coverage?: AnalyticsDataCoverage
  overall_performance_distribution: Record<string, number>
  recent_performance_distribution: Record<string, number>
  trajectory_distribution: Record<string, number>
  topic_performance: Array<{
    topic: string
    average_score: number
    attempt_count: number
    mastery_level: string
  }>
  branch_summaries: Array<{
    branch: string
    student_count: number
    sufficient_data_count: number
    average_score?: number | null
  }>
  semester_summaries: Array<{
    semester: number
    student_count: number
    sufficient_data_count: number
    average_score?: number | null
  }>
  longitudinal_trends?: CohortLongitudinalPoint[]
  longitudinal_status?: string
  longitudinal_rationale?: string
  filters_applied: Record<string, any>
}

export interface GapTypeDetail {
  gap_type: string
  total_occurrences: number
  high_severity_count: number
  moderate_severity_count: number
  low_severity_count: number
  affected_students_count: number
  sample_topics: string[]
}

export interface LearningNeedsAnalyticsResponse {
  institution_id?: string | null
  institution_name: string
  data_coverage?: AnalyticsDataCoverage
  total_learning_gaps: number
  concept_gaps: GapTypeDetail
  answer_writing_gaps: GapTypeDetail
  scheme_alignment_gaps: GapTypeDetail
  application_gaps: GapTypeDetail
  revision_gaps: GapTypeDetail
  consistency_gaps: GapTypeDetail
  filters_applied: Record<string, any>
}

export interface InterventionAnalyticsResponse {
  institution_id?: string | null
  institution_name: string
  data_coverage?: AnalyticsDataCoverage
  status_counts: {
    recommended: number
    acknowledged: number
    in_progress: number
    completed: number
    dismissed: number
  }
  outcome_counts: {
    improved_after_intervention: number
    stable: number
    declined: number
    insufficient_followup_data: number
  }
  average_score_delta?: number | null
  active_count: number
  completed_count: number
  language_note: string
  causal_disclaimer?: string
  filters_applied: Record<string, any>
}

export interface AcademicActivityResponse {
  institution_id?: string | null
  institution_name: string
  evaluations_count: number
  interventions_count: number
  recommendations_count: number
  notifications_count: number
  reports_generated_count: number
  reporting_period: string
  from_date?: string | null
  to_date?: string | null
}

function buildQueryString(params?: AnalyticsFilterParams): string {
  if (!params) return ''
  const query = new URLSearchParams()
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== '') {
      query.append(key, String(val))
    }
  })
  const qs = query.toString()
  return qs ? `?${qs}` : ''
}

export const getAdminAnalyticsOverview = async (
  params?: AnalyticsFilterParams,
): Promise<AnalyticsOverviewResponse> => {
  return apiFetch<AnalyticsOverviewResponse>(`/admin/analytics/overview${buildQueryString(params)}`)
}

export const getAdminAnalyticsPerformance = async (
  params?: AnalyticsFilterParams,
): Promise<PerformanceAnalyticsResponse> => {
  return apiFetch<PerformanceAnalyticsResponse>(`/admin/analytics/performance${buildQueryString(params)}`)
}

export const getAdminAnalyticsLearningNeeds = async (
  params?: AnalyticsFilterParams,
): Promise<LearningNeedsAnalyticsResponse> => {
  return apiFetch<LearningNeedsAnalyticsResponse>(`/admin/analytics/learning-needs${buildQueryString(params)}`)
}

export const getAdminAnalyticsInterventions = async (
  params?: AnalyticsFilterParams,
): Promise<InterventionAnalyticsResponse> => {
  return apiFetch<InterventionAnalyticsResponse>(`/admin/analytics/interventions${buildQueryString(params)}`)
}

export const getAdminAnalyticsActivity = async (
  params?: AnalyticsFilterParams,
): Promise<AcademicActivityResponse> => {
  return apiFetch<AcademicActivityResponse>(`/admin/analytics/activity${buildQueryString(params)}`)
}

// ---------------------------------------------------------------------------
// RAG Chat & Student Performance API (Phase 49)
// ---------------------------------------------------------------------------

export interface ChatSourceItem {
  source: string
  page: number
}

export interface ChatApiResponse {
  answer: string
  sources: ChatSourceItem[]
  context?: string
  intent?: string
}

export async function sendChatMessage(
  question: string,
  documentId?: string,
  history?: { role: string; text: string }[],
): Promise<ChatApiResponse> {
  return apiFetch<ChatApiResponse>('/rag/chat', {
    method: 'POST',
    body: JSON.stringify({
      question,
      document_id: documentId || null,
      history: history || null,
    }),
  })
}

export interface StudentTopicProficiency {
  topic: string
  evaluations_count: number
  average_score: number
  proficiency_level: string
}

export interface StudentPerformanceProfileResponse extends Partial<StudentPerformanceProfile> {
  student_id: string
  usn: string | null
  full_name: string
  branch: string | null
  semester: number | null
  section?: string | null
  total_evaluations?: number
  total_attempts?: number
  total_questions_attempted?: number
  overall_score?: number | null
  overall_performance_score?: number | null
  average_mock_score?: number | null
  recent_score?: number | null
  recent_performance_score?: number | null
  score_trend?: number | null
  improvement_direction?: string
  improvement_trend?: string
  improvement_trend_explanation?: string
  topic_breakdown?: StudentTopicProficiency[]
  topic_performance?: TopicPerformanceMetric[]
  strong_areas?: string[]
  areas_needing_attention?: string[]
  scheme_alignment?: {
    aligned_schemes: string[]
    primary_scheme: string
    alignment_confidence: number
  } | null
}

export async function fetchMyPerformanceProfile(): Promise<StudentPerformanceProfileResponse> {
  return apiFetch<StudentPerformanceProfileResponse>('/students/me/performance-profile')
}

// ---------------------------------------------------------------------------
// Profile & Account Management API
// ---------------------------------------------------------------------------

export interface UpdateProfilePayload {
  full_name?: string
  phone_number?: string | null
  semester?: number
  section?: string | null
  branch?: string | null
}

export async function updateMyProfile(payload: UpdateProfilePayload): Promise<UserProfile> {
  return apiFetch<UserProfile>('/auth/me', {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export interface ChangePasswordPayload {
  current_password: string
  new_password: string
}

export async function changePassword(payload: ChangePasswordPayload): Promise<{ message: string }> {
  return apiFetch<{ message: string }>('/auth/change-password', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function forgotPassword(email: string): Promise<{ message: string }> {
  return apiFetch<{ message: string }>('/auth/forgot-password', {
    method: 'POST',
    body: JSON.stringify({ email }),
  })
}

export async function resetPassword(token: string, new_password: string): Promise<{ message: string }> {
  return apiFetch<{ message: string }>('/auth/reset-password', {
    method: 'POST',
    body: JSON.stringify({ token, new_password }),
  })
}

export async function requestAccountDeactivation(): Promise<{ message: string }> {
  return apiFetch<{ message: string }>('/auth/request-deactivation', {
    method: 'POST',
  })
}

export async function getWsTicket(): Promise<{ ticket: string; expires_in: number }> {
  return apiFetch<{ ticket: string; expires_in: number }>('/notifications/ws-ticket', {
    method: 'POST',
  })
}

export interface StudentActivityItem {
  id: string
  title: string
  activity_type: string
  score_percentage: number | null
  submitted_at: string
  status: string
}

export async function fetchMyActivities(): Promise<StudentActivityItem[]> {
  try {
    return await apiFetch<StudentActivityItem[]>('/students/me/activities')
  } catch {
    return []
  }
}

// ─── Phase 50: Teacher-Class-Subject Assignment & Academic Structure ───────────

export interface TeacherAssignedOfferingItem {
  assignment_id: string
  offering_id: string
  department_code: string
  department_name: string
  academic_year: string
  semester_number: number
  semester_name: string
  section_name: string
  subject_code: string
  subject_name: string
  role_description?: string
  enrolled_students_count: number
  assigned_at: string
}

export interface TeacherAssignedOfferingsResponse {
  teacher_id: string
  total_assignments: number
  assignments: TeacherAssignedOfferingItem[]
}

/**
 * GET /teacher/assignments
 * Fetch active teaching assignments for the current teacher with enrolled counts.
 */
export const getTeacherAssignments = (): Promise<TeacherAssignedOfferingsResponse> =>
  apiFetch<TeacherAssignedOfferingsResponse>('/teacher/assignments')

export interface DepartmentItem {
  id: string
  college_id: string
  code: string
  name: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface AcademicYearItem {
  id: string
  college_id: string
  name: string
  start_date?: string
  end_date?: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface AcademicSemesterItem {
  id: string
  college_id: string
  semester_number: number
  name: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface AcademicSectionItem {
  id: string
  college_id: string
  department_id: string
  name: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface SubjectItem {
  id: string
  college_id: string
  department_id?: string
  code: string
  name: string
  semester_number?: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface ClassOfferingDetailItem {
  id: string
  college_id: string
  department_id: string
  department_code: string
  department_name: string
  academic_year_id: string
  academic_year_name: string
  semester_id: string
  semester_number: number
  semester_name: string
  section_id: string
  section_name: string
  subject_id: string
  subject_code: string
  subject_name: string
  is_active: boolean
  enrolled_students_count: number
  assigned_teachers_count: number
  created_at: string
}

export interface StudentEnrollmentItem {
  id: string
  college_id: string
  student_id: string
  student_name?: string
  student_usn?: string
  offering_id: string
  enrollment_status: string
  is_active: boolean
  enrolled_at: string
  created_at: string
}

export interface TeacherAssignmentItem {
  id: string
  college_id: string
  teacher_id: string
  teacher_name?: string
  teacher_email?: string
  offering_id: string
  role_description?: string
  is_active: boolean
  assigned_at: string
  created_at: string
}

// Admin Academic APIs

export const getAdminDepartments = (collegeId?: string): Promise<DepartmentItem[]> =>
  apiFetch<DepartmentItem[]>(`/admin/academic/departments${collegeId ? `?college_id=${collegeId}` : ''}`)

export const createAdminDepartment = (data: { code: string; name: string; college_id?: string }): Promise<DepartmentItem> =>
  apiFetch<DepartmentItem>('/admin/academic/departments', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const getAdminAcademicYears = (collegeId?: string): Promise<AcademicYearItem[]> =>
  apiFetch<AcademicYearItem[]>(`/admin/academic/years${collegeId ? `?college_id=${collegeId}` : ''}`)

export const createAdminAcademicYear = (data: { name: string; start_date?: string; end_date?: string; college_id?: string }): Promise<AcademicYearItem> =>
  apiFetch<AcademicYearItem>('/admin/academic/years', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const getAdminSemesters = (collegeId?: string): Promise<AcademicSemesterItem[]> =>
  apiFetch<AcademicSemesterItem[]>(`/admin/academic/semesters${collegeId ? `?college_id=${collegeId}` : ''}`)

export const getAdminSections = (deptId?: string, collegeId?: string): Promise<AcademicSectionItem[]> => {
  const query = new URLSearchParams()
  if (deptId) query.append('department_id', deptId)
  if (collegeId) query.append('college_id', collegeId)
  const qs = query.toString()
  return apiFetch<AcademicSectionItem[]>(`/admin/academic/sections${qs ? `?${qs}` : ''}`)
}

export const createAdminSection = (data: { department_id: string; name: string; college_id?: string }): Promise<AcademicSectionItem> =>
  apiFetch<AcademicSectionItem>('/admin/academic/sections', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const getAdminSubjects = (deptId?: string, semNum?: number, collegeId?: string): Promise<SubjectItem[]> => {
  const query = new URLSearchParams()
  if (deptId) query.append('department_id', deptId)
  if (semNum) query.append('semester_number', String(semNum))
  if (collegeId) query.append('college_id', collegeId)
  const qs = query.toString()
  return apiFetch<SubjectItem[]>(`/admin/academic/subjects${qs ? `?${qs}` : ''}`)
}

export const createAdminSubject = (data: { code: string; name: string; department_id?: string; semester_number?: number; college_id?: string }): Promise<SubjectItem> =>
  apiFetch<SubjectItem>('/admin/academic/subjects', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const getAdminOfferings = (filters?: {
  department_id?: string
  academic_year_id?: string
  semester_id?: string
  section_id?: string
  subject_id?: string
  college_id?: string
}): Promise<ClassOfferingDetailItem[]> => {
  const query = new URLSearchParams()
  if (filters) {
    Object.entries(filters).forEach(([k, v]) => {
      if (v) query.append(k, v)
    })
  }
  const qs = query.toString()
  return apiFetch<ClassOfferingDetailItem[]>(`/admin/academic/offerings${qs ? `?${qs}` : ''}`)
}

export const createAdminOffering = (data: {
  department_id: string
  academic_year_id: string
  semester_id: string
  section_id: string
  subject_id: string
  college_id?: string
}): Promise<ClassOfferingDetailItem> =>
  apiFetch<ClassOfferingDetailItem>('/admin/academic/offerings', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const getAdminEnrollments = (filters?: {
  offering_id?: string
  student_id?: string
  college_id?: string
}): Promise<StudentEnrollmentItem[]> => {
  const query = new URLSearchParams()
  if (filters) {
    Object.entries(filters).forEach(([k, v]) => {
      if (v) query.append(k, v)
    })
  }
  const qs = query.toString()
  return apiFetch<StudentEnrollmentItem[]>(`/admin/academic/enrollments${qs ? `?${qs}` : ''}`)
}

export const createAdminEnrollment = (data: { student_id: string; offering_id: string }): Promise<StudentEnrollmentItem> =>
  apiFetch<StudentEnrollmentItem>('/admin/academic/enrollments', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const createAdminBulkEnrollment = (data: { offering_id: string; student_ids: string[] }): Promise<StudentEnrollmentItem[]> =>
  apiFetch<StudentEnrollmentItem[]>('/admin/academic/enrollments/bulk', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const getAdminTeacherAssignments = (filters?: {
  offering_id?: string
  teacher_id?: string
  college_id?: string
}): Promise<TeacherAssignmentItem[]> => {
  const query = new URLSearchParams()
  if (filters) {
    Object.entries(filters).forEach(([k, v]) => {
      if (v) query.append(k, v)
    })
  }
  const qs = query.toString()
  return apiFetch<TeacherAssignmentItem[]>(`/admin/academic/teacher-assignments${qs ? `?${qs}` : ''}`)
}

export const createAdminTeacherAssignment = (data: {
  teacher_id: string
  offering_id: string
  role_description?: string
}): Promise<TeacherAssignmentItem> =>
  apiFetch<TeacherAssignmentItem>('/admin/academic/teacher-assignments', {
    method: 'POST',
    body: JSON.stringify(data),
  })

export const initializeAdminAcademicDefaults = (collegeId?: string): Promise<{ status: string; message: string; summary: any }> =>
  apiFetch<{ status: string; message: string; summary: any }>(
    `/admin/academic/initialize-defaults${collegeId ? `?college_id=${collegeId}` : ''}`,
    {
      method: 'POST',
    },
  )













