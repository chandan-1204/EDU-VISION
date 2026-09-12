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
  getPerformanceProfile,
  getLearnerProfile,
  getLearningGaps,
  getPersonalizedRecommendations,
  getUnreadNotificationCount,
  type PerformanceSummary,
  type AdaptiveRecommendations,
  type ExamReadiness,
  type FinalRevision,
  type DocumentList,
  type StudentPerformanceProfile,
  type LearnerProfile,
  type StudentLearningGapsResponse,
  type LearningGapItem,
  type StudentRecommendationsResponse,
  type RecommendationItem,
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
// Phase 34 — Explainable Learner Profile Section
// ---------------------------------------------------------------------------

function LearnerClassificationBadge({ classification, label }: { classification: string; label: string }) {
  const cfg: Record<string, { bg: string; border: string; color: string; icon: string }> = {
    HIGH_PERFORMING:   { bg: 'linear-gradient(135deg, rgba(16,185,129,0.15), rgba(6,182,212,0.15))', border: '#10b981', color: '#047857', icon: '🌟' },
    GOOD:              { bg: 'linear-gradient(135deg, rgba(99,102,241,0.15), rgba(6,182,212,0.15))', border: '#6366f1', color: '#4338ca', icon: '✨' },
    DEVELOPING:        { bg: 'linear-gradient(135deg, rgba(245,158,11,0.15), rgba(251,191,36,0.15))', border: '#f59e0b', color: '#b45309', icon: '📈' },
    NEEDS_IMPROVEMENT: { bg: 'linear-gradient(135deg, rgba(239,68,68,0.15), rgba(244,63,94,0.15))', border: '#ef4444', color: '#b91c1c', icon: '🎯' },
    INSUFFICIENT_DATA: { bg: 'linear-gradient(135deg, rgba(148,163,184,0.15), rgba(203,213,225,0.15))', border: '#94a3b8', color: '#475569', icon: '⏳' },
  }
  const c = cfg[classification] ?? cfg.INSUFFICIENT_DATA
  return (
    <div style={{
      display: 'inline-flex', alignItems: 'center', gap: 8,
      padding: '7px 16px', borderRadius: 24,
      background: c.bg, border: `1.5px solid ${c.border}`,
      boxShadow: '0 2px 8px rgba(0,0,0,0.04)',
    }}>
      <span style={{ fontSize: 17 }}>{c.icon}</span>
      <span style={{ fontSize: 14, fontWeight: 800, color: c.color, letterSpacing: '-0.2px' }}>
        {label}
      </span>
    </div>
  )
}

function ConfidenceBadge({ confidence, sufficiency }: { confidence: string; sufficiency: string }) {
  const cfg: Record<string, { bg: string; color: string; label: string }> = {
    HIGH:         { bg: '#dcfce7', color: '#15803d', label: 'High Confidence' },
    MEDIUM:       { bg: '#e0e7ff', color: '#4338ca', label: 'Medium Confidence' },
    LOW:          { bg: '#fef3c7', color: '#b45309', label: 'Low Confidence (Limited Data)' },
    INSUFFICIENT: { bg: '#f1f5f9', color: '#64748b', label: 'Insufficient Evidence' },
  }
  const c = cfg[confidence] ?? cfg.MEDIUM
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 5,
      padding: '4px 11px', borderRadius: 20,
      background: c.bg, color: c.color,
      fontSize: 11.5, fontWeight: 700,
    }}>
      <span>🛡️</span>
      {c.label}
    </span>
  )
}

function LearnerProfileSection({
  state,
  onRetry,
}: {
  state: AsyncState<LearnerProfile>
  onRetry: () => void
}) {
  if (state.status === 'idle') return null

  if (state.status === 'loading') {
    return (
      <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
        <CardTitle emoji="🎯">Explainable Learner Profile</CardTitle>
        <SkeletonCard />
      </GCard>
    )
  }

  if (state.status === 'error') {
    return (
      <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
        <CardTitle emoji="🎯">Explainable Learner Profile</CardTitle>
        <div style={{ color: '#ef4444', fontSize: 13 }}>
          Could not load learner profile.
          <button onClick={onRetry} style={{ marginLeft: 10, fontSize: 12, color: '#6366f1', background: 'none', border: 'none', cursor: 'pointer', textDecoration: 'underline' }}>Retry</button>
        </div>
      </GCard>
    )
  }

  const lp = state.data
  const isInsufficient = lp.classification === 'INSUFFICIENT_DATA' || lp.evidence_count === 0

  return (
    <GCard style={{
      gridColumn: 'span 12',
      padding: '24px 28px',
      background: 'linear-gradient(135deg, rgba(255,255,255,0.96) 0%, rgba(248,250,252,0.96) 100%)',
      border: '1px solid rgba(99,102,241,0.18)',
      boxShadow: '0 8px 32px rgba(99,102,241,0.06)',
    }}>
      {/* Header: Title + Badges */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 18, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <CardTitle emoji="🎯">Explainable Learner Profile</CardTitle>
          <div style={{ fontSize: 12.5, color: '#64748b', marginTop: -6 }}>
            Objective assessment of current demonstrated academic performance based on {lp.evidence_count} evaluated attempt{lp.evidence_count !== 1 ? 's' : ''}.
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
          <ConfidenceBadge confidence={lp.confidence} sufficiency={lp.data_sufficiency} />
          <LearnerClassificationBadge classification={lp.classification} label={lp.display_label} />
        </div>
      </div>

      {isInsufficient ? (
        <div style={{ padding: '24px 0', textAlign: 'center', color: '#94a3b8' }}>
          <div style={{ fontSize: 32, marginBottom: 8 }}>📝</div>
          <div style={{ fontSize: 14, fontWeight: 700, color: '#334155' }}>Insufficient evaluation data</div>
          <div style={{ fontSize: 12.5, marginTop: 4 }}>Complete mock exams to establish a validated academic performance profile.</div>
        </div>
      ) : (
        <>
          {/* Key Indicators Bar */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 12, marginBottom: 18 }}>
            <div style={{ background: '#ffffff', borderRadius: 12, padding: '12px 16px', border: '1px solid #e2e8f0' }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '.4px', marginBottom: 2 }}>Current Status</div>
              <div style={{ fontSize: 17, fontWeight: 800, color: '#0f172a' }}>{lp.display_label}</div>
              <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>Demonstrated state</div>
            </div>

            <div style={{ background: '#ffffff', borderRadius: 12, padding: '12px 16px', border: '1px solid #e2e8f0' }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '.4px', marginBottom: 2 }}>Recent Score</div>
              <div style={{ fontSize: 17, fontWeight: 800, color: '#06b6d4' }}>
                {lp.recent_score !== null ? `${lp.recent_score.toFixed(1)}%` : '—'}
              </div>
              <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>Latest evaluation window</div>
            </div>

            <div style={{ background: '#ffffff', borderRadius: 12, padding: '12px 16px', border: '1px solid #e2e8f0' }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '.4px', marginBottom: 2 }}>Overall Score</div>
              <div style={{ fontSize: 17, fontWeight: 800, color: '#6366f1' }}>
                {lp.overall_score !== null ? `${lp.overall_score.toFixed(1)}%` : '—'}
              </div>
              <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>All evaluated attempts</div>
            </div>

            <div style={{ background: '#ffffff', borderRadius: 12, padding: '12px 16px', border: '1px solid #e2e8f0' }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '.4px', marginBottom: 2 }}>Trend</div>
              <div style={{ fontSize: 15, fontWeight: 800, color: '#334155', textTransform: 'capitalize' }}>
                {lp.trend ? `${lp.trend === 'improving' ? '📈' : lp.trend === 'declining' ? '📉' : '➡️'} ${lp.trend}` : '—'}
              </div>
              <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>Score trajectory</div>
            </div>
          </div>

          {/* Explainability Reasons */}
          <div style={{ background: '#f8fafc', borderRadius: 12, padding: '16px 20px', marginBottom: 16, border: '1px solid #e2e8f0' }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: '#475569', textTransform: 'uppercase', letterSpacing: '.4px', marginBottom: 8 }}>
              Why this classification:
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {lp.reasons.map((r, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'flex-start', gap: 8, fontSize: 13, color: '#334155', lineHeight: 1.5 }}>
                  <span style={{ color: '#6366f1', fontWeight: 700, marginTop: 1 }}>•</span>
                  <span>{r}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Strengths & Areas Needing Attention */}
          {(lp.strengths.length > 0 || lp.areas_needing_attention.length > 0) && (
            <div style={{ display: 'flex', gap: 24, flexWrap: 'wrap' }}>
              {lp.strengths.length > 0 && (
                <div>
                  <div style={{ fontSize: 11, fontWeight: 700, color: '#15803d', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 6 }}>
                    Strong Areas
                  </div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                    {lp.strengths.map(t => (
                      <span key={t} style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 20, fontSize: 11, fontWeight: 700, background: '#dcfce7', color: '#15803d', border: '1px solid #bbf7d0' }}>
                        ✓ {t}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {lp.areas_needing_attention.length > 0 && (
                <div>
                  <div style={{ fontSize: 11, fontWeight: 700, color: '#b91c1c', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 6 }}>
                    Areas Needing Attention
                  </div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                    {lp.areas_needing_attention.map(t => (
                      <span key={t} style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 20, fontSize: 11, fontWeight: 700, background: '#fee2e2', color: '#b91c1c', border: '1px solid #fecaca' }}>
                        ⚠ {t}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Phase 35 — Learning Gap Detection Section
// ---------------------------------------------------------------------------

function GapTypeBadge({ type, label }: { type: string; label: string }) {
  const cfg: Record<string, { bg: string; color: string; border: string }> = {
    CONCEPT_GAP:          { bg: 'rgba(147,51,234,0.1)', color: '#7e22ce', border: 'rgba(147,51,234,0.25)' },
    ANSWER_WRITING_GAP:   { bg: 'rgba(59,130,246,0.1)', color: '#1d4ed8', border: 'rgba(59,130,246,0.25)' },
    SCHEME_ALIGNMENT_GAP: { bg: 'rgba(245,158,11,0.1)', color: '#b45309', border: 'rgba(245,158,11,0.25)' },
    APPLICATION_GAP:      { bg: 'rgba(99,102,241,0.1)', color: '#4338ca', border: 'rgba(99,102,241,0.25)' },
    REVISION_GAP:         { bg: 'rgba(249,115,22,0.1)', color: '#c2410c', border: 'rgba(249,115,22,0.25)' },
    CONSISTENCY_GAP:      { bg: 'rgba(6,182,212,0.1)', color: '#0e7490', border: 'rgba(6,182,212,0.25)' },
  }
  const c = cfg[type] ?? cfg.CONCEPT_GAP
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center',
      padding: '3px 10px', borderRadius: 16,
      background: c.bg, color: c.color, border: `1px solid ${c.border}`,
      fontSize: 11, fontWeight: 700,
    }}>
      {label}
    </span>
  )
}

function GapSeverityBadge({ severity }: { severity: string }) {
  const cfg: Record<string, { bg: string; color: string; icon: string; border: string }> = {
    HIGH:     { bg: '#fee2e2', color: '#b91c1c', icon: '🚨', border: '#fecaca' },
    MODERATE: { bg: '#fef3c7', color: '#b45309', icon: '⚡', border: '#fde68a' },
    LOW:      { bg: '#f1f5f9', color: '#475569', icon: 'ℹ️', border: '#e2e8f0' },
  }
  const c = cfg[severity] ?? cfg.LOW
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      padding: '3px 9px', borderRadius: 16,
      background: c.bg, color: c.color, border: `1px solid ${c.border}`,
      fontSize: 11, fontWeight: 700,
    }}>
      <span>{c.icon}</span>
      {severity}
    </span>
  )
}

function LearningGapsSection({
  state,
  onRetry,
}: {
  state: AsyncState<StudentLearningGapsResponse>
  onRetry: () => void
}) {
  if (state.status === 'idle') return null

  if (state.status === 'loading') {
    return (
      <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
        <CardTitle emoji="🔍">Identified Learning Needs & Gaps</CardTitle>
        <SkeletonCard />
      </GCard>
    )
  }

  if (state.status === 'error') {
    return (
      <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
        <CardTitle emoji="🔍">Identified Learning Needs & Gaps</CardTitle>
        <div style={{ color: '#ef4444', fontSize: 13 }}>
          Could not load learning gaps diagnostic.
          <button onClick={onRetry} style={{ marginLeft: 10, fontSize: 12, color: '#6366f1', background: 'none', border: 'none', cursor: 'pointer', textDecoration: 'underline' }}>Retry</button>
        </div>
      </GCard>
    )
  }

  const d = state.data
  const noGaps = d.total_gaps === 0

  return (
    <GCard style={{
      gridColumn: 'span 12',
      padding: '24px 28px',
      background: 'linear-gradient(135deg, rgba(255,255,255,0.96) 0%, rgba(248,250,252,0.96) 100%)',
      border: '1px solid rgba(239,68,68,0.18)',
      boxShadow: '0 8px 32px rgba(239,68,68,0.04)',
    }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 18, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <CardTitle emoji="🔍">Identified Learning Needs & Gaps</CardTitle>
          <div style={{ fontSize: 12.5, color: '#64748b', marginTop: -6 }}>
            Deterministic diagnostic analysis of specific areas needing improvement and why.
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <span style={{ fontSize: 12, fontWeight: 700, padding: '4px 12px', borderRadius: 20, background: '#f8fafc', border: '1px solid #e2e8f0', color: '#334155' }}>
            {d.total_gaps} Active Gap{d.total_gaps !== 1 ? 's' : ''}
          </span>
          {d.high_severity_count > 0 && (
            <span style={{ fontSize: 11.5, fontWeight: 700, padding: '4px 10px', borderRadius: 20, background: '#fee2e2', color: '#b91c1c' }}>
              {d.high_severity_count} High
            </span>
          )}
          {d.moderate_severity_count > 0 && (
            <span style={{ fontSize: 11.5, fontWeight: 700, padding: '4px 10px', borderRadius: 20, background: '#fef3c7', color: '#b45309' }}>
              {d.moderate_severity_count} Moderate
            </span>
          )}
        </div>
      </div>

      {noGaps ? (
        <div style={{ padding: '24px 0', textAlign: 'center', color: '#64748b' }}>
          <div style={{ fontSize: 32, marginBottom: 8 }}>✨</div>
          <div style={{ fontSize: 14, fontWeight: 700, color: '#15803d' }}>No Critical Learning Gaps Detected</div>
          <div style={{ fontSize: 12.5, color: '#94a3b8', marginTop: 4 }}>
            All evaluated topics demonstrate satisfactory understanding and execution. Keep up the consistent practice!
          </div>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 14 }}>
          {d.gaps.map((gap, i) => (
            <div key={`${gap.topic}-${gap.gap_type}-${i}`} style={{
              background: '#ffffff',
              borderRadius: 14,
              padding: '16px 18px',
              border: '1px solid #e2e8f0',
              boxShadow: '0 2px 10px rgba(0,0,0,0.02)',
              display: 'flex',
              flexDirection: 'column',
              gap: 10,
            }}>
              {/* Card top row */}
              <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10 }}>
                <div>
                  <div style={{ fontSize: 14, fontWeight: 800, color: '#0f172a', lineHeight: 1.3 }}>
                    {gap.topic}
                  </div>
                  {gap.module && (
                    <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>{gap.module}</div>
                  )}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexShrink: 0 }}>
                  <GapTypeBadge type={gap.gap_type} label={gap.gap_type_label} />
                  <GapSeverityBadge severity={gap.severity} />
                </div>
              </div>

              {/* Explanation */}
              <div style={{ fontSize: 12.5, color: '#334155', lineHeight: 1.5, background: '#f8fafc', padding: '10px 12px', borderRadius: 10, borderLeft: '3px solid #6366f1' }}>
                {gap.explanation}
              </div>

              {/* Evidence details */}
              {gap.evidence.length > 0 && (
                <div style={{ fontSize: 11.5, color: '#64748b', display: 'flex', flexDirection: 'column', gap: 3 }}>
                  {gap.evidence.map((e, ei) => (
                    <div key={ei} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      <span style={{ color: '#94a3b8' }}>•</span>
                      <span>{e}</span>
                    </div>
                  ))}
                </div>
              )}

              {/* Card footer: Score & Confidence */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderTop: '1px solid #f1f5f9', paddingTop: 8, marginTop: 'auto', fontSize: 11.5 }}>
                <span style={{ color: '#64748b' }}>
                  Score: <strong style={{ color: (gap.performance_score ?? 0) < 50 ? '#dc2626' : '#d97706' }}>
                    {gap.performance_score !== null ? `${gap.performance_score.toFixed(1)}%` : '—'}
                  </strong>
                  {' '}({gap.evidence_count} attempt{gap.evidence_count !== 1 ? 's' : ''})
                </span>
                <span style={{ color: '#64748b', fontWeight: 600 }}>
                  Confidence: <span style={{ color: gap.confidence === 'HIGH' ? '#16a34a' : gap.confidence === 'MEDIUM' ? '#2563eb' : '#d97706' }}>{gap.confidence}</span>
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Phase 36 — Personalized Learning Recommendation & Training Engine
// ---------------------------------------------------------------------------

function RecActionBadge({ type }: { type: string }) {
  const cfg: Record<string, { bg: string; color: string; border: string; label: string; icon: string }> = {
    STUDY_CONCEPT:              { bg: 'rgba(147,51,234,0.1)', color: '#7e22ce', border: 'rgba(147,51,234,0.25)', label: 'Study Concept', icon: '📖' },
    REVIEW_TEXTBOOK:            { bg: 'rgba(59,130,246,0.1)', color: '#1d4ed8', border: 'rgba(59,130,246,0.25)', label: 'Review Textbook', icon: '📚' },
    STUDY_EXAMPLE:              { bg: 'rgba(16,185,129,0.1)', color: '#047857', border: 'rgba(16,185,129,0.25)', label: 'Study Example', icon: '💡' },
    PRACTICE_QUESTION:          { bg: 'rgba(6,182,212,0.1)', color: '#0e7490', border: 'rgba(6,182,212,0.25)', label: 'Practice Question', icon: '✍️' },
    ANSWER_WRITING_TRAINING:    { bg: 'rgba(99,102,241,0.1)', color: '#4338ca', border: 'rgba(99,102,241,0.25)', label: 'Answer Training', icon: '📝' },
    SCHEME_ALIGNMENT_TRAINING:  { bg: 'rgba(245,158,11,0.1)', color: '#b45309', border: 'rgba(245,158,11,0.25)', label: 'Scheme Alignment', icon: '🎯' },
    APPLICATION_PRACTICE:       { bg: 'rgba(236,72,153,0.1)', color: '#be185d', border: 'rgba(236,72,153,0.25)', label: 'Application Practice', icon: '⚙️' },
    REVISION:                   { bg: 'rgba(249,115,22,0.1)', color: '#c2410c', border: 'rgba(249,115,22,0.25)', label: 'Targeted Revision', icon: '🔄' },
    ADVANCED_LEARNING:          { bg: 'rgba(16,185,129,0.15)', color: '#065f46', border: 'rgba(16,185,129,0.3)', label: 'Advanced Learning', icon: '🚀' },
  }
  const c = cfg[type] ?? cfg.STUDY_CONCEPT
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      padding: '3px 10px', borderRadius: 16,
      background: c.bg, color: c.color, border: `1px solid ${c.border}`,
      fontSize: 11, fontWeight: 700,
    }}>
      <span>{c.icon}</span>
      {c.label}
    </span>
  )
}

function RecDifficultyBadge({ difficulty }: { difficulty: string }) {
  const cfg: Record<string, { bg: string; color: string }> = {
    FOUNDATIONAL: { bg: '#e0f2fe', color: '#0369a1' },
    INTERMEDIATE: { bg: '#fef3c7', color: '#b45309' },
    ADVANCED:     { bg: '#fce7f3', color: '#be185d' },
  }
  const c = cfg[difficulty] ?? cfg.INTERMEDIATE
  return (
    <span style={{
      padding: '2px 8px', borderRadius: 6,
      background: c.bg, color: c.color,
      fontSize: 10, fontWeight: 700, letterSpacing: '.4px', textTransform: 'uppercase',
    }}>
      {difficulty}
    </span>
  )
}

function PersonalizedLearningSection({
  state,
  onRetry,
  onNav,
}: {
  state: AsyncState<StudentRecommendationsResponse>
  onRetry: () => void
  onNav: NavFn
}) {
  if (state.status === 'idle') return null

  if (state.status === 'loading') {
    return (
      <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
        <CardTitle emoji="🎯">Personalized Learning & Training Engine</CardTitle>
        <SkeletonCard />
      </GCard>
    )
  }

  if (state.status === 'error') {
    return (
      <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
        <CardTitle emoji="🎯">Personalized Learning & Training Engine</CardTitle>
        <div style={{ color: '#ef4444', fontSize: 13 }}>
          Could not load personalized learning recommendations.
          <button onClick={onRetry} style={{ marginLeft: 10, fontSize: 12, color: '#6366f1', background: 'none', border: 'none', cursor: 'pointer', textDecoration: 'underline' }}>Retry</button>
        </div>
      </GCard>
    )
  }

  const d = state.data
  const recs = d.recommendations

  return (
    <GCard style={{
      gridColumn: 'span 12',
      padding: '26px 30px',
      background: 'linear-gradient(135deg, rgba(255,255,255,0.98) 0%, rgba(240,249,255,0.96) 100%)',
      border: '1px solid rgba(6,182,212,0.22)',
      boxShadow: '0 8px 32px rgba(6,182,212,0.06)',
    }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 20 }}>🎯</span>
            <span style={{ fontSize: 16, fontWeight: 800, color: '#0f172a', letterSpacing: '-0.3px' }}>
              Personalized Learning Plan & Training Engine
            </span>
            <span style={{
              padding: '3px 10px', borderRadius: 12,
              background: '#e0f2fe', color: '#0369a1',
              fontSize: 11, fontWeight: 700,
            }}>
              {recs.length} Action{recs.length !== 1 ? 's' : ''} Recommended
            </span>
          </div>
          <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 4 }}>
            Evidence-grounded study roadmap tailored to your diagnosed learning gaps and current learner profile.
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ fontSize: 11, color: '#64748b' }}>Learner State:</span>
          <span style={{
            padding: '4px 12px', borderRadius: 16,
            background: 'linear-gradient(135deg,#06b6d4,#6366f1)',
            color: 'white', fontSize: 11, fontWeight: 700,
          }}>
            {d.learner_state.replace('_', ' ')}
          </span>
        </div>
      </div>

      {recs.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '30px 20px', color: '#64748b' }}>
          <div style={{ fontSize: 28, marginBottom: 8 }}>🎉</div>
          <div style={{ fontSize: 14, fontWeight: 700, color: '#334155' }}>All learning goals on track!</div>
          <div style={{ fontSize: 12, marginTop: 4 }}>Continue regular practice to maintain performance.</div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          {recs.map((rec, idx) => (
            <div
              key={rec.id || idx}
              style={{
                background: 'white',
                border: '1px solid #e2e8f0',
                borderRadius: 16,
                padding: '20px 22px',
                boxShadow: '0 2px 8px rgba(0,0,0,0.03)',
              }}
            >
              {/* Card Meta Bar */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 10 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                  <span style={{
                    padding: '3px 8px', borderRadius: 8,
                    background: '#f1f5f9', color: '#334155',
                    fontSize: 11, fontWeight: 800,
                  }}>
                    #{rec.priority} Priority
                  </span>
                  <RecActionBadge type={rec.recommendation_type} />
                  <RecDifficultyBadge difficulty={rec.difficulty} />
                  {rec.learning_gap && (
                    <span style={{ fontSize: 11, color: '#64748b', fontWeight: 600 }}>
                      Gap: {rec.learning_gap.replace('_', ' ')}
                    </span>
                  )}
                </div>
                <div style={{ fontSize: 11.5, color: '#94a3b8', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 4 }}>
                  <span>⏱️</span> Estimated Effort: <strong style={{ color: '#475569' }}>{rec.estimated_effort}</strong>
                </div>
              </div>

              {/* Title */}
              <div style={{ fontSize: 15, fontWeight: 700, color: '#1e293b', marginBottom: 8 }}>
                {rec.title}
              </div>

              {/* WHY Callout */}
              <div style={{
                background: 'rgba(254,243,199,0.45)',
                borderLeft: '4px solid #f59e0b',
                padding: '10px 14px',
                borderRadius: '0 10px 10px 0',
                fontSize: 12.5,
                color: '#92400e',
                lineHeight: 1.5,
                marginBottom: 16,
              }}>
                <strong>Why recommended:</strong> {rec.reason}
              </div>

              {/* Action Roadmap Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 14, marginBottom: 14 }}>
                {/* Step 1: Resource & Textbook */}
                <div style={{
                  background: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: 12,
                  padding: '12px 14px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 6,
                }}>
                  <div style={{ fontSize: 11, fontWeight: 800, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.4px' }}>
                    📖 1. Authorized Study Resource
                  </div>
                  {rec.resource ? (
                    <div>
                      <div style={{ fontSize: 12.5, fontWeight: 700, color: '#1e293b' }}>
                        {rec.resource.title}
                      </div>
                      <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>
                        {rec.resource.subject ?? 'Curriculum Note'} {rec.resource.module ? `· Module ${rec.resource.module}` : ''}
                      </div>
                      {rec.textbook_evidence && (
                        <div style={{ fontSize: 11.5, color: '#475569', marginTop: 6, fontStyle: 'italic', background: 'white', padding: 8, borderRadius: 8, border: '1px dashed #cbd5e1' }}>
                          "{rec.textbook_evidence.excerpt}"
                          {rec.textbook_evidence.page && <span style={{ fontWeight: 600, color: '#0369a1' }}> (Page {rec.textbook_evidence.page})</span>}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div style={{ fontSize: 12, color: '#94a3b8' }}>
                      Follow syllabus core notes for {rec.topic}.
                    </div>
                  )}
                </div>

                {/* Step 2: Learning Aid / Visualizer */}
                <div style={{
                  background: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: 12,
                  padding: '12px 14px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 6,
                }}>
                  <div style={{ fontSize: 11, fontWeight: 800, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.4px' }}>
                    🛠️ 2. Pedagogical Learning Aid
                  </div>
                  {rec.learning_aid ? (
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <span style={{ fontSize: 12.5, fontWeight: 700, color: '#0f172a' }}>
                          {rec.learning_aid.type.replace(/_/g, ' ')}
                        </span>
                        {rec.learning_aid.has_interactive_visualizer && (
                          <span style={{ fontSize: 10, padding: '2px 6px', borderRadius: 6, background: '#dcfce7', color: '#16a34a', fontWeight: 800 }}>
                            Interactive
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: 12, color: '#475569', marginTop: 4, lineHeight: 1.4 }}>
                        {rec.learning_aid.guidance}
                      </div>
                      {rec.learning_aid.has_interactive_visualizer && (
                        <button
                          onClick={() => onNav('rag')}
                          style={{
                            marginTop: 8,
                            padding: '6px 14px',
                            borderRadius: 8,
                            border: 'none',
                            background: 'linear-gradient(135deg,#06b6d4,#6366f1)',
                            color: 'white',
                            fontSize: 11.5,
                            fontWeight: 700,
                            cursor: 'pointer',
                          }}
                        >
                          Launch Interactive Visualizer →
                        </button>
                      )}
                    </div>
                  ) : (
                    <div style={{ fontSize: 12, color: '#94a3b8' }}>
                      Standard conceptual breakdown.
                    </div>
                  )}
                </div>

                {/* Step 3: Practice Action */}
                <div style={{
                  background: '#f8fafc',
                  border: '1px solid #e2e8f0',
                  borderRadius: 12,
                  padding: '12px 14px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 6,
                }}>
                  <div style={{ fontSize: 11, fontWeight: 800, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.4px' }}>
                    ✍️ 3. Practice Question
                  </div>
                  {rec.practice_question ? (
                    <div>
                      <div style={{ fontSize: 12, fontWeight: 600, color: '#1e293b', lineHeight: 1.4 }}>
                        {rec.practice_question.question}
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginTop: 8 }}>
                        <span style={{ fontSize: 11, color: '#6366f1', fontWeight: 700 }}>
                          {rec.practice_question.marks} Marks · {rec.practice_question.question_type}
                        </span>
                        <button
                          onClick={() => onNav('testgen')}
                          style={{
                            marginLeft: 'auto',
                            padding: '5px 12px',
                            borderRadius: 8,
                            border: '1px solid #cbd5e1',
                            background: 'white',
                            color: '#334155',
                            fontSize: 11,
                            fontWeight: 700,
                            cursor: 'pointer',
                          }}
                        >
                          Practice Now ↗
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div style={{ fontSize: 12, color: '#94a3b8' }}>
                      Take standard topic assessment.
                    </div>
                  )}
                </div>
              </div>

              {/* Expected Outcome */}
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11.5, color: '#059669', fontWeight: 600 }}>
                <span>🎯</span> Expected Outcome: {rec.expected_outcome}
              </div>
            </div>
          ))}
        </div>
      )}
    </GCard>
  )
}

// ---------------------------------------------------------------------------
// Phase 33 — Performance Intelligence Section
// ---------------------------------------------------------------------------

function TrendBadge({ trend }: { trend: string }) {
  const cfg: Record<string, { bg: string; color: string; icon: string; label: string }> = {
    improving:          { bg: '#dcfce7', color: '#15803d', icon: '📈', label: 'Improving' },
    stable:             { bg: '#f1f5f9', color: '#475569', icon: '➡️', label: 'Stable' },
    declining:          { bg: '#fee2e2', color: '#b91c1c', icon: '📉', label: 'Needs attention' },
    insufficient_data:  { bg: '#fef9c3', color: '#854d0e', icon: '⏳', label: 'Insufficient data' },
  }
  const c = cfg[trend] ?? cfg['stable']
  return (
    <span style={{ display:'inline-flex', alignItems:'center', gap:4, padding:'2px 10px', borderRadius:20, background:c.bg, color:c.color, fontSize:12, fontWeight:700 }}>
      {c.icon} {c.label}
    </span>
  )
}

function MetricTile({ label, value, note, color = '#6366f1' }: { label: string; value: string; note?: string; color?: string }) {
  return (
    <div style={{ background:'#f8fafc', borderRadius:12, padding:'14px 16px', border:'1px solid #e2e8f0' }}>
      <div style={{ fontSize:11, fontWeight:700, color:'#94a3b8', textTransform:'uppercase', letterSpacing:'.4px', marginBottom:4 }}>{label}</div>
      <div style={{ fontSize:22, fontWeight:800, color, letterSpacing:'-0.5px' }}>{value}</div>
      {note && <div style={{ fontSize:11, color:'#94a3b8', marginTop:3 }}>{note}</div>}
    </div>
  )
}

function StrengthChip({ label, kind }: { label: string; kind: 'strong' | 'weak' }) {
  const strong = kind === 'strong'
  return (
    <span style={{
      display:'inline-block', padding:'3px 10px', borderRadius:20, fontSize:11, fontWeight:700,
      background: strong ? '#dcfce7' : '#fee2e2',
      color:      strong ? '#15803d' : '#b91c1c',
      border:     strong ? '1px solid #bbf7d0' : '1px solid #fecaca',
    }}>
      {strong ? '✓' : '⚠'} {label}
    </span>
  )
}

function PerformanceIntelligenceSection({
  state,
  onRetry,
}: {
  state: AsyncState<StudentPerformanceProfile>
  onRetry: () => void
}) {
  if (state.status === 'idle') return null

  if (state.status === 'loading') {
    return (
      <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
        <CardTitle emoji="🧠">Performance Intelligence Profile</CardTitle>
        <SkeletonCard />
      </GCard>
    )
  }

  if (state.status === 'error') {
    return (
      <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
        <CardTitle emoji="🧠">Performance Intelligence Profile</CardTitle>
        <div style={{ color: '#ef4444', fontSize: 13 }}>
          Could not load performance profile.
          <button onClick={onRetry} style={{ marginLeft: 10, fontSize: 12, color: '#6366f1', background: 'none', border: 'none', cursor: 'pointer', textDecoration: 'underline' }}>Retry</button>
        </div>
      </GCard>
    )
  }

  const p = state.data

  const fmt = (v: number | null, suffix = '%') =>
    v === null ? <span style={{ color: '#94a3b8', fontSize: 14 }}>—</span> : `${v.toFixed(1)}${suffix}`

  return (
    <GCard style={{ gridColumn: 'span 12', padding: 28 }}>
      {/* Header row */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20, flexWrap: 'wrap', gap: 10 }}>
        <div>
          <CardTitle emoji="🧠">Performance Intelligence Profile</CardTitle>
          <div style={{ fontSize: 12, color: '#64748b', marginTop: -8 }}>
            {p.data_availability === 'none'
              ? 'No evaluation attempts found. Complete a mock exam to see your profile.'
              : p.data_availability === 'limited'
              ? `Based on ${p.total_attempts} evaluation attempt${p.total_attempts !== 1 ? 's' : ''} — limited data.`
              : `Based on ${p.total_attempts} evaluation attempts.`}
          </div>
        </div>
        <TrendBadge trend={p.improvement_trend} />
      </div>

      {p.data_availability === 'none' ? (
        <div style={{ padding: '32px 0', textAlign: 'center', color: '#94a3b8' }}>
          <div style={{ fontSize: 36, marginBottom: 10 }}>📝</div>
          <div style={{ fontSize: 14, fontWeight: 600 }}>No performance data yet</div>
          <div style={{ fontSize: 12, marginTop: 6 }}>Take a mock exam and submit an answer evaluation to start building your profile.</div>
        </div>
      ) : (
        <>
          {/* Metric tiles */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: 12, marginBottom: 20 }}>
            <MetricTile
              label="Overall Score"
              value={p.overall_performance_score !== null ? `${p.overall_performance_score.toFixed(1)}%` : '—'}
              note={p.overall_performance_score !== null ? 'All-time marks obtained / total' : 'No data'}
              color="#6366f1"
            />
            <MetricTile
              label="Recent Score"
              value={p.recent_performance_score !== null ? `${p.recent_performance_score.toFixed(1)}%` : '—'}
              note={`Last ${Math.min(3, p.total_attempts)} attempt${p.total_attempts !== 1 ? 's' : ''}`}
              color="#06b6d4"
            />
            <MetricTile
              label="Avg Mock Score"
              value={p.average_mock_score !== null ? `${p.average_mock_score.toFixed(1)}%` : '—'}
              note="Mean of per-attempt scores"
              color="#8b5cf6"
            />
            <MetricTile
              label="Consistency"
              value={p.consistency_score !== null ? `${p.consistency_score.toFixed(1)}%` : '—'}
              note={p.consistency_score !== null ? '100 − score std deviation' : '≥2 attempts needed'}
              color="#10b981"
            />
            {p.scheme_alignment_score !== null && (
              <MetricTile
                label="Scheme Alignment"
                value={`${p.scheme_alignment_score.toFixed(1)}%`}
                note="Avg evaluation coverage"
                color="#f59e0b"
              />
            )}
          </div>

          {/* Trend explanation */}
          <div style={{ background: '#f8fafc', borderRadius: 10, padding: '10px 14px', fontSize: 12, color: '#475569', marginBottom: 20, borderLeft: '3px solid #6366f1' }}>
            {p.improvement_trend_explanation}
          </div>

          {/* Strong/Weak areas */}
          {(p.strong_areas.length > 0 || p.areas_needing_attention.length > 0) && (
            <div style={{ display: 'flex', gap: 24, flexWrap: 'wrap', marginBottom: 16 }}>
              {p.strong_areas.length > 0 && (
                <div>
                  <div style={{ fontSize: 11, fontWeight: 700, color: '#15803d', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 6 }}>Strong Areas</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                    {p.strong_areas.slice(0, 5).map(t => <StrengthChip key={t} label={t} kind="strong" />)}
                  </div>
                </div>
              )}
              {p.areas_needing_attention.length > 0 && (
                <div>
                  <div style={{ fontSize: 11, fontWeight: 700, color: '#b91c1c', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 6 }}>Areas Needing Attention</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                    {p.areas_needing_attention.slice(0, 5).map(t => <StrengthChip key={t} label={t} kind="weak" />)}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Topic performance table */}
          {p.topic_performance.length > 0 && (
            <div>
              <div style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '.3px', marginBottom: 8 }}>Topic Breakdown</div>
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
                  <thead>
                    <tr style={{ background: '#f1f5f9' }}>
                      {['Topic', 'Attempts', 'Accuracy', 'Strength', 'Trend'].map(h => (
                        <th key={h} style={{ padding: '8px 12px', textAlign: 'left', fontWeight: 700, color: '#475569', fontSize: 11, letterSpacing: '.2px' }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {p.topic_performance.slice(0, 10).map((t, i) => (
                      <tr key={t.topic} style={{ background: i % 2 === 0 ? '#fff' : '#f8fafc', borderBottom: '1px solid #e2e8f0' }}>
                        <td style={{ padding: '8px 12px', fontWeight: 600, color: '#0f172a' }}>{t.topic}</td>
                        <td style={{ padding: '8px 12px', color: '#64748b' }}>{t.attempts}</td>
                        <td style={{ padding: '8px 12px', fontWeight: 700, color: t.accuracy_percentage !== null ? (t.accuracy_percentage >= 75 ? '#15803d' : t.accuracy_percentage >= 50 ? '#d97706' : '#b91c1c') : '#94a3b8' }}>
                          {t.accuracy_percentage !== null ? `${t.accuracy_percentage.toFixed(1)}%` : '—'}
                        </td>
                        <td style={{ padding: '8px 12px' }}>
                          <span style={{
                            display:'inline-block', padding:'2px 8px', borderRadius:10, fontSize:10, fontWeight:700,
                            background: t.strength_indicator === 'strong' ? '#dcfce7' : t.strength_indicator === 'moderate' ? '#fef9c3' : t.strength_indicator === 'weak' ? '#fee2e2' : '#f1f5f9',
                            color:      t.strength_indicator === 'strong' ? '#15803d' : t.strength_indicator === 'moderate' ? '#854d0e' : t.strength_indicator === 'weak' ? '#b91c1c' : '#475569',
                          }}>
                            {t.strength_indicator.replace('_', ' ')}
                          </span>
                        </td>
                        <td style={{ padding: '8px 12px', color: '#64748b', fontSize: 11 }}>
                          {t.trend ? { improving: '📈', stable: '➡️', declining: '📉' }[t.trend] ?? '—' : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </GCard>
  )
}


export default function StudentDashboardPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()

  // ── Async states ────────────────────────────────────────────────────────────
  const [perfState,   setPerfState]   = useState<AsyncState<PerformanceSummary>>({ status: 'idle' })
  const [readyState,  setReadyState]  = useState<AsyncState<ExamReadiness>>({ status: 'idle' })
  const [recState,    setRecState]    = useState<AsyncState<AdaptiveRecommendations>>({ status: 'idle' })
  const [revState,    setRevState]    = useState<AsyncState<FinalRevision>>({ status: 'idle' })
  const [docsState,   setDocsState]   = useState<AsyncState<DocumentList>>({ status: 'idle' })
  const [docCount,    setDocCount]    = useState(0)
  const [intelState,  setIntelState]  = useState<AsyncState<StudentPerformanceProfile>>({ status: 'idle' })
  const [learnerState, setLearnerState] = useState<AsyncState<LearnerProfile>>({ status: 'idle' })
  const [gapsState,    setGapsState]    = useState<AsyncState<StudentLearningGapsResponse>>({ status: 'idle' })
  const [recsState,    setRecsState]    = useState<AsyncState<StudentRecommendationsResponse>>({ status: 'idle' })
  const [unreadAlertsCount, setUnreadAlertsCount] = useState<number>(0)

  // ── Fetch helpers ───────────────────────────────────────────────────────────
  const fetchNotificationCount = useCallback(async () => {
    try {
      const res = await getUnreadNotificationCount()
      setUnreadAlertsCount(res.unread_count || 0)
    } catch {
      // Gracefully silent if endpoint is unavailable
    }
  }, [])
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

  const fetchIntelProfile = useCallback(async () => {
    setIntelState({ status: 'loading' })
    try {
      const data = await getPerformanceProfile()
      setIntelState({ status: 'success', data })
    } catch (e) {
      if ((e instanceof Error) && (e.message.includes('__401__') || e.message.includes('__403__'))) {
        setIntelState({ status: 'idle' })
      } else {
        setIntelState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
      }
    }
  }, [])

  const fetchLearnerProfile = useCallback(async () => {
    setLearnerState({ status: 'loading' })
    try {
      const data = await getLearnerProfile()
      setLearnerState({ status: 'success', data })
    } catch (e) {
      if ((e instanceof Error) && (e.message.includes('__401__') || e.message.includes('__403__'))) {
        setLearnerState({ status: 'idle' })
      } else {
        setLearnerState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
      }
    }
  }, [])

  const fetchLearningGaps = useCallback(async () => {
    setGapsState({ status: 'loading' })
    try {
      const data = await getLearningGaps()
      setGapsState({ status: 'success', data })
    } catch (e) {
      if ((e instanceof Error) && (e.message.includes('__401__') || e.message.includes('__403__'))) {
        setGapsState({ status: 'idle' })
      } else {
        setGapsState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
      }
    }
  }, [])

  const fetchPersonalizedRecs = useCallback(async () => {
    setRecsState({ status: 'loading' })
    try {
      const data = await getPersonalizedRecommendations()
      setRecsState({ status: 'success', data })
    } catch (e) {
      if ((e instanceof Error) && (e.message.includes('__401__') || e.message.includes('__403__'))) {
        setRecsState({ status: 'idle' })
      } else {
        setRecsState({ status: 'error', message: (e instanceof Error ? e.message : 'Failed') })
      }
    }
  }, [])

  // ── Initial load ────────────────────────────────────────────────────────────
  useEffect(() => {
    fetchDocuments()
    fetchPerformance()
    fetchReadiness()
    fetchRecommendations()
    fetchRevision()
    fetchIntelProfile()
    fetchLearnerProfile()
    fetchLearningGaps()
    fetchPersonalizedRecs()
    fetchNotificationCount()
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

        {/* ─── Academic Alert Summary Card (Phase 42/43 Polish) ─── */}
        <GCard style={{
          gridColumn: 'span 12',
          padding: '16px 20px',
          background: unreadAlertsCount > 0
            ? 'linear-gradient(135deg, rgba(238,242,255,0.95), rgba(245,243,255,0.95))'
            : 'linear-gradient(135deg, rgba(248,250,252,0.95), rgba(255,255,255,0.95))',
          border: unreadAlertsCount > 0 ? '1px solid rgba(99,102,241,0.25)' : '1px solid #e2e8f0',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 14,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <div style={{
              width: 42,
              height: 42,
              borderRadius: 12,
              background: unreadAlertsCount > 0 ? '#4f46e5' : '#f1f5f9',
              color: unreadAlertsCount > 0 ? 'white' : '#64748b',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: 20,
              flexShrink: 0,
            }}>
              🔔
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{ fontWeight: 800, fontSize: 14, color: '#0f172a' }}>
                  Academic Alerts & Guidance
                </span>
                {unreadAlertsCount > 0 ? (
                  <span style={{
                    padding: '2px 8px',
                    borderRadius: 12,
                    background: '#ef4444',
                    color: 'white',
                    fontSize: 11,
                    fontWeight: 800,
                  }}>
                    {unreadAlertsCount} NEW
                  </span>
                ) : (
                  <span style={{
                    padding: '2px 8px',
                    borderRadius: 12,
                    background: '#dcfce7',
                    color: '#15803d',
                    fontSize: 11,
                    fontWeight: 700,
                  }}>
                    Up to date
                  </span>
                )}
              </div>
              <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 3 }}>
                {unreadAlertsCount > 0
                  ? `You have ${unreadAlertsCount} unread academic update${unreadAlertsCount > 1 ? 's' : ''} regarding your progress, study recommendations, or faculty feedback.`
                  : 'All academic notifications and faculty guidance items have been reviewed.'}
              </div>
            </div>
          </div>
          <button
            id="student-view-alerts-btn"
            onClick={() => onNav('notifications')}
            style={{
              padding: '9px 18px',
              borderRadius: 10,
              border: 'none',
              background: unreadAlertsCount > 0 ? '#4f46e5' : '#334155',
              color: 'white',
              fontSize: 12.5,
              fontWeight: 700,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              boxShadow: unreadAlertsCount > 0 ? '0 2px 10px rgba(79,70,229,0.25)' : 'none',
              transition: 'all 0.15s',
            }}
          >
            <span>🔔 View Academic Alerts</span>
            {unreadAlertsCount > 0 && <span>({unreadAlertsCount})</span>}
            <span>→</span>
          </button>
        </GCard>

        {/* ─── Quick Jump Anchor Bar (Phase 43 Polish) ─── */}
        <div style={{
          gridColumn: 'span 12',
          display: 'flex',
          gap: 8,
          flexWrap: 'wrap',
          alignItems: 'center',
          background: 'rgba(255, 255, 255, 0.85)',
          backdropFilter: 'blur(12px)',
          padding: '8px 14px',
          borderRadius: 14,
          border: '1px solid #e2e8f0',
        }}>
          <span style={{ fontSize: 11, fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px', marginRight: 4 }}>
            Quick Jump:
          </span>
          {[
            { id: 'student-learner-profile', label: '🎓 Learner Profile' },
            { id: 'student-gaps', label: '💡 Learning Gaps' },
            { id: 'student-learning-plan', label: '🎯 Learning Plan' },
            { id: 'student-perf-intel', label: '🧠 Performance' },
            { id: 'student-readiness', label: '📈 Exam Readiness' },
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => {
                const el = document.getElementById(item.id)
                if (el) el.scrollIntoView({ behavior: 'smooth' })
              }}
              style={{
                padding: '5px 12px',
                borderRadius: 8,
                border: '1px solid #e2e8f0',
                background: 'white',
                color: '#334155',
                fontSize: 12,
                fontWeight: 600,
                cursor: 'pointer',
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

        {/* Explainable Learner Profile — Phase 34, full width */}
        <div id="student-learner-profile" style={{ gridColumn: 'span 12', display: 'contents' }}>
          <LearnerProfileSection state={learnerState} onRetry={fetchLearnerProfile} />
        </div>

        {/* Identified Learning Needs & Gaps — Phase 35, full width */}
        <div id="student-gaps" style={{ gridColumn: 'span 12', display: 'contents' }}>
          <LearningGapsSection state={gapsState} onRetry={fetchLearningGaps} />
        </div>

        {/* Personalized Learning Plan & Training Engine — Phase 36, full width */}
        <div id="student-learning-plan" style={{ gridColumn: 'span 12', display: 'contents' }}>
          <PersonalizedLearningSection state={recsState} onRetry={fetchPersonalizedRecs} onNav={onNav} />
        </div>

        {/* Performance Intelligence — Phase 33, full width */}
        <div id="student-perf-intel" style={{ gridColumn: 'span 12', display: 'contents' }}>
          <PerformanceIntelligenceSection state={intelState} onRetry={fetchIntelProfile} />
        </div>

        {/* Performance — 6 cols */}
        <PerformanceSection state={perfState} onRetry={fetchPerformance} onNav={onNav} />

        {/* Exam Readiness — 6 cols */}
        <div id="student-readiness" style={{ gridColumn: 'span 6', display: 'contents' }}>
          <ReadinessSection state={readyState} onRetry={fetchReadiness} onNav={onNav} />
        </div>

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
