/**
 * src/pages/StudentDashboardPage.tsx
 * -----------------------------------
 * Phase 28 — Student Dashboard with live API integration.
 *
 * All data sections call real backend endpoints (Phases 19–27).
 * Nothing is fabricated. Each section has loading / empty / error states.
 *
 * APIs used:
 *  GET  /auth/me                        → welcome hero (via AuthContext)
 *  POST /rag/performance/track          → PerformanceSection
 *  POST /rag/adaptive/recommendations   → RecommendationsSection
 *  POST /rag/exam/readiness             → ReadinessSection
 *  POST /rag/exam/final-revision        → RevisionSection
 *  GET  /documents                      → DocumentsSection
 *
 * Evaluations (past mock exam results) are kept in sessionStorage so they
 * survive page reloads within the same session without requiring server-side
 * storage. An empty evaluations list will surface meaningful empty states.
 */

import { useCallback, useEffect, useState } from 'react'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import { loadEvaluationsForApi } from '../services/evalStore'
import {
  trackPerformance,
  getAdaptiveRecommendations,
  getExamReadiness,
  getFinalRevision,
  listDocuments,
  type PerformanceSummary,
  type AdaptiveRecommendations,
  type ExamReadiness,
  type FinalRevision,
  type DocumentList,
} from '../services/api'

type NavFn = (p: string) => void

// ---------------------------------------------------------------------------
// Async state helper
// ---------------------------------------------------------------------------

type AsyncState<T> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error'; message: string }

// ---------------------------------------------------------------------------
// Design primitives (matching existing project style)
// ---------------------------------------------------------------------------

function GCard({ children, style: s }: { children: React.ReactNode; style?: React.CSSProperties }) {
  return (
    <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, boxShadow: '0 4px 24px rgba(99,102,241,.07)', ...s }}>
      {children}
    </div>
  )
}

function CardTitle({ children, emoji }: { children: React.ReactNode; emoji?: string }) {
  return (
    <div style={{ fontSize: 13, fontWeight: 700, color: '#64748b', letterSpacing: '.3px', textTransform: 'uppercase', marginBottom: 14, display: 'flex', alignItems: 'center', gap: 6 }}>
      {emoji && <span>{emoji}</span>}
      {children}
    </div>
  )
}

/** Shimmer skeleton line */
function Skeleton({ w = '100%', h = 16, r = 8 }: { w?: string | number; h?: number; r?: number }) {
  return (
    <div style={{ width: w, height: h, borderRadius: r, background: 'linear-gradient(90deg,#f1f5f9 25%,#e2e8f0 50%,#f1f5f9 75%)', backgroundSize: '200% 100%', animation: 'gradShift 1.5s ease infinite' }} />
  )
}

/** Skeleton block with multiple lines */
function SkeletonCard() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <Skeleton w="60%" h={14} />
      <Skeleton w="100%" h={10} />
      <Skeleton w="80%" h={10} />
      <Skeleton w="90%" h={10} />
    </div>
  )
}

/** Empty state with an icon and optional CTA */
function EmptyState({ icon, title, subtitle, cta, onCta }: { icon: string; title: string; subtitle?: string; cta?: string; onCta?: () => void }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10, padding: '20px 0' }}>
      <div style={{ fontSize: 32 }}>{icon}</div>
      <div style={{ fontSize: 13.5, fontWeight: 700, color: '#374151', textAlign: 'center' }}>{title}</div>
      {subtitle && <div style={{ fontSize: 12, color: '#94a3b8', textAlign: 'center', lineHeight: 1.5 }}>{subtitle}</div>}
      {cta && onCta && (
        <button onClick={onCta} style={{ marginTop: 6, padding: '8px 18px', borderRadius: 11, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 12.5, fontWeight: 600, fontFamily: 'Inter,sans-serif' }}>{cta}</button>
      )}
    </div>
  )
}

/** Error state with retry */
function ErrorState({ onRetry }: { onRetry: () => void }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10, padding: '20px 0' }}>
      <div style={{ fontSize: 28 }}>⚠️</div>
      <div style={{ fontSize: 13, fontWeight: 600, color: '#dc2626' }}>Could not load data</div>
      <button onClick={onRetry} style={{ padding: '7px 16px', borderRadius: 10, border: '1.5px solid rgba(99,102,241,.3)', background: 'rgba(99,102,241,.06)', color: '#6366f1', fontSize: 12.5, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter,sans-serif' }}>Retry</button>
    </div>
  )
}

/** Progress bar */
function Bar({ pct, color }: { pct: number; color: string }) {
  const clamped = Math.max(0, Math.min(100, pct))
  return (
    <div style={{ height: 7, borderRadius: 4, background: '#f1f5f9', overflow: 'hidden' }}>
      <div style={{ height: '100%', width: `${clamped}%`, background: color, borderRadius: 4, transition: 'width .6s ease' }} />
    </div>
  )
}

/** Radial score ring SVG */
function ScoreRing({ score, label, color1 = '#06b6d4', color2 = '#6366f1' }: { score: number; label: string; color1?: string; color2?: string }) {
  const R = 52, C = 2 * Math.PI * R
  const dash = (score / 100) * C
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}>
      <svg width="130" height="130" viewBox="0 0 130 130">
        <defs>
          <linearGradient id={`rg_${label}`} x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor={color1} />
            <stop offset="100%" stopColor={color2} />
          </linearGradient>
        </defs>
        <circle cx="65" cy="65" r={R} fill="none" stroke="rgba(226,232,240,.6)" strokeWidth="14" />
        <circle cx="65" cy="65" r={R} fill="none" stroke={`url(#rg_${label})`} strokeWidth="14"
          strokeDasharray={`${dash} ${C - dash}`} strokeDashoffset={C / 4}
          strokeLinecap="round" transform="rotate(-90 65 65)" style={{ transition: 'stroke-dasharray .7s ease' }} />
        <text x="65" y="61" textAnchor="middle" fontSize="20" fontWeight="800" fill="#0f172a" fontFamily="Inter">{score}%</text>
        <text x="65" y="77" textAnchor="middle" fontSize="10" fill="#64748b" fontFamily="Inter">{label}</text>
      </svg>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Welcome Hero
// ---------------------------------------------------------------------------

function WelcomeHero({ onNav, docCount }: { onNav: NavFn; docCount: number }) {
  const { user } = useAuth()
  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good Morning 🌤️' : hour < 17 ? 'Good Afternoon ☀️' : 'Good Evening 🌙'
  const firstName = user?.full_name?.split(' ')[0] ?? 'Student'

  return (
    <GCard style={{ gridColumn: 'span 8', padding: '22px 26px', background: 'linear-gradient(135deg,#0f172a 0%,#1e1b4b 55%,#0c4a6e 100%)', position: 'relative', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', top: -40, right: -40, width: 200, height: 200, background: 'radial-gradient(circle,rgba(99,102,241,.3),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', bottom: -30, left: '40%', width: 160, height: 160, background: 'radial-gradient(circle,rgba(6,182,212,.2),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
      <div style={{ position: 'relative', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          {/* College and Academic affiliation banner */}
          {(user?.college_name || user?.college_code) && (
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '3px 10px', borderRadius: 20, background: 'rgba(6,182,212,.15)', border: '1px solid rgba(6,182,212,.3)', color: '#38bdf8', fontSize: 11, fontWeight: 600, marginBottom: 8 }}>
              <span>🏛️</span>
              <span>{user.college_name || user.college_code}</span>
              {user.branch && <span>• {user.branch}</span>}
              {user.semester && <span>• Sem {user.semester}</span>}
            </div>
          )}
          <p style={{ fontSize: 13, color: 'rgba(148,163,184,.8)', marginBottom: 4 }}>{greeting}</p>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: 10, marginBottom: 6 }}>
            <h2 style={{ fontSize: 22, fontWeight: 800, color: '#fff', letterSpacing: '-0.4px', margin: 0 }}>{firstName}!</h2>
            {user?.usn && (
              <span style={{ fontSize: 12, fontWeight: 600, color: '#34d399', background: 'rgba(52,211,153,.12)', border: '1px solid rgba(52,211,153,.25)', padding: '2px 8px', borderRadius: 8, letterSpacing: '.5px' }}>
                USN: {user.usn}
              </span>
            )}
          </div>
          <p style={{ fontSize: 13.5, color: 'rgba(148,163,184,.85)', marginBottom: 16, lineHeight: 1.6, maxWidth: 340 }}>
            Your AI-powered study hub is ready. {docCount > 0
              ? <><strong style={{ color: '#06b6d4' }}>{docCount} document{docCount > 1 ? 's' : ''}</strong> loaded for RAG queries.</>
              : <>Upload study material to unlock AI insights.</>}
          </p>
          <div style={{ display: 'flex', gap: 10 }}>
            <button onClick={() => onNav('chatbot')} style={{ padding: '9px 18px', borderRadius: 11, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 13, fontWeight: 600, fontFamily: 'Inter,sans-serif' }}>Ask AI ✦</button>
            <button onClick={() => onNav('testgen')} style={{ padding: '9px 18px', borderRadius: 11, border: '1.5px solid rgba(255,255,255,.2)', cursor: 'pointer', background: 'rgba(255,255,255,.08)', color: 'white', fontSize: 13, fontWeight: 600, fontFamily: 'Inter,sans-serif' }}>Generate Test</button>
          </div>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, flexShrink: 0 }}>
          {[
            ...(user?.college_code ? [{ label: 'College', value: user.college_code, color: '#38bdf8' }] : []),
            { label: 'Role', value: user?.role ?? '—', color: '#06b6d4' },
            { label: 'Docs', value: String(docCount), color: '#a78bfa' },
          ].map(s => (
            <div key={s.label} style={{ padding: '7px 16px', borderRadius: 11, background: 'rgba(255,255,255,.09)', border: '1px solid rgba(255,255,255,.14)', textAlign: 'center' }}>
              <div style={{ fontSize: 15, fontWeight: 800, color: s.color, textTransform: 'capitalize' }}>{s.value}</div>
              <div style={{ fontSize: 9.5, color: 'rgba(148,163,184,.7)', marginTop: 1 }}>{s.label}</div>
            </div>
          ))}
        </div>
      </div>
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Performance Section
// ---------------------------------------------------------------------------

function PerformanceSection({ state, onRetry, onNav }: { state: AsyncState<PerformanceSummary>; onRetry: () => void; onNav: NavFn }) {
  return (
    <GCard style={{ gridColumn: 'span 6', padding: '18px 20px' }}>
      <CardTitle emoji="📊">Overall Performance</CardTitle>
      {state.status === 'loading' && <SkeletonCard />}
      {state.status === 'error' && <ErrorState onRetry={onRetry} />}
      {state.status === 'idle' && (
        <EmptyState icon="📝" title="No performance data yet" subtitle="Complete a mock exam evaluation to see your analytics here." cta="Take a Mock Test" onCta={() => onNav('testgen')} />
      )}
      {state.status === 'success' && (() => {
        const d = state.data
        const pct = Math.round(d.average_percentage)
        const trendColor = d.improvement_trend === 'improving' ? '#22c55e' : d.improvement_trend === 'declining' ? '#ef4444' : '#f59e0b'
        const trendIcon  = d.improvement_trend === 'improving' ? '↑' : d.improvement_trend === 'declining' ? '↓' : '→'
        return (
          <div style={{ display: 'flex', gap: 20, alignItems: 'center', flexWrap: 'wrap' }}>
            <ScoreRing score={pct} label="Score" />
            <div style={{ flex: 1, minWidth: 120 }}>
              <div style={{ marginBottom: 10 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4, fontSize: 12.5 }}>
                  <span style={{ fontWeight: 600, color: '#374151' }}>Average score</span>
                  <span style={{ fontWeight: 700, color: pct >= 70 ? '#16a34a' : pct >= 50 ? '#d97706' : '#dc2626' }}>{pct}%</span>
                </div>
                <Bar pct={pct} color={pct >= 70 ? 'linear-gradient(90deg,#22c55e,#06b6d4)' : pct >= 50 ? 'linear-gradient(90deg,#f59e0b,#06b6d4)' : 'linear-gradient(90deg,#ef4444,#f59e0b)'} />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                {[
                  { label: 'Attempts',   value: String(d.total_attempts) },
                  { label: 'Questions',  value: String(d.total_questions) },
                  { label: 'Marks',      value: `${d.total_marks_obtained}/${d.total_maximum_marks}` },
                  { label: 'Trend',      value: `${trendIcon} ${d.improvement_trend}`, color: trendColor },
                ].map(s => (
                  <div key={s.label} style={{ padding: '8px 10px', borderRadius: 10, background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                    <div style={{ fontSize: 10, color: '#94a3b8', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '.2px' }}>{s.label}</div>
                    <div style={{ fontSize: 14, fontWeight: 800, color: s.color ?? '#0f172a', marginTop: 2, textTransform: 'capitalize' }}>{s.value}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )
      })()}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Exam Readiness Section
// ---------------------------------------------------------------------------

function ReadinessSection({ state, onRetry, onNav }: { state: AsyncState<ExamReadiness>; onRetry: () => void; onNav: NavFn }) {
  return (
    <GCard style={{ gridColumn: 'span 6', padding: '18px 20px' }}>
      <CardTitle emoji="🎯">Exam Readiness</CardTitle>
      {state.status === 'loading' && <SkeletonCard />}
      {state.status === 'error' && <ErrorState onRetry={onRetry} />}
      {state.status === 'idle' && (
        <EmptyState icon="🏆" title="Readiness not calculated" subtitle="Complete mock evaluations to get your exam readiness score." cta="Generate Mock Exam" onCta={() => onNav('testgen')} />
      )}
      {state.status === 'success' && (() => {
        const d = state.data
        const levelColor = d.readiness_level === 'Excellent' ? '#22c55e' : d.readiness_level === 'Good' ? '#3b82f6' : d.readiness_level === 'Average' ? '#f59e0b' : '#ef4444'
        return (
          <div style={{ display: 'flex', gap: 16, alignItems: 'flex-start', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
              <ScoreRing score={d.readiness_percentage} label="Readiness" color1="#06b6d4" color2="#6366f1" />
              <div style={{ padding: '4px 14px', borderRadius: 20, background: `${levelColor}18`, border: `1.5px solid ${levelColor}40`, fontSize: 12, fontWeight: 700, color: levelColor }}>{d.readiness_level}</div>
              <div style={{ fontSize: 11, color: '#94a3b8', textAlign: 'center' }}>
                Revise in <strong style={{ color: '#6366f1' }}>{d.recommended_final_revision_days}d</strong>
              </div>
            </div>
            <div style={{ flex: 1, minWidth: 140 }}>
              {d.must_revise.length > 0 && (
                <div style={{ marginBottom: 12 }}>
                  <div style={{ fontSize: 11.5, fontWeight: 700, color: '#dc2626', textTransform: 'uppercase', letterSpacing: '.2px', marginBottom: 6 }}>Must Revise</div>
                  {d.must_revise.slice(0, 4).map((t, i) => (
                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 7, marginBottom: 5 }}>
                      <div style={{ width: 6, height: 6, borderRadius: '50%', background: '#ef4444', flexShrink: 0 }} />
                      <span style={{ fontSize: 12.5, color: '#374151', lineHeight: 1.4 }}>{t}</span>
                    </div>
                  ))}
                </div>
              )}
              {d.improvement_priorities.length > 0 && (
                <div>
                  <div style={{ fontSize: 11.5, fontWeight: 700, color: '#d97706', textTransform: 'uppercase', letterSpacing: '.2px', marginBottom: 6 }}>Priorities</div>
                  {d.improvement_priorities.slice(0, 3).map((p, i) => (
                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 7, marginBottom: 5 }}>
                      <div style={{ width: 6, height: 6, borderRadius: '50%', background: '#f59e0b', flexShrink: 0 }} />
                      <span style={{ fontSize: 12.5, color: '#374151', lineHeight: 1.4 }}>{p}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )
      })()}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Strong / Weak Topics Section
// ---------------------------------------------------------------------------

function TopicsSection({ state, onRetry }: { state: AsyncState<PerformanceSummary>; onRetry: () => void }) {
  return (
    <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
      <CardTitle emoji="⚠️">Strong & Weak Topics</CardTitle>
      {state.status === 'loading' && <SkeletonCard />}
      {state.status === 'error' && <ErrorState onRetry={onRetry} />}
      {state.status === 'idle' && <EmptyState icon="📚" title="No topic data yet" subtitle="Evaluate mock answers to see topic breakdown." />}
      {state.status === 'success' && (() => {
        const d = state.data
        const allTopics = [
          ...d.strong_topics.map(t => ({ name: t, kind: 'strong' as const })),
          ...d.moderate_topics.map(t => ({ name: t, kind: 'moderate' as const })),
          ...d.weak_topics.map(t => ({ name: t, kind: 'weak' as const })),
        ].slice(0, 8)
        if (allTopics.length === 0) return <EmptyState icon="📚" title="No topics recorded yet" />
        return (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {allTopics.map((t, i) => {
              const color = t.kind === 'strong' ? '#22c55e' : t.kind === 'moderate' ? '#f59e0b' : '#ef4444'
              const bg    = t.kind === 'strong' ? 'rgba(34,197,94,.08)' : t.kind === 'moderate' ? 'rgba(245,158,11,.08)' : 'rgba(239,68,68,.08)'
              const icon  = t.kind === 'strong' ? '✅' : t.kind === 'moderate' ? '⚡' : '❗'
              return (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 9, padding: '7px 10px', borderRadius: 11, background: bg, border: `1px solid ${color}22` }}>
                  <span style={{ fontSize: 14, flexShrink: 0 }}>{icon}</span>
                  <span style={{ fontSize: 12.5, fontWeight: 500, color: '#374151', flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{t.name}</span>
                  <span style={{ fontSize: 11, fontWeight: 700, color, flexShrink: 0, textTransform: 'capitalize' }}>{t.kind}</span>
                </div>
              )
            })}
          </div>
        )
      })()}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Adaptive Recommendations Section
// ---------------------------------------------------------------------------

function RecommendationsSection({ state, onRetry, onNav }: { state: AsyncState<AdaptiveRecommendations>; onRetry: () => void; onNav: NavFn }) {
  return (
    <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
      <CardTitle emoji="🚀">Adaptive Recommendations</CardTitle>
      {state.status === 'loading' && <SkeletonCard />}
      {state.status === 'error' && <ErrorState onRetry={onRetry} />}
      {state.status === 'idle' && <EmptyState icon="🤖" title="No recommendations yet" subtitle="Take a mock exam to get personalised AI recommendations." cta="Generate Test" onCta={() => onNav('testgen')} />}
      {state.status === 'success' && (() => {
        const d = state.data
        const items = [
          ...d.priority_topics.slice(0, 2).map(t => ({ icon: '🎯', text: `Study: ${t}`, tag: 'Priority', color: '#ef4444' })),
          ...d.focus_areas.slice(0, 2).map(t => ({ icon: '📚', text: t, tag: 'Focus', color: '#f59e0b' })),
          ...d.improvement_actions.slice(0, 2).map(t => ({ icon: '💡', text: t, tag: 'Action', color: '#3b82f6' })),
        ].slice(0, 5)
        if (items.length === 0) return <EmptyState icon="🤖" title="No recommendations generated" />
        return (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
            {items.map((r, i) => (
              <div key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: 10, padding: '10px 12px', borderRadius: 13, background: 'rgba(248,250,252,.9)', border: '1px solid rgba(226,232,240,.7)', cursor: 'default' }}
                onMouseEnter={e => e.currentTarget.style.borderColor = 'rgba(99,102,241,.3)'}
                onMouseLeave={e => e.currentTarget.style.borderColor = 'rgba(226,232,240,.7)'}>
                <span style={{ fontSize: 20, flexShrink: 0 }}>{r.icon}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 12.5, fontWeight: 500, color: '#0f172a', lineHeight: 1.4, overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical' }}>{r.text}</div>
                  <span style={{ fontSize: 10.5, fontWeight: 700, color: r.color, background: `${r.color}15`, padding: '1px 8px', borderRadius: 20, display: 'inline-block', marginTop: 3 }}>{r.tag}</span>
                </div>
              </div>
            ))}
            {d.recommended_questions.length > 0 && (
              <div style={{ marginTop: 4, padding: '10px 12px', borderRadius: 12, background: 'linear-gradient(135deg,rgba(6,182,212,.07),rgba(99,102,241,.07))', border: '1px solid rgba(99,102,241,.15)' }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: '#6366f1', marginBottom: 5, textTransform: 'uppercase', letterSpacing: '.2px' }}>Suggested Questions</div>
                {d.recommended_questions.slice(0, 2).map((q, i) => (
                  <div key={i} style={{ fontSize: 12, color: '#374151', marginBottom: 3, lineHeight: 1.4 }}>• {q}</div>
                ))}
              </div>
            )}
          </div>
        )
      })()}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Final Revision / Study Plan Section
// ---------------------------------------------------------------------------

function RevisionSection({ state, onRetry, onNav }: { state: AsyncState<FinalRevision>; onRetry: () => void; onNav: NavFn }) {
  return (
    <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
      <CardTitle emoji="📅">Study Plan & Revision</CardTitle>
      {state.status === 'loading' && <SkeletonCard />}
      {state.status === 'error' && <ErrorState onRetry={onRetry} />}
      {state.status === 'idle' && <EmptyState icon="🗓️" title="Study plan not generated" subtitle="Upload material and run evaluations to get your revision roadmap." cta="Go to RAG" onCta={() => onNav('rag')} />}
      {state.status === 'success' && (() => {
        const d = state.data
        const priorities: string[] = Array.isArray(d.priority_topics) ? (d.priority_topics as string[]).slice(0, 5) : []
        const tips: string[] = Array.isArray(d.quick_tips) ? (d.quick_tips as string[]).slice(0, 3) : []
        const schedule = Array.isArray(d.daily_schedule) ? (d.daily_schedule as Array<{ day: number; tasks: string[] }>).slice(0, 3) : []

        // If backend returned raw text plan, show it truncated
        const rawPlan = typeof d.revision_plan === 'string' ? d.revision_plan : null

        if (!priorities.length && !tips.length && !schedule.length && !rawPlan) {
          return <EmptyState icon="🗓️" title="Plan not available" subtitle="Try again after completing mock evaluations." />
        }

        return (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {priorities.length > 0 && (
              <div>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: '#6366f1', textTransform: 'uppercase', letterSpacing: '.2px', marginBottom: 7 }}>Priority Topics</div>
                {priorities.map((t, i) => (
                  <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 7, marginBottom: 5, padding: '6px 10px', borderRadius: 10, background: 'rgba(248,250,252,.9)', border: '1px solid rgba(226,232,240,.6)' }}>
                    <span style={{ width: 18, height: 18, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 10, color: 'white', fontWeight: 700, flexShrink: 0 }}>{i + 1}</span>
                    <span style={{ fontSize: 12.5, color: '#374151', flex: 1 }}>{t}</span>
                  </div>
                ))}
              </div>
            )}
            {schedule.length > 0 && (
              <div>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: '#0891b2', textTransform: 'uppercase', letterSpacing: '.2px', marginBottom: 7 }}>Day-by-Day Schedule</div>
                {schedule.map(s => (
                  <div key={s.day} style={{ marginBottom: 6 }}>
                    <div style={{ fontSize: 12, fontWeight: 700, color: '#0f172a', marginBottom: 3 }}>Day {s.day}</div>
                    {s.tasks.slice(0, 2).map((task, j) => (
                      <div key={j} style={{ fontSize: 11.5, color: '#64748b', paddingLeft: 12, marginBottom: 2 }}>• {task}</div>
                    ))}
                  </div>
                ))}
              </div>
            )}
            {tips.length > 0 && (
              <div style={{ padding: '10px 12px', borderRadius: 12, background: 'linear-gradient(135deg,rgba(245,158,11,.06),rgba(239,68,68,.06))', border: '1px solid rgba(245,158,11,.2)' }}>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: '#d97706', textTransform: 'uppercase', letterSpacing: '.2px', marginBottom: 6 }}>Quick Tips</div>
                {tips.map((t, i) => <div key={i} style={{ fontSize: 12, color: '#374151', marginBottom: 3 }}>💡 {t}</div>)}
              </div>
            )}
            {rawPlan && !priorities.length && (
              <div style={{ fontSize: 12, color: '#374151', lineHeight: 1.6, maxHeight: 160, overflow: 'hidden', position: 'relative' }}>
                {rawPlan.slice(0, 400)}
                {rawPlan.length > 400 && <span style={{ color: '#6366f1', fontWeight: 600 }}> …</span>}
              </div>
            )}
          </div>
        )
      })()}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Documents Section
// ---------------------------------------------------------------------------

function DocumentsSection({ state, onRetry, onNav }: { state: AsyncState<DocumentList>; onRetry: () => void; onNav: NavFn }) {
  return (
    <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
      <CardTitle emoji="📁">My Documents</CardTitle>
      {state.status === 'loading' && <SkeletonCard />}
      {state.status === 'error' && <ErrorState onRetry={onRetry} />}
      {state.status === 'idle' && <EmptyState icon="📂" title="No documents yet" subtitle="Upload PDFs via RAG Assistant to enable AI study features." cta="Upload Now" onCta={() => onNav('rag')} />}
      {state.status === 'success' && (() => {
        const d = state.data
        if (d.total === 0) return <EmptyState icon="📂" title="No documents uploaded" subtitle="Upload study material to enable AI-powered Q&A and revision." cta="Upload Material" onCta={() => onNav('rag')} />
        return (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
              <span style={{ fontSize: 13, fontWeight: 600, color: '#374151' }}>{d.total} document{d.total > 1 ? 's' : ''} available</span>
              <button onClick={() => onNav('rag')} style={{ fontSize: 12, fontWeight: 600, color: '#6366f1', background: 'none', border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif' }}>+ Upload →</button>
            </div>
            {d.documents.slice(0, 4).map((doc, i) => (
              <div key={doc.id ?? i} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '9px 12px', borderRadius: 12, background: 'rgba(248,250,252,.9)', border: '1px solid rgba(226,232,240,.7)' }}>
                <div style={{ width: 32, height: 32, borderRadius: 9, background: 'linear-gradient(135deg,rgba(6,182,212,.12),rgba(99,102,241,.12))', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16, flexShrink: 0 }}>📄</div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 12.5, fontWeight: 600, color: '#0f172a', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{doc.title ?? doc.filename ?? 'Document'}</div>
                  {doc.subject && <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 1 }}>{doc.subject}</div>}
                </div>
                <div style={{ width: 8, height: 8, borderRadius: '50%', background: doc.status === 'ready' ? '#22c55e' : '#f59e0b', flexShrink: 0 }} title={doc.status ?? 'unknown'} />
              </div>
            ))}
            {d.total > 4 && (
              <button onClick={() => onNav('rag')} style={{ width: '100%', padding: '9px', borderRadius: 11, border: '1.5px solid rgba(99,102,241,.25)', background: 'rgba(99,102,241,.04)', color: '#6366f1', fontSize: 12.5, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter,sans-serif' }}>
                View all {d.total} documents
              </button>
            )}
          </div>
        )
      })()}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Next Actions Section
// ---------------------------------------------------------------------------

function NextActions({ perf, ready, onNav }: { perf: AsyncState<PerformanceSummary>; ready: AsyncState<ExamReadiness>; onNav: NavFn }) {
  const actions: Array<{ icon: string; text: string; page: string; color: string }> = []

  if (perf.status === 'success' && perf.data.weak_topics.length > 0) {
    actions.push({ icon: '⚡', text: `Revise: ${perf.data.weak_topics[0]}`, page: 'rag', color: '#ef4444' })
  }
  if (ready.status === 'success' && ready.data.must_practice_questions.length > 0) {
    actions.push({ icon: '📝', text: 'Practice recommended questions', page: 'testgen', color: '#f59e0b' })
  }
  actions.push({ icon: '🤖', text: 'Ask AI about your weak topics', page: 'chatbot', color: '#6366f1' })
  actions.push({ icon: '📊', text: 'View detailed performance analytics', page: 'performance', color: '#3b82f6' })

  return (
    <GCard style={{ gridColumn: 'span 12', padding: '18px 24px' }}>
      <CardTitle emoji="⚡">Recommended Next Actions</CardTitle>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12 }}>
        {actions.slice(0, 4).map((a, i) => (
          <button key={i} onClick={() => onNav(a.page)}
            style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '12px 16px', borderRadius: 13, border: `1.5px solid ${a.color}25`, background: `${a.color}08`, cursor: 'pointer', fontFamily: 'Inter,sans-serif', textAlign: 'left', transition: 'all .18s' }}
            onMouseEnter={e => { e.currentTarget.style.borderColor = `${a.color}55`; e.currentTarget.style.transform = 'translateY(-1px)' }}
            onMouseLeave={e => { e.currentTarget.style.borderColor = `${a.color}25`; e.currentTarget.style.transform = 'translateY(0)' }}>
            <span style={{ fontSize: 22, flexShrink: 0 }}>{a.icon}</span>
            <span style={{ fontSize: 13, fontWeight: 600, color: '#0f172a', lineHeight: 1.4 }}>{a.text}</span>
            <svg style={{ marginLeft: 'auto', flexShrink: 0 }} width="14" height="14" viewBox="0 0 24 24" fill="none" stroke={a.color} strokeWidth="2"><path d="M9 18l6-6-6-6"/></svg>
          </button>
        ))}
      </div>
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Main StudentDashboardPage
// ---------------------------------------------------------------------------

export default function StudentDashboardPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()

  // ── Async states ────────────────────────────────────────────────────────────
  const [perfState,   setPerfState]   = useState<AsyncState<PerformanceSummary>>({ status: 'idle' })
  const [readyState,  setReadyState]  = useState<AsyncState<ExamReadiness>>({ status: 'idle' })
  const [recState,    setRecState]    = useState<AsyncState<AdaptiveRecommendations>>({ status: 'idle' })
  const [revState,    setRevState]    = useState<AsyncState<FinalRevision>>({ status: 'idle' })
  const [docsState,   setDocsState]   = useState<AsyncState<DocumentList>>({ status: 'idle' })
  const [docCount,    setDocCount]    = useState(0)

  // ── Fetch helpers ───────────────────────────────────────────────────────────
  const fetchPerformance = useCallback(async () => {
    const evals = loadEvaluationsForApi()
    if (evals.length === 0) { setPerfState({ status: 'idle' }); return }
    setPerfState({ status: 'loading' })
    try {
      const data = await trackPerformance(evals)
      setPerfState({ status: 'success', data })
    } catch (e) {
      setPerfState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
    }
  }, [])

  const fetchReadiness = useCallback(async () => {
    const evals = loadEvaluationsForApi()
    if (evals.length === 0) { setReadyState({ status: 'idle' }); return }
    setReadyState({ status: 'loading' })
    try {
      const data = await getExamReadiness(evals)
      setReadyState({ status: 'success', data })
    } catch (e) {
      setReadyState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
    }
  }, [])

  const fetchRecommendations = useCallback(async () => {
    const evals = loadEvaluationsForApi()
    if (evals.length === 0) { setRecState({ status: 'idle' }); return }
    setRecState({ status: 'loading' })
    try {
      const data = await getAdaptiveRecommendations(evals)
      setRecState({ status: 'success', data })
    } catch (e) {
      setRecState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
    }
  }, [])

  const fetchRevision = useCallback(async () => {
    const evals = loadEvaluationsForApi()
    if (evals.length === 0) { setRevState({ status: 'idle' }); return }
    setRevState({ status: 'loading' })
    try {
      const data = await getFinalRevision(evals)
      setRevState({ status: 'success', data })
    } catch (e) {
      setRevState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
    }
  }, [])

  const fetchDocuments = useCallback(async () => {
    setDocsState({ status: 'loading' })
    try {
      const data = await listDocuments()
      setDocsState({ status: 'success', data })
      setDocCount(data.total)
    } catch (e) {
      setDocsState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
    }
  }, [])

  // ── Initial load ────────────────────────────────────────────────────────────
  useEffect(() => {
    fetchDocuments()
    fetchPerformance()
    fetchReadiness()
    fetchRecommendations()
    fetchRevision()
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  // ── Guard: only students should reach this page ─────────────────────────────
  if (user && user.role !== 'student') {
    return (
      <AppShell active="dashboard" onNav={onNav} title="Dashboard">
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '60vh' }}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 40, marginBottom: 12 }}>🔒</div>
            <div style={{ fontSize: 16, fontWeight: 700, color: '#0f172a' }}>Student access only</div>
            <div style={{ fontSize: 13, color: '#94a3b8', marginTop: 6 }}>This dashboard is for student accounts.</div>
          </div>
        </div>
      </AppShell>
    )
  }

  return (
    <AppShell active="dashboard" onNav={onNav} title="Student Dashboard">
      {/* Ambient blobs */}
      <div style={{ position: 'fixed', top: 60, right: -100, width: 480, height: 480, background: 'radial-gradient(circle,rgba(6,182,212,.05),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />
      <div style={{ position: 'fixed', bottom: 0, left: 80, width: 360, height: 360, background: 'radial-gradient(circle,rgba(99,102,241,.04),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />

      <div style={{ position: 'relative', zIndex: 1, display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: 16 }}>

        {/* Welcome hero — spans 8 cols */}
        <WelcomeHero onNav={onNav} docCount={docCount} />

        {/* Documents — spans 4 cols */}
        <DocumentsSection state={docsState} onRetry={fetchDocuments} onNav={onNav} />

        {/* Performance — 6 cols */}
        <PerformanceSection state={perfState} onRetry={fetchPerformance} onNav={onNav} />

        {/* Exam Readiness — 6 cols */}
        <ReadinessSection state={readyState} onRetry={fetchReadiness} onNav={onNav} />

        {/* Strong/Weak Topics — 4 cols */}
        <TopicsSection state={perfState} onRetry={fetchPerformance} />

        {/* Recommendations — 4 cols */}
        <RecommendationsSection state={recState} onRetry={fetchRecommendations} onNav={onNav} />

        {/* Study Plan / Revision — 4 cols */}
        <RevisionSection state={revState} onRetry={fetchRevision} onNav={onNav} />

        {/* Next Actions — full width */}
        <NextActions perf={perfState} ready={readyState} onNav={onNav} />

      </div>
    </AppShell>
  )
}
