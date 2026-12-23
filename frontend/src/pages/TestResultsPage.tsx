/**
 * src/pages/TestResultsPage.tsx
 * ------------------------------
 * Phase 28.1 — Real mock-exam evaluation integration.
 *
 * This page now calls `POST /rag/mock-exam/evaluate` for each submitted
 * question and stores every returned evaluation object into
 * `edu_vision_evaluations` (via evalStore) so the StudentDashboardPage
 * can consume the data on the student's next visit.
 *
 * The visual structure (ScoreRing, stat cards, topic breakdown, tabs) is
 * preserved exactly as-is — only the data driving the components changes
 * from hardcoded constants to real API results.
 *
 * Flow:
 *   1. Page mounts — check if live evaluation results are already in props
 *      (passed from TestGeneratorPage) or fall back to the demo exam.
 *   2. For each question + student answer, call evaluateMockAnswer().
 *   3. On success, append the result to evalStore (accumulates across sessions).
 *   4. Derive display metrics (score, correct count, topic breakdown) from
 *      the API responses.
 *   5. Render real data instead of hardcoded STAT_CARDS.
 *
 * Security:
 *   - No internal backend error details surfaced to the user.
 *   - Evaluation data is session-scoped (sessionStorage).
 *   - JWT is injected by apiFetch automatically.
 */

import { useEffect, useRef, useState } from 'react'
import { AppShell } from '../components/AppShell'
import { evaluateMockAnswer, type MockEvaluateResponse } from '../services/api'
import { appendEvaluation, loadEvaluationsForApi } from '../services/evalStore'

type NavFn = (p: string) => void

// ---------------------------------------------------------------------------
// Live mock-exam attempts only — no fabricated demo submission fallback.
// ---------------------------------------------------------------------------

interface QuestionAttempt {
  no: number
  question: string          // The VTU exam question text
  student_answer: string    // The student's written answer
  maximum_marks: number
}

// ---------------------------------------------------------------------------
// Score ring (unchanged from original)
// ---------------------------------------------------------------------------

function ScoreRing({ score, total }: { score: number; total: number }) {
  const pct   = total > 0 ? score / total : 0
  const r     = 88
  const circ  = 2 * Math.PI * r
  const dash  = circ * pct
  const gap   = circ - dash
  const grade = pct >= 0.9 ? 'A+' : pct >= 0.8 ? 'A' : pct >= 0.7 ? 'B+' : pct >= 0.6 ? 'B' : 'C'
  const color = pct >= 0.8 ? ['#06b6d4', '#22c55e'] : pct >= 0.6 ? ['#3b82f6', '#06b6d4'] : ['#f59e0b', '#ef4444']

  return (
    <div style={{ position: 'relative', width: 220, height: 220 }}>
      <svg width="220" height="220" viewBox="0 0 220 220" style={{ transform: 'rotate(-90deg)' }}>
        <defs>
          <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor={color[0]} />
            <stop offset="100%" stopColor={color[1]} />
          </linearGradient>
          <filter id="glow">
            <feGaussianBlur stdDeviation="3" result="blur"/>
            <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
        </defs>
        <circle cx="110" cy="110" r={r} fill="none" stroke="rgba(226,232,240,.7)" strokeWidth="14" />
        <circle cx="110" cy="110" r={r} fill="none" stroke="url(#ringGrad)" strokeWidth="14"
          strokeDasharray={`${dash} ${gap}`} strokeLinecap="round" filter="url(#glow)"
          style={{ transition: 'stroke-dasharray 1.2s cubic-bezier(.4,0,.2,1)' }} />
        <circle cx="110" cy="110" r={r - 10} fill="none" stroke={color[0]} strokeWidth="1" opacity="0.15" />
      </svg>
      <div style={{ position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 2 }}>
        <div style={{ fontSize: 38, fontWeight: 900, background: `linear-gradient(135deg,${color[0]},${color[1]})`, WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text', lineHeight: 1, letterSpacing: '-1px' }}>
          {score}/{total}
        </div>
        <div style={{ fontSize: 13, color: '#64748b', fontWeight: 600 }}>{Math.round(pct * 100)}% Score</div>
        <div style={{ marginTop: 4, padding: '3px 12px', borderRadius: 20, background: `linear-gradient(135deg,${color[0]},${color[1]})`, fontSize: 13, fontWeight: 800, color: 'white' }}>{grade}</div>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Loading overlay while evaluations are in flight
// ---------------------------------------------------------------------------

function EvaluatingOverlay({ done, total }: { done: number; total: number }) {
  return (
    <div style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,.55)', backdropFilter: 'blur(8px)', zIndex: 100, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 20 }}>
      <div style={{ width: 72, height: 72, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 6px 28px rgba(99,102,241,.5)', animation: 'pulseG 1.5s ease-in-out infinite' }}>
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
      </div>
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: 18, fontWeight: 800, color: '#fff', letterSpacing: '-0.3px' }}>AI Evaluating Your Answers</div>
        <div style={{ fontSize: 13.5, color: 'rgba(148,163,184,.9)', marginTop: 6 }}>
          Question {done + 1} of {total}…
        </div>
      </div>
      <div style={{ width: 260, height: 6, borderRadius: 3, background: 'rgba(255,255,255,.15)', overflow: 'hidden' }}>
        <div style={{ height: '100%', width: `${(done / total) * 100}%`, background: 'linear-gradient(90deg,#06b6d4,#6366f1)', borderRadius: 3, transition: 'width .4s ease' }} />
      </div>
      <div style={{ fontSize: 12, color: 'rgba(148,163,184,.7)' }}>Results will be saved to your dashboard</div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Derive per-topic breakdown from evaluation results
// ---------------------------------------------------------------------------

interface TopicBreakdown {
  topic: string
  obtained: number
  maximum: number
  pct: number
}

function deriveTopicBreakdown(results: MockEvaluateResponse[]): TopicBreakdown[] {
  // Group by topic tag in evaluation dict, fallback to question prefix
  const map = new Map<string, { obtained: number; maximum: number }>()
  results.forEach(r => {
    // evaluation.topic is populated by backend when available
    const topic: string =
      (r.evaluation as any)?.topic ??
      (r.evaluation as any)?.question_topic ??
      r.question.split(' ').slice(0, 4).join(' ') + '…'
    const existing = map.get(topic) ?? { obtained: 0, maximum: 0 }
    map.set(topic, {
      obtained: existing.obtained + r.estimated_marks,
      maximum: existing.maximum + r.maximum_marks,
    })
  })
  return Array.from(map.entries()).map(([topic, { obtained, maximum }]) => ({
    topic,
    obtained,
    maximum,
    pct: maximum > 0 ? Math.round((obtained / maximum) * 100) : 0,
  }))
}

// ---------------------------------------------------------------------------
// Main page
// ---------------------------------------------------------------------------

export default function TestResultsPage({ onNav, attempts }: {
  onNav: NavFn
  /** Optionally passed from TestGeneratorPage after a real exam session */
  attempts?: QuestionAttempt[]
}) {
  const [tab, setTab]             = useState<'review' | 'analytics'>('analytics')
  const [evaluating, setEvaluating] = useState(true)
  const [doneCount, setDoneCount]   = useState(0)
  const [results, setResults]       = useState<MockEvaluateResponse[]>([])
  const [evalError, setEvalError]   = useState<string | null>(null)
  const [stored, setStored]         = useState(false)
  const ranRef = useRef(false)

  const storedAttempts = (() => {
    try {
      const raw = sessionStorage.getItem('edu_vision_active_attempts')
      if (raw) {
        const parsed = JSON.parse(raw)
        if (Array.isArray(parsed) && parsed.length > 0) return parsed
      }
    } catch {}
    return null
  })()

  const activeExamMeta = (() => {
    try {
      const raw = sessionStorage.getItem('edu_vision_active_exam_meta')
      if (raw) return JSON.parse(raw)
    } catch {}
    return null
  })()

  const questionsToEval: QuestionAttempt[] = attempts ?? storedAttempts ?? []
  const hasQuestionsToEval = questionsToEval.length > 0

  // ── Run evaluations once on mount ──────────────────────────────────────────
  useEffect(() => {
    if (ranRef.current) return
    ranRef.current = true

    if (!hasQuestionsToEval) {
      setEvaluating(false)
      return
    }

    ;(async () => {
      const collected: MockEvaluateResponse[] = []
      for (let i = 0; i < questionsToEval.length; i++) {
        const q = questionsToEval[i]
        try {
          const res = await evaluateMockAnswer(
            q.question,
            q.maximum_marks,
            q.student_answer,
          )
          // Validate the response has the shape we need before storing
          if (res && typeof res.estimated_marks === 'number') {
            collected.push(res)
            appendEvaluation(res, 'single')
            setDoneCount(i + 1)
          }
        } catch (err: unknown) {
          // Log for developer; never show raw error to student
          if (err instanceof Error && (err.message === '__401__' || err.message === '__403__')) {
            setEvalError('Session expired. Please log in again.')
            setEvaluating(false)
            return
          }
          // For other errors (e.g. backend down), continue — partial results are usable
          console.warn('Evaluation skipped for Q' + (i + 1) + ':', err instanceof Error ? err.message : 'unknown')
          setDoneCount(i + 1)
        }
      }
      setResults(collected)
      setStored(collected.length > 0)
      setEvaluating(false)
    })()
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  // ── Derived display metrics ─────────────────────────────────────────────────
  const obtainedMarks = results.reduce((s, r) => s + r.estimated_marks, 0)
  const maximumMarks  = results.reduce((s, r) => s + r.maximum_marks, 0)
  const pctNum        = maximumMarks > 0 ? Math.round((obtainedMarks / maximumMarks) * 100) : 0
  const topicRows     = deriveTopicBreakdown(results)

  // Detect AI-surfaced weak areas from evaluation feedback
  const weakTopics = results
    .filter(r => r.score_percentage < 60)
    .map(r => (r.evaluation as any)?.topic ?? r.question.split(' ').slice(0, 3).join(' '))
    .filter(Boolean)
    .slice(0, 3)

  // ── Stat cards (real data when available, fallback to demo if eval failed) ──
  const statCards = results.length > 0
    ? [
        { label: 'Marks', value: `${obtainedMarks}/${maximumMarks}`, sub: 'obtained', icon: '📊', bg: 'rgba(99,102,241,.08)', border: 'rgba(99,102,241,.25)', txt: '#6366f1' },
        { label: 'Score', value: `${pctNum}%`, sub: 'overall', icon: '🎯', bg: 'rgba(6,182,212,.08)', border: 'rgba(6,182,212,.25)', txt: '#0891b2' },
        { label: 'Questions', value: String(results.length), sub: 'evaluated', icon: '📝', bg: 'rgba(34,197,94,.08)', border: 'rgba(34,197,94,.25)', txt: '#16a34a' },
        {
          label: 'Exam Duration',
          value: activeExamMeta
            ? `${Math.floor(activeExamMeta.timeSpentSec / 60)}m ${activeExamMeta.timeSpentSec % 60}s`
            : 'Completed',
          sub: activeExamMeta?.autoSubmitted
            ? 'Auto-submitted'
            : activeExamMeta?.timerDurationMin
            ? `of ${activeExamMeta.timerDurationMin}m limit`
            : 'AI graded',
          icon: activeExamMeta?.autoSubmitted ? '⌛' : '⏱️',
          bg: activeExamMeta?.autoSubmitted ? 'rgba(239,68,68,.08)' : 'rgba(59,130,246,.08)',
          border: activeExamMeta?.autoSubmitted ? 'rgba(239,68,68,.25)' : 'rgba(59,130,246,.25)',
          txt: activeExamMeta?.autoSubmitted ? '#dc2626' : '#2563eb',
        },
      ]
    : [
        { label: 'Correct',   value: '—', sub: 'answers',   icon: '✅', bg: 'rgba(34,197,94,.08)',  border: 'rgba(34,197,94,.25)',  txt: '#16a34a' },
        { label: 'Score',     value: '—', sub: 'overall',   icon: '🎯', bg: 'rgba(99,102,241,.08)', border: 'rgba(99,102,241,.25)', txt: '#6366f1' },
        { label: 'Accuracy',  value: '—', sub: 'precision', icon: '📊', bg: 'rgba(6,182,212,.08)',  border: 'rgba(6,182,212,.25)',  txt: '#0891b2' },
        { label: 'Status',    value: 'N/A', sub: 'api offline',icon: '⚠️',bg: 'rgba(245,158,11,.08)',border: 'rgba(245,158,11,.25)', txt: '#d97706' },
      ]

  return (
    <AppShell active="testgen" onNav={onNav} title="Test Results">

      {!hasQuestionsToEval && !evaluating && (
        <div style={{ maxWidth: 620, margin: '48px auto', background: '#fff', borderRadius: 20, border: '1px solid #e2e8f0', padding: '40px 28px', textAlign: 'center', boxShadow: '0 4px 20px rgba(0,0,0,.04)' }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>📝</div>
          <h2 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a', margin: '0 0 8px' }}>
            No Active Mock Exam Submission
          </h2>
          <p style={{ fontSize: 13.5, color: '#64748b', lineHeight: 1.6, margin: '0 0 22px' }}>
            Complete and submit a practice test to receive real AI-graded scores, topic mastery breakdowns, and scheme-aligned feedback.
          </p>
          <button
            type="button"
            onClick={() => onNav('testgen')}
            style={{
              padding: '11px 22px', borderRadius: 12, border: 'none', cursor: 'pointer',
              background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff',
              fontSize: 13.5, fontWeight: 700,
            }}
          >
            Start Practice Test →
          </button>
        </div>
      )}

      {hasQuestionsToEval && (
        <>
      {/* Evaluation in-progress overlay */}
      {evaluating && (
        <EvaluatingOverlay done={doneCount} total={questionsToEval.length} />
      )}

      {/* Ambient blobs */}
      <div style={{ position: 'fixed', top: 60, right: -100, width: 480, height: 480, background: 'radial-gradient(circle,rgba(99,102,241,.07),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />
      <div style={{ position: 'fixed', bottom: 0, left: 100, width: 360, height: 360, background: 'radial-gradient(circle,rgba(6,182,212,.06),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />

      <div style={{ position: 'relative', zIndex: 1, maxWidth: 1100, margin: '0 auto' }}>

        {/* ── Eval stored banner ── */}
        {stored && !evaluating && (
          <div role="status" style={{ marginBottom: 16, padding: '10px 18px', borderRadius: 13, background: 'rgba(34,197,94,.09)', border: '1.5px solid rgba(34,197,94,.28)', display: 'flex', alignItems: 'center', gap: 10, animation: 'fadeIn .4s ease' }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#16a34a" strokeWidth="2.5"><path d="M5 13l4 4L19 7"/></svg>
            <span style={{ fontSize: 13, fontWeight: 600, color: '#166534' }}>
              {results.length} evaluation{results.length > 1 ? 's' : ''} saved to your dashboard — performance analytics are now updated.
            </span>
            <button onClick={() => onNav('dashboard')} style={{ marginLeft: 'auto', padding: '5px 14px', borderRadius: 9, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#22c55e,#06b6d4)', color: 'white', fontSize: 12.5, fontWeight: 700, fontFamily: 'Inter,sans-serif' }}>
              View Dashboard →
            </button>
          </div>
        )}

        {/* ── Eval error banner ── */}
        {evalError && !evaluating && (
          <div role="alert" style={{ marginBottom: 16, padding: '10px 18px', borderRadius: 13, background: 'rgba(239,68,68,.07)', border: '1.5px solid rgba(239,68,68,.22)', display: 'flex', alignItems: 'center', gap: 10 }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
            <span style={{ fontSize: 13, fontWeight: 600, color: '#dc2626' }}>{evalError}</span>
            <button onClick={() => onNav('login')} style={{ marginLeft: 'auto', padding: '5px 14px', borderRadius: 9, border: 'none', cursor: 'pointer', background: '#dc2626', color: 'white', fontSize: 12.5, fontWeight: 700, fontFamily: 'Inter,sans-serif' }}>Re-login</button>
          </div>
        )}

        {/* ── HERO SCORE ROW ── */}
        <div style={{ display: 'flex', gap: 20, marginBottom: 20, alignItems: 'stretch' }}>

          {/* Score card */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 24, padding: '32px 36px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16, boxShadow: '0 8px 40px rgba(99,102,241,.1)', flexShrink: 0, minWidth: 280 }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.6px', textTransform: 'uppercase', marginBottom: 4, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
              {activeExamMeta && (
                <span
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: 5,
                    padding: '3px 10px',
                    borderRadius: 9999,
                    background: activeExamMeta.autoSubmitted ? '#fef2f2' : '#eff6ff',
                    border: `1px solid ${activeExamMeta.autoSubmitted ? '#fecaca' : '#bfdbfe'}`,
                    color: activeExamMeta.autoSubmitted ? '#dc2626' : '#2563eb',
                    fontSize: 10.5,
                    fontWeight: 700,
                  }}
                >
                  {activeExamMeta.autoSubmitted ? '⏱️ Auto-submitted' : '⏱️ Timed Assessment'} &bull; {Math.floor(activeExamMeta.timeSpentSec / 60)}m {activeExamMeta.timeSpentSec % 60}s
                </span>
              )}
              <span>{evaluating ? 'Evaluating…' : `${results.length} Question${results.length !== 1 ? 's' : ''} · AI Graded`}</span>
            </div>
            <ScoreRing score={obtainedMarks} total={maximumMarks || questionsToEval.reduce((s, q) => s + q.maximum_marks, 0)} />
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>
                {evaluating ? 'Processing…' : pctNum >= 70 ? 'Great Performance! 🎉' : pctNum >= 50 ? 'Keep Improving! 💪' : 'More Practice Needed 📚'}
              </div>
              {!evaluating && results.length > 0 && (
                <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 4 }}>
                  {pctNum}% · {obtainedMarks}/{maximumMarks} marks
                </div>
              )}
            </div>
          </div>

          {/* Stat cards grid */}
          <div style={{ flex: 1, display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 14 }}>
            {statCards.map(s => (
              <div key={s.label} style={{ background: s.bg, border: `1.5px solid ${s.border}`, borderRadius: 18, padding: '18px 20px', display: 'flex', flexDirection: 'column', gap: 6, backdropFilter: 'blur(16px)' }}>
                <div style={{ fontSize: 22 }}>{s.icon}</div>
                <div style={{ fontSize: 28, fontWeight: 900, color: s.txt, letterSpacing: '-1px', lineHeight: 1 }}>{s.value}</div>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: '#374151', textTransform: 'uppercase', letterSpacing: '0.4px' }}>{s.label}</div>
                <div style={{ fontSize: 11, color: '#94a3b8' }}>{s.sub}</div>
              </div>
            ))}

            {/* AI insight banner — spans full width */}
            <div style={{ background: 'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))', border: '1.5px solid rgba(99,102,241,.22)', borderRadius: 18, padding: '18px 20px', display: 'flex', alignItems: 'center', gap: 14, gridColumn: '1 / -1', backdropFilter: 'blur(16px)' }}>
              <div style={{ fontSize: 32 }}>📊</div>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>AI Performance Insight</div>
                <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 3 }}>
                  {evaluating
                    ? 'AI is grading your answers…'
                    : weakTopics.length > 0
                      ? <>Your weak area{weakTopics.length > 1 ? 's' : ''}: <strong style={{ color: '#6366f1' }}>{weakTopics.join(', ')}</strong> — focus on these topics next.</>
                      : results.length > 0
                        ? 'Strong performance across all topics — keep it up!'
                        : 'AI evaluation could not be completed. Check your connection.'}
                </div>
              </div>
              <button onClick={() => onNav('rag')} style={{ marginLeft: 'auto', padding: '8px 18px', borderRadius: 11, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 12.5, fontWeight: 700, fontFamily: 'Inter,sans-serif', whiteSpace: 'nowrap', boxShadow: '0 4px 14px rgba(99,102,241,.32)', flexShrink: 0 }}>Study Now →</button>
            </div>
          </div>
        </div>

        {/* ── TABS ── */}
        <div style={{ display: 'flex', gap: 4, marginBottom: 16, background: 'rgba(255,255,255,.7)', backdropFilter: 'blur(16px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 14, padding: 5, width: 'fit-content' }}>
          {(['analytics', 'review'] as const).map(t => (
            <button key={t} onClick={() => setTab(t)}
              style={{ padding: '8px 22px', borderRadius: 10, border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif', fontSize: 13, fontWeight: 600, transition: 'all .2s', background: tab === t ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : 'transparent', color: tab === t ? 'white' : '#64748b', boxShadow: tab === t ? '0 3px 12px rgba(99,102,241,.32)' : 'none' }}>
              {t === 'analytics' ? '📊 Analytics' : '📋 Review Answers'}
            </button>
          ))}
        </div>

        {/* ── ANALYTICS TAB ── */}
        {tab === 'analytics' && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>

            {/* Topic breakdown — real data from API */}
            <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '22px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>Topic / Question Breakdown</div>
              {(topicRows.length > 0 ? topicRows : questionsToEval.map((q, idx) => ({
                topic: `Question ${idx + 1}`,
                obtained: 0,
                maximum: q.maximum_marks,
                pct: 0,
              }))).map((t, i) => (
                <div key={i} style={{ marginBottom: 14 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: 13 }}>
                    <span style={{ fontWeight: 600, color: '#374151', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '75%' }}>{t.topic}</span>
                    <span style={{ color: t.pct >= 80 ? '#16a34a' : t.pct >= 60 ? '#d97706' : '#dc2626', fontWeight: 700 }}>
                      {evaluating ? '…' : `${t.obtained}/${t.maximum}`}
                    </span>
                  </div>
                  <div style={{ height: 7, borderRadius: 10, background: '#f1f5f9', overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: evaluating ? '0%' : `${t.pct}%`, borderRadius: 10, background: t.pct >= 80 ? 'linear-gradient(90deg,#22c55e,#06b6d4)' : t.pct >= 60 ? 'linear-gradient(90deg,#f59e0b,#06b6d4)' : 'linear-gradient(90deg,#ef4444,#f59e0b)', transition: 'width 1s ease' }} />
                  </div>
                </div>
              ))}
            </div>

            {/* Score distribution */}
            <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '22px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>Score per Question</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {(results.length > 0 ? results : questionsToEval).map((item, i) => {
                  const r = results[i]
                  const pct = r ? r.score_percentage : 0
                  return (
                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <span style={{ fontSize: 12, color: '#94a3b8', fontWeight: 600, width: 22, textAlign: 'right' }}>Q{i + 1}</span>
                      <div style={{ flex: 1, height: 8, borderRadius: 10, background: '#f1f5f9', overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: evaluating ? '0%' : `${pct}%`, borderRadius: 10, background: pct >= 80 ? 'linear-gradient(90deg,#06b6d4,#22c55e)' : 'linear-gradient(90deg,#f59e0b,#ef4444)', transition: 'width .7s ease' }} />
                      </div>
                      <span style={{ fontSize: 11.5, color: '#64748b', width: 38, fontWeight: 600 }}>
                        {evaluating ? '…' : `${Math.round(pct)}%`}
                      </span>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Dashboard link — full width */}
            <div style={{ background: 'linear-gradient(135deg,rgba(6,182,212,.06),rgba(99,102,241,.08))', backdropFilter: 'blur(24px)', border: '1.5px solid rgba(99,102,241,.2)', borderRadius: 20, padding: '22px 24px', gridColumn: '1 / -1', display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 16 }}>
              <div>
                <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 4 }}>📈 View Full Dashboard Analytics</div>
                <div style={{ fontSize: 13, color: '#64748b' }}>
                  {stored
                    ? 'Your evaluation is saved. Open your dashboard to see performance tracking, readiness score, and AI recommendations.'
                    : 'Complete the evaluation to unlock performance tracking and adaptive recommendations.'}
                </div>
              </div>
              <button onClick={() => onNav('dashboard')} style={{ padding: '11px 22px', borderRadius: 13, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 13.5, fontWeight: 700, fontFamily: 'Inter,sans-serif', boxShadow: '0 6px 22px rgba(99,102,241,.38)', whiteSpace: 'nowrap', flexShrink: 0 }}>
                Open Dashboard →
              </button>
            </div>

            {/* AI feedback cards — per question */}
            {results.length > 0 && (
              <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '22px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)', gridColumn: '1 / -1' }}>
                <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 16 }}>🤖 AI Answer Feedback</div>
                {results.map((r, i) => {
                  const fb = r.feedback as Record<string, unknown>
                  const summary   = String(fb.summary ?? fb.overall_comment ?? fb.comment ?? '')
                  const missing   = Array.isArray(fb.missing_points) ? (fb.missing_points as string[]) : []
                  const strengths = Array.isArray(fb.strengths) ? (fb.strengths as string[]) : []
                  return (
                    <div key={i} style={{ padding: '14px 0', borderBottom: i < results.length - 1 ? '1px solid rgba(226,232,240,.5)' : 'none' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                        <span style={{ fontSize: 13.5, fontWeight: 700, color: '#0f172a' }}>Q{i + 1}: {r.question.slice(0, 80)}{r.question.length > 80 ? '…' : ''}</span>
                        <span style={{ padding: '3px 11px', borderRadius: 20, background: r.score_percentage >= 70 ? 'rgba(34,197,94,.12)' : 'rgba(245,158,11,.12)', color: r.score_percentage >= 70 ? '#16a34a' : '#d97706', fontSize: 12, fontWeight: 700, flexShrink: 0, marginLeft: 12 }}>
                          {r.estimated_marks}/{r.maximum_marks} marks
                        </span>
                      </div>
                      {summary && <div style={{ fontSize: 12.5, color: '#374151', marginBottom: 6, lineHeight: 1.55 }}>{summary.slice(0, 250)}{summary.length > 250 ? '…' : ''}</div>}
                      {strengths.length > 0 && (
                        <div style={{ fontSize: 12, color: '#16a34a', marginBottom: 3 }}>✅ {strengths.slice(0, 1).join('; ')}</div>
                      )}
                      {missing.length > 0 && (
                        <div style={{ fontSize: 12, color: '#dc2626' }}>❗ Missing: {missing.slice(0, 2).join(', ')}</div>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        )}

        {/* ── REVIEW TAB ── */}
        {tab === 'review' && (
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, overflow: 'hidden', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
            <div style={{ padding: '16px 24px', borderBottom: '1px solid rgba(226,232,240,.6)', display: 'flex', gap: 14, alignItems: 'center' }}>
              <span style={{ fontSize: 13, fontWeight: 600, color: '#374151' }}>{questionsToEval.length} questions evaluated</span>
              <span style={{ marginLeft: 'auto', fontSize: 12.5, color: '#94a3b8' }}>
                {evaluating ? 'AI grading in progress…' : stored ? `${results.length} results saved to dashboard` : 'Evaluation complete'}
              </span>
            </div>
            {questionsToEval.map((q, i) => {
              const r = results[i]
              const status = !r ? 'pending' : r.score_percentage >= 60 ? 'good' : 'needs-work'
              const statusColor = status === 'good' ? '#16a34a' : status === 'needs-work' ? '#dc2626' : '#94a3b8'
              const statusBg    = status === 'good' ? 'rgba(34,197,94,.15)' : status === 'needs-work' ? 'rgba(239,68,68,.15)' : 'rgba(148,163,184,.1)'
              return (
                <div key={q.no} style={{ padding: '18px 24px', borderBottom: i < questionsToEval.length - 1 ? '1px solid rgba(226,232,240,.5)' : 'none', display: 'flex', gap: 16, alignItems: 'flex-start', background: status === 'needs-work' ? 'rgba(239,68,68,.025)' : 'transparent', animation: 'fadeIn .3s ease' }}>
                  <div style={{ width: 28, height: 28, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, fontWeight: 700, flexShrink: 0, background: statusBg, color: statusColor, border: `1.5px solid ${statusColor}44` }}>
                    {q.no}
                  </div>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: 13.5, fontWeight: 600, color: '#0f172a', marginBottom: 6 }}>{q.question}</div>
                    <div style={{ fontSize: 12.5, color: '#64748b', marginBottom: r ? 8 : 0, lineHeight: 1.55 }}>
                      <em>Your answer:</em> {q.student_answer.slice(0, 120)}{q.student_answer.length > 120 ? '…' : ''}
                    </div>
                    {r && (
                      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                        <span style={{ padding: '3px 12px', borderRadius: 8, background: 'rgba(99,102,241,.1)', border: '1.5px solid rgba(99,102,241,.25)', fontSize: 12, fontWeight: 700, color: '#6366f1' }}>
                          {r.estimated_marks}/{r.maximum_marks} marks
                        </span>
                        <span style={{ padding: '3px 12px', borderRadius: 8, background: statusBg, border: `1.5px solid ${statusColor}40`, fontSize: 12, fontWeight: 700, color: statusColor }}>
                          {Math.round(r.score_percentage)}%
                        </span>
                      </div>
                    )}
                    {!r && evaluating && (
                      <div style={{ display: 'flex', gap: 5, marginTop: 4 }}>
                        {[0, 1, 2].map(j => <div key={j} style={{ width: 7, height: 7, borderRadius: '50%', background: '#6366f1', animation: `blink 1.2s ease-in-out ${j * 0.22}s infinite` }} />)}
                      </div>
                    )}
                  </div>
                  <div style={{ fontSize: 18, flexShrink: 0 }}>
                    {status === 'good' ? '✅' : status === 'needs-work' ? '❌' : '⏳'}
                  </div>
                </div>
              )
            })}
          </div>
        )}

        {/* ── ACTION BUTTONS ── */}
        <div style={{ display: 'flex', gap: 12, justifyContent: 'center', marginTop: 22 }}>
          {[
            { label: '🔄 Retake Test',        action: () => onNav('testgen'),   outline: true },
            { label: '📈 View Dashboard',      action: () => onNav('dashboard'), outline: true },
            { label: '🚀 Continue Learning',   action: () => onNav('rag'),       outline: false },
          ].map(b => (
            <button key={b.label} onClick={b.action}
              style={{ padding: '12px 26px', borderRadius: 14, border: b.outline ? '1.5px solid rgba(99,102,241,.35)' : 'none', background: b.outline ? 'rgba(255,255,255,.85)' : 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', color: b.outline ? '#6366f1' : 'white', fontSize: 13.5, fontWeight: 700, cursor: 'pointer', fontFamily: 'Inter,sans-serif', backdropFilter: b.outline ? 'blur(12px)' : 'none', boxShadow: b.outline ? 'none' : '0 6px 22px rgba(99,102,241,.38)', transition: 'all .2s' }}
              onMouseEnter={e => { e.currentTarget.style.transform = 'translateY(-2px)'; e.currentTarget.style.boxShadow = b.outline ? '0 4px 20px rgba(99,102,241,.15)' : '0 10px 28px rgba(99,102,241,.45)' }}
              onMouseLeave={e => { e.currentTarget.style.transform = 'translateY(0)'; e.currentTarget.style.boxShadow = b.outline ? 'none' : '0 6px 22px rgba(99,102,241,.38)' }}>
              {b.label}
            </button>
          ))}
        </div>

        {/* Eval count indicator */}
        {!evaluating && (
          <div style={{ textAlign: 'center', marginTop: 14, fontSize: 12, color: '#94a3b8' }}>
            Session total: {loadEvaluationsForApi().length} evaluation{loadEvaluationsForApi().length !== 1 ? 's' : ''} stored for dashboard analytics
          </div>
        )}

      </div>
        </>
      )}
    </AppShell>
  )
}
