/**
 * src/services/evalStore.ts
 * --------------------------
 * Phase 28.1 — Shared evaluation store backed by sessionStorage.
 *
 * SINGLE SOURCE OF TRUTH for the `edu_vision_evaluations` key used by:
 *   - TestResultsPage  (writes after each evaluate API call)
 *   - StudentDashboardPage (reads to feed performance/readiness/recommendations APIs)
 *
 * Security notes:
 *   - sessionStorage is tab/session-scoped; data is never sent to a server
 *     directly — only passed as the `evaluations` body field on POST calls.
 *   - Each entry is tied to the authenticated browser session, not persisted
 *     to a database, so data isolation between users is guaranteed by the
 *     session lifetime.
 *   - Malformed or oversized data is silently dropped to avoid storage abuse.
 *
 * Evaluation shape (matches MockEvaluateResponse from backend schemas.py):
 * {
 *   question:          string
 *   maximum_marks:     number   (1–10)
 *   estimated_marks:   number
 *   score_percentage:  number   (0–100)
 *   evaluation:        Record<string, unknown>
 *   feedback:          Record<string, unknown>
 *   // optional envelope added by full-exam flow:
 *   _source?:          'single' | 'full'
 *   _stored_at?:       string   (ISO timestamp)
 * }
 */

export const EVALS_KEY = 'edu_vision_evaluations'

/** Maximum evaluations retained per session (prevents unbounded growth). */
const MAX_EVALS = 100

/** Minimum required fields that make an evaluation useful to the backend. */
const REQUIRED_KEYS: ReadonlyArray<string> = [
  'question',
  'maximum_marks',
  'estimated_marks',
  'score_percentage',
  'evaluation',
  'feedback',
]

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface StoredEvaluation {
  question: string
  maximum_marks: number
  estimated_marks: number
  score_percentage: number
  evaluation: Record<string, unknown>
  feedback: Record<string, unknown>
  /** Internal tag — not sent to backend, stripped before API calls */
  _source?: 'single' | 'full'
  _stored_at?: string
}

// ---------------------------------------------------------------------------
// Read
// ---------------------------------------------------------------------------

/**
 * Load all evaluations from sessionStorage.
 * Returns an empty array on any parse failure — never throws.
 */
export function loadEvaluations(): StoredEvaluation[] {
  try {
    const raw = sessionStorage.getItem(EVALS_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    // Filter out any entries missing required keys
    return parsed.filter(isValidEvaluation)
  } catch {
    return []
  }
}

/**
 * Return evaluations stripped of internal `_source` and `_stored_at` fields,
 * ready to pass as the `evaluations` body field to the backend.
 */
export function loadEvaluationsForApi(): Record<string, unknown>[] {
  return loadEvaluations().map(({ _source: _s, _stored_at: _a, ...rest }) => rest)
}

// ---------------------------------------------------------------------------
// Write
// ---------------------------------------------------------------------------

/**
 * Append a single evaluation result (from POST /rag/mock-exam/evaluate) to
 * the store.  Silently skips if the object is malformed or storage is full.
 */
export function appendEvaluation(
  raw: unknown,
  source: 'single' | 'full' = 'single',
): void {
  if (!isValidEvaluation(raw)) return
  try {
    const existing = loadEvaluations()
    if (existing.length >= MAX_EVALS) return   // prevent unbounded growth
    const entry: StoredEvaluation = {
      ...(raw as StoredEvaluation),
      _source: source,
      _stored_at: new Date().toISOString(),
    }
    sessionStorage.setItem(EVALS_KEY, JSON.stringify([...existing, entry]))
  } catch {
    // QuotaExceededError or similar — silently ignore
  }
}

/**
 * Append multiple evaluation results at once (from full-exam evaluate).
 * Each element of `list` must be a valid individual evaluation object.
 */
export function appendEvaluations(
  list: unknown[],
  source: 'single' | 'full' = 'full',
): void {
  const valid = list.filter(isValidEvaluation)
  if (valid.length === 0) return
  try {
    const existing = loadEvaluations()
    const capacity = MAX_EVALS - existing.length
    if (capacity <= 0) return
    const toAdd: StoredEvaluation[] = valid.slice(0, capacity).map(item => ({
      ...(item as StoredEvaluation),
      _source: source,
      _stored_at: new Date().toISOString(),
    }))
    sessionStorage.setItem(EVALS_KEY, JSON.stringify([...existing, ...toAdd]))
  } catch {
    // Silently ignore storage errors
  }
}

/**
 * Clear all stored evaluations.
 * Call on logout or when the student explicitly resets their session.
 */
export function clearEvaluations(): void {
  try {
    sessionStorage.removeItem(EVALS_KEY)
  } catch {
    // no-op
  }
}

// ---------------------------------------------------------------------------
// Validation guard
// ---------------------------------------------------------------------------

function isValidEvaluation(v: unknown): v is StoredEvaluation {
  if (!v || typeof v !== 'object') return false
  const obj = v as Record<string, unknown>
  return REQUIRED_KEYS.every(k => k in obj)
}
