import { useState } from 'react'
import { AppShell } from '../components/AppShell'

type NavFn = (p: string) => void

const QUESTIONS = [
  { no: 1, q: 'What is a deadlock in OS?', your: 'A', correct: 'A', status: 'correct' },
  { no: 2, q: 'Which scheduling algo is non-preemptive?', your: 'B', correct: 'B', status: 'correct' },
  { no: 3, q: 'What is thrashing?', your: 'C', correct: 'A', status: 'wrong' },
  { no: 4, q: 'Define page fault.', your: 'D', correct: 'D', status: 'correct' },
  { no: 5, q: 'Banker\'s algorithm solves?', your: 'A', correct: 'B', status: 'wrong' },
  { no: 6, q: 'Which is a real-time OS?', your: 'C', correct: 'C', status: 'correct' },
  { no: 7, q: 'Semaphore is used for?', your: 'B', correct: 'B', status: 'correct' },
  { no: 8, q: 'What is spooling?', your: 'A', correct: 'D', status: 'wrong' },
  { no: 9, q: 'LRU stands for?', your: 'C', correct: 'C', status: 'correct' },
  { no: 10, q: 'What is a kernel?', your: 'B', correct: 'B', status: 'correct' },
]

function ScoreRing({ score, total }: { score: number; total: number }) {
  const pct = score / total
  const r = 88
  const circ = 2 * Math.PI * r
  const dash = circ * pct
  const gap  = circ - dash

  const grade = pct >= 0.9 ? 'A+' : pct >= 0.8 ? 'A' : pct >= 0.7 ? 'B+' : pct >= 0.6 ? 'B' : 'C'
  const color = pct >= 0.8 ? ['#06b6d4','#22c55e'] : pct >= 0.6 ? ['#3b82f6','#06b6d4'] : ['#f59e0b','#ef4444']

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
        {/* Track */}
        <circle cx="110" cy="110" r={r} fill="none" stroke="rgba(226,232,240,.7)" strokeWidth="14" />
        {/* Progress */}
        <circle cx="110" cy="110" r={r} fill="none" stroke="url(#ringGrad)" strokeWidth="14"
          strokeDasharray={`${dash} ${gap}`} strokeLinecap="round" filter="url(#glow)"
          style={{ transition: 'stroke-dasharray 1.2s cubic-bezier(.4,0,.2,1)' }} />
        {/* Inner glow ring */}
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

const STAT_CARDS = [
  { label: 'Correct',   value: '7',     sub: 'answers',      icon: '✅', bg: 'rgba(34,197,94,.08)',   border: 'rgba(34,197,94,.25)',   txt: '#16a34a' },
  { label: 'Wrong',     value: '3',     sub: 'answers',      icon: '❌', bg: 'rgba(239,68,68,.07)',   border: 'rgba(239,68,68,.22)',   txt: '#dc2626' },
  { label: 'Accuracy',  value: '70%',   sub: 'precision',    icon: '🎯', bg: 'rgba(99,102,241,.08)',  border: 'rgba(99,102,241,.25)',  txt: '#6366f1' },
  { label: 'Time Taken',value: '14:32', sub: 'of 20:00',     icon: '⏱️', bg: 'rgba(6,182,212,.08)',   border: 'rgba(6,182,212,.25)',   txt: '#0891b2' },
  { label: 'Your Rank', value: '#3',    sub: 'in class',     icon: '🏅', bg: 'rgba(245,158,11,.08)',  border: 'rgba(245,158,11,.25)',  txt: '#d97706' },
]

export default function TestResultsPage({ onNav }: { onNav: NavFn }) {
  const [tab, setTab] = useState<'review' | 'analytics'>('analytics')
  const correct = QUESTIONS.filter(q => q.status === 'correct').length
  const total   = QUESTIONS.length

  return (
    <AppShell active="testgen" onNav={onNav} title="Test Results">
      {/* Ambient background blobs */}
      <div style={{ position: 'fixed', top: 60, right: -100, width: 480, height: 480, background: 'radial-gradient(circle,rgba(99,102,241,.07),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />
      <div style={{ position: 'fixed', bottom: 0, left: 100, width: 360, height: 360, background: 'radial-gradient(circle,rgba(6,182,212,.06),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />

      <div style={{ position: 'relative', zIndex: 1, maxWidth: 1100, margin: '0 auto' }}>

        {/* ── HERO SCORE ROW ── */}
        <div style={{ display: 'flex', gap: 20, marginBottom: 20, alignItems: 'stretch' }}>

          {/* Score card */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 24, padding: '32px 36px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16, boxShadow: '0 8px 40px rgba(99,102,241,.1)', flexShrink: 0, minWidth: 280 }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.6px', textTransform: 'uppercase', marginBottom: 4 }}>Operating Systems · Unit 2</div>
            <ScoreRing score={correct} total={total} />
            <div style={{ textAlign: 'center' }}>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>Excellent Performance! 🎉</div>
              <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 4 }}>You outperformed 68% of your peers</div>
            </div>
          </div>

          {/* Stat cards grid */}
          <div style={{ flex: 1, display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14 }}>
            {STAT_CARDS.map(s => (
              <div key={s.label} style={{ background: s.bg, border: `1.5px solid ${s.border}`, borderRadius: 18, padding: '18px 20px', display: 'flex', flexDirection: 'column', gap: 6, backdropFilter: 'blur(16px)' }}>
                <div style={{ fontSize: 22 }}>{s.icon}</div>
                <div style={{ fontSize: 28, fontWeight: 900, color: s.txt, letterSpacing: '-1px', lineHeight: 1 }}>{s.value}</div>
                <div style={{ fontSize: 11.5, fontWeight: 700, color: '#374151', textTransform: 'uppercase', letterSpacing: '0.4px' }}>{s.label}</div>
                <div style={{ fontSize: 11, color: '#94a3b8' }}>{s.sub}</div>
              </div>
            ))}
            {/* Rank card spans full width */}
            <div style={{ background: 'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))', border: '1.5px solid rgba(99,102,241,.22)', borderRadius: 18, padding: '18px 20px', display: 'flex', alignItems: 'center', gap: 14, gridColumn: '1 / -1', backdropFilter: 'blur(16px)' }}>
              <div style={{ fontSize: 32 }}>📊</div>
              <div>
                <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a' }}>AI Performance Insight</div>
                <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 3 }}>Your weak area: <strong style={{ color: '#6366f1' }}>Deadlock Prevention</strong> — focus on Banker's Algorithm for the next test.</div>
              </div>
              <button onClick={() => onNav('rag')} style={{ marginLeft: 'auto', padding: '8px 18px', borderRadius: 11, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 12.5, fontWeight: 700, fontFamily: 'Inter,sans-serif', whiteSpace: 'nowrap', boxShadow: '0 4px 14px rgba(99,102,241,.32)' }}>Study Now →</button>
            </div>
          </div>
        </div>

        {/* ── TABS ── */}
        <div style={{ display: 'flex', gap: 4, marginBottom: 16, background: 'rgba(255,255,255,.7)', backdropFilter: 'blur(16px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 14, padding: 5, width: 'fit-content' }}>
          {(['analytics','review'] as const).map(t => (
            <button key={t} onClick={() => setTab(t)}
              style={{ padding: '8px 22px', borderRadius: 10, border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif', fontSize: 13, fontWeight: 600, transition: 'all .2s', background: tab === t ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : 'transparent', color: tab === t ? 'white' : '#64748b', boxShadow: tab === t ? '0 3px 12px rgba(99,102,241,.32)' : 'none' }}>
              {t === 'analytics' ? '📊 Analytics' : '📋 Review Answers'}
            </button>
          ))}
        </div>

        {tab === 'analytics' && (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>

            {/* Subject breakdown */}
            <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '22px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>Topic Breakdown</div>
              {[
                { topic: 'Process Management', correct: 3, total: 3, pct: 100 },
                { topic: 'Memory Management', correct: 2, total: 3, pct: 67 },
                { topic: 'Deadlock',           correct: 1, total: 2, pct: 50 },
                { topic: 'File Systems',       correct: 1, total: 2, pct: 50 },
              ].map(t => (
                <div key={t.topic} style={{ marginBottom: 14 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6, fontSize: 13 }}>
                    <span style={{ fontWeight: 600, color: '#374151' }}>{t.topic}</span>
                    <span style={{ color: t.pct >= 80 ? '#16a34a' : t.pct >= 60 ? '#d97706' : '#dc2626', fontWeight: 700 }}>{t.correct}/{t.total}</span>
                  </div>
                  <div style={{ height: 7, borderRadius: 10, background: '#f1f5f9', overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: `${t.pct}%`, borderRadius: 10, background: t.pct >= 80 ? 'linear-gradient(90deg,#22c55e,#06b6d4)' : t.pct >= 60 ? 'linear-gradient(90deg,#f59e0b,#06b6d4)' : 'linear-gradient(90deg,#ef4444,#f59e0b)', transition: 'width 1s ease' }} />
                  </div>
                </div>
              ))}
            </div>

            {/* Time analysis */}
            <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '22px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>Time per Question</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {[87, 62, 134, 45, 210, 55, 90, 180, 48, 77].map((sec, i) => (
                  <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <span style={{ fontSize: 12, color: '#94a3b8', fontWeight: 600, width: 20, textAlign: 'right' }}>Q{i + 1}</span>
                    <div style={{ flex: 1, height: 8, borderRadius: 10, background: '#f1f5f9', overflow: 'hidden' }}>
                      <div style={{ height: '100%', width: `${(sec / 220) * 100}%`, borderRadius: 10, background: QUESTIONS[i].status === 'correct' ? 'linear-gradient(90deg,#06b6d4,#22c55e)' : 'linear-gradient(90deg,#f59e0b,#ef4444)' }} />
                    </div>
                    <span style={{ fontSize: 11.5, color: '#64748b', width: 34, fontWeight: 600 }}>{sec}s</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Comparison */}
            <div style={{ background: 'linear-gradient(135deg,rgba(6,182,212,.06),rgba(99,102,241,.08))', backdropFilter: 'blur(24px)', border: '1.5px solid rgba(99,102,241,.2)', borderRadius: 20, padding: '22px 24px' }}>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>Class Comparison</div>
              <div style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'flex-end', height: 100, gap: 12 }}>
                {[
                  { label: 'Top', val: 95, color: '#22c55e' },
                  { label: 'You', val: 70, color: '#6366f1', highlight: true },
                  { label: 'Avg', val: 58, color: '#94a3b8' },
                  { label: 'Low', val: 32, color: '#ef4444' },
                ].map(b => (
                  <div key={b.label} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, flex: 1 }}>
                    <span style={{ fontSize: 12, fontWeight: 700, color: b.color }}>{b.val}%</span>
                    <div style={{ width: '100%', height: b.val, background: b.highlight ? 'linear-gradient(180deg,#06b6d4,#6366f1)' : b.color, borderRadius: '6px 6px 0 0', opacity: b.highlight ? 1 : 0.55, boxShadow: b.highlight ? '0 -4px 16px rgba(99,102,241,.35)' : 'none' }} />
                    <span style={{ fontSize: 11, color: '#64748b', fontWeight: 600 }}>{b.label}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* AI recommendations */}
            <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '22px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 16 }}>🤖 AI Recommendations</div>
              {[
                { icon: '📚', title: 'Review Deadlock Chapter', sub: 'Focus: Banker\'s Algorithm, RAG detection', priority: 'High' },
                { icon: '🧪', title: 'Retake Memory Module Quiz', sub: 'Score was 67% — target 85%+', priority: 'Medium' },
                { icon: '🎯', title: 'Strong in Process Mgmt', sub: 'Maintain this with weekly practice', priority: 'Keep Up' },
              ].map((r, i) => (
                <div key={i} style={{ display: 'flex', gap: 12, padding: '11px 0', borderBottom: i < 2 ? '1px solid rgba(226,232,240,.6)' : 'none' }}>
                  <span style={{ fontSize: 20 }}>{r.icon}</span>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: '#0f172a' }}>{r.title}</div>
                    <div style={{ fontSize: 11.5, color: '#94a3b8', marginTop: 2 }}>{r.sub}</div>
                  </div>
                  <span style={{ padding: '3px 10px', borderRadius: 20, fontSize: 11, fontWeight: 700, background: r.priority === 'High' ? 'rgba(239,68,68,.1)' : r.priority === 'Medium' ? 'rgba(245,158,11,.1)' : 'rgba(34,197,94,.1)', color: r.priority === 'High' ? '#dc2626' : r.priority === 'Medium' ? '#d97706' : '#16a34a', alignSelf: 'flex-start', whiteSpace: 'nowrap' }}>{r.priority}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === 'review' && (
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, overflow: 'hidden', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
            <div style={{ padding: '16px 24px', borderBottom: '1px solid rgba(226,232,240,.6)', display: 'flex', gap: 14, alignItems: 'center' }}>
              <div style={{ display: 'flex', gap: 8 }}>
                {[['All', '#6366f1'], ['Correct ✅', '#22c55e'], ['Wrong ❌', '#ef4444']].map(([l, c]) => (
                  <button key={l} style={{ padding: '5px 14px', borderRadius: 20, border: `1.5px solid ${c}22`, background: `${c}11`, color: c, fontSize: 12, fontWeight: 700, cursor: 'pointer', fontFamily: 'Inter,sans-serif' }}>{l}</button>
                ))}
              </div>
              <span style={{ marginLeft: 'auto', fontSize: 12.5, color: '#94a3b8' }}>10 questions · 14m 32s</span>
            </div>
            {QUESTIONS.map((q, i) => (
              <div key={q.no} style={{ padding: '16px 24px', borderBottom: i < QUESTIONS.length - 1 ? '1px solid rgba(226,232,240,.5)' : 'none', display: 'flex', gap: 16, alignItems: 'flex-start', background: q.status === 'wrong' ? 'rgba(239,68,68,.025)' : 'transparent' }}>
                <div style={{ width: 28, height: 28, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, fontWeight: 700, flexShrink: 0, background: q.status === 'correct' ? 'rgba(34,197,94,.15)' : 'rgba(239,68,68,.15)', color: q.status === 'correct' ? '#16a34a' : '#dc2626', border: `1.5px solid ${q.status === 'correct' ? 'rgba(34,197,94,.3)' : 'rgba(239,68,68,.3)'}` }}>
                  {q.no}
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 13.5, fontWeight: 600, color: '#0f172a', marginBottom: 8 }}>{q.q}</div>
                  <div style={{ display: 'flex', gap: 12 }}>
                    <span style={{ padding: '3px 12px', borderRadius: 8, background: 'rgba(99,102,241,.1)', border: '1.5px solid rgba(99,102,241,.25)', fontSize: 12, fontWeight: 700, color: '#6366f1' }}>Your: {q.your}</span>
                    {q.status === 'wrong' && <span style={{ padding: '3px 12px', borderRadius: 8, background: 'rgba(34,197,94,.1)', border: '1.5px solid rgba(34,197,94,.25)', fontSize: 12, fontWeight: 700, color: '#16a34a' }}>Correct: {q.correct}</span>}
                  </div>
                </div>
                <div style={{ fontSize: 18 }}>{q.status === 'correct' ? '✅' : '❌'}</div>
              </div>
            ))}
          </div>
        )}

        {/* ── ACTION BUTTONS ── */}
        <div style={{ display: 'flex', gap: 12, justifyContent: 'center', marginTop: 22 }}>
          {[
            { label: '🔄 Retake Test',     action: () => onNav('testgen'),    outline: true },
            { label: '📥 Download Report', action: () => {},                  outline: true },
            { label: '🚀 Continue Learning', action: () => onNav('rag'),      outline: false },
          ].map(b => (
            <button key={b.label} onClick={b.action}
              style={{ padding: '12px 26px', borderRadius: 14, border: b.outline ? '1.5px solid rgba(99,102,241,.35)' : 'none', background: b.outline ? 'rgba(255,255,255,.85)' : 'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', color: b.outline ? '#6366f1' : 'white', fontSize: 13.5, fontWeight: 700, cursor: 'pointer', fontFamily: 'Inter,sans-serif', backdropFilter: b.outline ? 'blur(12px)' : 'none', boxShadow: b.outline ? 'none' : '0 6px 22px rgba(99,102,241,.38)', transition: 'all .2s' }}
              onMouseEnter={e => { e.currentTarget.style.transform = 'translateY(-2px)'; e.currentTarget.style.boxShadow = b.outline ? '0 4px 20px rgba(99,102,241,.15)' : '0 10px 28px rgba(99,102,241,.45)' }}
              onMouseLeave={e => { e.currentTarget.style.transform = 'translateY(0)'; e.currentTarget.style.boxShadow = b.outline ? 'none' : '0 6px 22px rgba(99,102,241,.38)' }}>
              {b.label}
            </button>
          ))}
        </div>
      </div>
    </AppShell>
  )
}
