import { useState } from 'react'
import { AppShell } from '../components/AppShell'

type NavFn = (p: string) => void

// ─── Reusable glass card ──────────────────────────────────────────────────────
function GCard({ children, style: s }: { children: React.ReactNode; style?: React.CSSProperties }) {
  return (
    <div style={{ background: 'rgba(255,255,255,.82)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, boxShadow: '0 4px 24px rgba(99,102,241,.07)', ...s }}>
      {children}
    </div>
  )
}

function CardTitle({ children }: { children: React.ReactNode }) {
  return <div style={{ fontSize: 13, fontWeight: 700, color: '#64748b', letterSpacing: '.3px', textTransform: 'uppercase', marginBottom: 14 }}>{children}</div>
}

// ─── Mini bar chart ───────────────────────────────────────────────────────────
function MiniBar({ values, color }: { values: number[]; color: string }) {
  const max = Math.max(...values)
  return (
    <div style={{ display: 'flex', alignItems: 'flex-end', gap: 4, height: 44 }}>
      {values.map((v, i) => (
        <div key={i} style={{ flex: 1, background: i === values.length - 1 ? color : `${color}50`, borderRadius: '4px 4px 0 0', height: `${(v / max) * 100}%`, transition: 'height .3s' }} />
      ))}
    </div>
  )
}

// ─── Donut ────────────────────────────────────────────────────────────────────
function Donut({ segments }: { segments: { pct: number; color: string; label: string }[] }) {
  let offset = 0
  const R = 52, C = 2 * Math.PI * R
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
      <svg width="130" height="130" viewBox="0 0 130 130">
        <circle cx="65" cy="65" r={R} fill="none" stroke="rgba(226,232,240,.6)" strokeWidth="14" />
        {segments.map((s, i) => {
          const dash = (s.pct / 100) * C
          const el = (
            <circle key={i} cx="65" cy="65" r={R} fill="none" stroke={s.color} strokeWidth="14"
              strokeDasharray={`${dash} ${C - dash}`} strokeDashoffset={-offset * C / 100}
              strokeLinecap="round" style={{ transition: 'stroke-dasharray .5s' }} />
          )
          offset += s.pct
          return el
        })}
        <text x="65" y="61" textAnchor="middle" fontSize="18" fontWeight="800" fill="#0f172a" fontFamily="Inter">85%</text>
        <text x="65" y="77" textAnchor="middle" fontSize="10" fill="#64748b" fontFamily="Inter">Overall</text>
      </svg>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 7 }}>
        {segments.map(s => (
          <div key={s.label} style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
            <div style={{ width: 9, height: 9, borderRadius: '50%', background: s.color, flexShrink: 0 }} />
            <span style={{ fontSize: 12, color: '#374151', fontWeight: 500 }}>{s.label}</span>
            <span style={{ fontSize: 12, color: '#94a3b8', marginLeft: 'auto' }}>{s.pct}%</span>
          </div>
        ))}
      </div>
    </div>
  )
}

// ─── Performance line chart ───────────────────────────────────────────────────
function PerfChart() {
  const pts = [62, 70, 65, 78, 72, 85, 80, 88, 84, 92, 89, 95]
  const labels = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
  const W = 420, H = 130, pad = 20
  const max = 100, min = 50
  const xs = pts.map((_, i) => pad + (i / (pts.length - 1)) * (W - pad * 2))
  const ys = pts.map(v => H - pad - ((v - min) / (max - min)) * (H - pad * 2))
  const line = xs.map((x, i) => `${i === 0 ? 'M' : 'L'}${x},${ys[i]}`).join(' ')
  const area = `${line} L${xs[xs.length-1]},${H - pad} L${xs[0]},${H - pad} Z`
  return (
    <svg width="100%" viewBox={`0 0 ${W} ${H}`} style={{ overflow: 'visible' }}>
      <defs>
        <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#6366f1" stopOpacity=".25" />
          <stop offset="100%" stopColor="#6366f1" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="lineGrad" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#06b6d4" />
          <stop offset="100%" stopColor="#6366f1" />
        </linearGradient>
      </defs>
      {/* Grid lines */}
      {[60,70,80,90,100].map(v => {
        const y = H - pad - ((v - min) / (max - min)) * (H - pad * 2)
        return (
          <g key={v}>
            <line x1={pad} y1={y} x2={W - pad} y2={y} stroke="rgba(226,232,240,.7)" strokeWidth="1" />
            <text x={pad - 4} y={y + 4} textAnchor="end" fontSize="9" fill="#94a3b8" fontFamily="Inter">{v}</text>
          </g>
        )
      })}
      <path d={area} fill="url(#areaGrad)" />
      <path d={line} fill="none" stroke="url(#lineGrad)" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
      {xs.map((x, i) => (
        <g key={i}>
          <circle cx={x} cy={ys[i]} r="4" fill="white" stroke="#6366f1" strokeWidth="2" />
          <text x={x} y={H - 4} textAnchor="middle" fontSize="9" fill="#94a3b8" fontFamily="Inter">{labels[i]}</text>
        </g>
      ))}
    </svg>
  )
}

// ─── Streak fire ──────────────────────────────────────────────────────────────
function StreakDay({ active, day }: { active: boolean; day: string }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 5 }}>
      <div style={{ width: 34, height: 34, borderRadius: 10, background: active ? 'linear-gradient(135deg,#f59e0b,#ef4444)' : '#f1f5f9', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16, boxShadow: active ? '0 4px 12px rgba(245,158,11,.3)' : 'none' }}>
        {active ? '🔥' : '○'}
      </div>
      <span style={{ fontSize: 10, color: active ? '#f59e0b' : '#94a3b8', fontWeight: active ? 700 : 400 }}>{day}</span>
    </div>
  )
}

const DAYS = [
  { day: 'Mon', active: true }, { day: 'Tue', active: true }, { day: 'Wed', active: true },
  { day: 'Thu', active: true }, { day: 'Fri', active: true }, { day: 'Sat', active: true },
  { day: 'Sun', active: true },
]

const ACTIVITIES = [
  { icon: '🧠', text: 'Completed AI Chatbot session — Deadlock in OS', time: '2h ago', color: '#06b6d4' },
  { icon: '📝', text: 'Generated 10 MCQs — DSA Unit 3: Trees', time: '4h ago', color: '#6366f1' },
  { icon: '📄', text: 'RAG Search — DBMS Indexing Notes', time: '5h ago', color: '#3b82f6' },
  { icon: '📊', text: 'Reviewed Performance Analytics', time: 'Yesterday', color: '#8b5cf6' },
]

const WEAK_SUBJECTS = [
  { name: 'Operating Systems', score: 62, color: '#ef4444' },
  { name: 'Computer Networks', score: 71, color: '#f59e0b' },
  { name: 'Data Structures', score: 75, color: '#06b6d4' },
]

const TODAY_GOALS = [
  { text: 'Finish OS Notes — Unit 4', done: true },
  { text: 'Solve 10 DSA Questions', done: true },
  { text: 'Review DBMS Indexing', done: false },
  { text: 'Take Practice Test', done: false },
  { text: 'Read CN Chapter 5', done: false },
]

export default function DashboardPage({ onNav }: { onNav: NavFn }) {
  const [goals, setGoals] = useState(TODAY_GOALS)

  return (
    <AppShell active="dashboard" onNav={onNav} title="Dashboard">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: 16 }}>

        {/* ── Welcome card ── */}
        <GCard style={{ gridColumn: 'span 8', padding: '22px 26px', background: 'linear-gradient(135deg,#0f172a 0%,#1e1b4b 55%,#0c4a6e 100%)', position: 'relative', overflow: 'hidden' }}>
          <div style={{ position: 'absolute', top: -40, right: -40, width: 200, height: 200, background: 'radial-gradient(circle,rgba(99,102,241,.3),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
          <div style={{ position: 'absolute', bottom: -30, left: '40%', width: 160, height: 160, background: 'radial-gradient(circle,rgba(6,182,212,.2),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
          <div style={{ position: 'relative', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <p style={{ fontSize: 13, color: 'rgba(148,163,184,.8)', marginBottom: 4 }}>Good Morning 🌤️</p>
              <h2 style={{ fontSize: 22, fontWeight: 800, color: '#fff', letterSpacing: '-0.4px', marginBottom: 6 }}>Chandan P R!</h2>
              <p style={{ fontSize: 13.5, color: 'rgba(148,163,184,.85)', marginBottom: 16, lineHeight: 1.6, maxWidth: 340 }}>Let's make today productive. You have <strong style={{ color: '#06b6d4' }}>3 pending goals</strong> and a test in <strong style={{ color: '#a78bfa' }}>2 days</strong>.</p>
              <div style={{ display: 'flex', gap: 10 }}>
                <button onClick={() => onNav('chatbot')} style={{ padding: '9px 18px', borderRadius: 11, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 13, fontWeight: 600, fontFamily: 'Inter,sans-serif' }}>Ask AI ✦</button>
                <button onClick={() => onNav('testgen')} style={{ padding: '9px 18px', borderRadius: 11, border: '1.5px solid rgba(255,255,255,.2)', cursor: 'pointer', background: 'rgba(255,255,255,.08)', color: 'white', fontSize: 13, fontWeight: 600, fontFamily: 'Inter,sans-serif' }}>Generate Test</button>
              </div>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, flexShrink: 0 }}>
              {[{ label: 'SGPA', value: '8.45', color: '#06b6d4' }, { label: 'Rank', value: '#12', color: '#a78bfa' }, { label: 'Streak', value: '7d 🔥', color: '#f59e0b' }].map(s => (
                <div key={s.label} style={{ padding: '8px 16px', borderRadius: 11, background: 'rgba(255,255,255,.09)', border: '1px solid rgba(255,255,255,.14)', textAlign: 'center' }}>
                  <div style={{ fontSize: 17, fontWeight: 800, color: s.color }}>{s.value}</div>
                  <div style={{ fontSize: 10, color: 'rgba(148,163,184,.7)', marginTop: 1 }}>{s.label}</div>
                </div>
              ))}
            </div>
          </div>
        </GCard>

        {/* ── Upcoming tests ── */}
        <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
          <CardTitle>Upcoming Tests 📅</CardTitle>
          {[
            { subject: 'DSA Unit Test 2', date: 'Aug 3, 2026', days: 2, color: '#ef4444' },
            { subject: 'DBMS Mid-Sem', date: 'Aug 10, 2026', days: 9, color: '#f59e0b' },
            { subject: 'OS Internal', date: 'Aug 18, 2026', days: 17, color: '#06b6d4' },
          ].map((t, i) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: i < 2 ? 12 : 0, padding: '10px 12px', borderRadius: 12, background: 'rgba(248,250,252,.8)', border: '1px solid rgba(226,232,240,.7)' }}>
              <div style={{ width: 38, height: 38, borderRadius: 10, background: `${t.color}18`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                <span style={{ fontSize: 13, fontWeight: 800, color: t.color, lineHeight: 1 }}>{t.days}</span>
                <span style={{ fontSize: 9, color: t.color, fontWeight: 600 }}>days</span>
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: 13, fontWeight: 600, color: '#0f172a', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{t.subject}</div>
                <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 1 }}>{t.date}</div>
              </div>
            </div>
          ))}
        </GCard>

        {/* ── Performance graph ── */}
        <GCard style={{ gridColumn: 'span 8', padding: '18px 20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
            <CardTitle>Performance Overview 📈</CardTitle>
            <div style={{ display: 'flex', gap: 6 }}>
              {['6M','1Y','All'].map(t => (
                <button key={t} style={{ padding: '4px 10px', borderRadius: 8, border: '1px solid rgba(226,232,240,.8)', background: t === '1Y' ? 'linear-gradient(135deg,rgba(6,182,212,.12),rgba(99,102,241,.12))' : 'transparent', color: t === '1Y' ? '#6366f1' : '#94a3b8', fontSize: 11, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter,sans-serif' }}>{t}</button>
              ))}
            </div>
          </div>
          <PerfChart />
        </GCard>

        {/* ── Subject donut ── */}
        <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
          <CardTitle>Subject Performance 🎯</CardTitle>
          <Donut segments={[
            { pct: 32, color: '#06b6d4', label: 'DSA' },
            { pct: 24, color: '#6366f1', label: 'DBMS' },
            { pct: 19, color: '#3b82f6', label: 'OS' },
            { pct: 14, color: '#8b5cf6', label: 'CN' },
            { pct: 11, color: '#f59e0b', label: 'Others' },
          ]} />
        </GCard>

        {/* ── Study streak ── */}
        <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 14 }}>
            <CardTitle>Study Streak 🔥</CardTitle>
            <div style={{ padding: '4px 12px', borderRadius: 20, background: 'linear-gradient(135deg,rgba(245,158,11,.15),rgba(239,68,68,.15))', border: '1px solid rgba(245,158,11,.3)' }}>
              <span style={{ fontSize: 12, fontWeight: 700, color: '#f59e0b' }}>7 Days 🔥</span>
            </div>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            {DAYS.map((d, i) => <StreakDay key={i} {...d} />)}
          </div>
          <div style={{ marginTop: 14, padding: '10px 14px', borderRadius: 12, background: 'linear-gradient(135deg,rgba(245,158,11,.08),rgba(239,68,68,.08))', border: '1px solid rgba(245,158,11,.2)', textAlign: 'center' }}>
            <span style={{ fontSize: 13, fontWeight: 600, color: '#92400e' }}>🏆 Best streak ever! Keep going!</span>
          </div>
        </GCard>

        {/* ── AI Suggestion ── */}
        <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
          <CardTitle>AI Suggestion 🤖</CardTitle>
          <div style={{ padding: '14px', borderRadius: 14, background: 'linear-gradient(135deg,rgba(6,182,212,.07),rgba(99,102,241,.07))', border: '1px solid rgba(99,102,241,.15)', marginBottom: 12 }}>
            <div style={{ display: 'flex', gap: 9, alignItems: 'flex-start' }}>
              <div style={{ width: 32, height: 32, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
              </div>
              <div>
                <p style={{ fontSize: 13, color: '#374151', lineHeight: 1.65, fontWeight: 500 }}>Focus more on <strong style={{ color: '#6366f1' }}>Operating Systems</strong> — your weakest subject this semester based on performance history.</p>
              </div>
            </div>
          </div>
          <button onClick={() => onNav('chatbot')} style={{ width: '100%', padding: '10px', borderRadius: 11, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 13, fontWeight: 600, fontFamily: 'Inter,sans-serif' }}>Start Learning →</button>
        </GCard>

        {/* ── Weak subjects ── */}
        <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
          <CardTitle>Needs Attention ⚠️</CardTitle>
          {WEAK_SUBJECTS.map((s, i) => (
            <div key={i} style={{ marginBottom: i < WEAK_SUBJECTS.length - 1 ? 14 : 0 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 5 }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: '#374151' }}>{s.name}</span>
                <span style={{ fontSize: 13, fontWeight: 700, color: s.color }}>{s.score}%</span>
              </div>
              <div style={{ height: 7, borderRadius: 4, background: '#f1f5f9', overflow: 'hidden' }}>
                <div style={{ height: '100%', width: `${s.score}%`, background: `linear-gradient(90deg,${s.color},${s.color}99)`, borderRadius: 4, transition: 'width .5s' }} />
              </div>
            </div>
          ))}
          <div style={{ marginTop: 14 }}>
            <MiniBar values={[62, 55, 70, 65, 71, 68, 75]} color="#6366f1" />
            <div style={{ fontSize: 11, color: '#94a3b8', textAlign: 'center', marginTop: 4 }}>Weekly study time (hrs)</div>
          </div>
        </GCard>

        {/* ── Today's Goals ── */}
        <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
            <CardTitle>Today's Goal 🎯</CardTitle>
            <span style={{ fontSize: 12, color: '#6366f1', fontWeight: 600 }}>{goals.filter(g => g.done).length}/{goals.length}</span>
          </div>
          {/* Progress ring mini */}
          <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 14 }}>
            <svg width="70" height="70" viewBox="0 0 70 70">
              <circle cx="35" cy="35" r="28" fill="none" stroke="#f1f5f9" strokeWidth="8" />
              <circle cx="35" cy="35" r="28" fill="none" stroke="url(#goalGrad)" strokeWidth="8"
                strokeDasharray={`${(goals.filter(g => g.done).length / goals.length) * 175.9} 175.9`}
                strokeDashoffset="0" strokeLinecap="round" transform="rotate(-90 35 35)" />
              <defs>
                <linearGradient id="goalGrad" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#06b6d4" /><stop offset="100%" stopColor="#6366f1" />
                </linearGradient>
              </defs>
              <text x="35" y="40" textAnchor="middle" fontSize="14" fontWeight="800" fill="#0f172a" fontFamily="Inter">
                {goals.filter(g => g.done).length}/{goals.length}
              </text>
            </svg>
          </div>
          {goals.map((g, i) => (
            <div key={i} onClick={() => setGoals(gs => gs.map((x, j) => j === i ? { ...x, done: !x.done } : x))}
              style={{ display: 'flex', alignItems: 'center', gap: 9, padding: '8px 0', borderBottom: i < goals.length - 1 ? '1px solid rgba(226,232,240,.5)' : 'none', cursor: 'pointer' }}>
              <div style={{ width: 18, height: 18, borderRadius: 5, background: g.done ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : 'transparent', border: `1.5px solid ${g.done ? 'transparent' : '#cbd5e1'}`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                {g.done && <svg width="9" height="9" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3"><path d="M5 13l4 4L19 7"/></svg>}
              </div>
              <span style={{ fontSize: 13, color: g.done ? '#94a3b8' : '#374151', textDecoration: g.done ? 'line-through' : 'none', fontWeight: g.done ? 400 : 500 }}>{g.text}</span>
            </div>
          ))}
        </GCard>

        {/* ── AI Recommendation ── */}
        <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
          <CardTitle>AI Recommendation 🚀</CardTitle>
          {[
            { icon: '📚', title: 'Review OS Notes', tag: 'High Priority', color: '#ef4444' },
            { icon: '💡', title: 'Practice 5 DBMS MCQs', tag: 'Medium', color: '#f59e0b' },
            { icon: '🎯', title: 'Revise DSA Arrays', tag: 'Today', color: '#06b6d4' },
          ].map((r, i) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 11, padding: '11px 13px', borderRadius: 13, background: 'rgba(248,250,252,.8)', border: '1px solid rgba(226,232,240,.7)', marginBottom: i < 2 ? 10 : 0, cursor: 'pointer' }}
              onMouseEnter={e => e.currentTarget.style.borderColor = 'rgba(99,102,241,.3)'}
              onMouseLeave={e => e.currentTarget.style.borderColor = 'rgba(226,232,240,.7)'}>
              <span style={{ fontSize: 22 }}>{r.icon}</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 13, fontWeight: 600, color: '#0f172a' }}>{r.title}</div>
                <span style={{ fontSize: 11, fontWeight: 600, color: r.color, background: `${r.color}18`, padding: '2px 8px', borderRadius: 20 }}>{r.tag}</span>
              </div>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" strokeWidth="2"><path d="M9 18l6-6-6-6"/></svg>
            </div>
          ))}
        </GCard>

        {/* ── Recent Activity ── */}
        <GCard style={{ gridColumn: 'span 4', padding: '18px 20px' }}>
          <CardTitle>Recent Activity 🕐</CardTitle>
          {ACTIVITIES.map((a, i) => (
            <div key={i} style={{ display: 'flex', gap: 11, alignItems: 'flex-start', paddingBottom: i < ACTIVITIES.length - 1 ? 12 : 0, marginBottom: i < ACTIVITIES.length - 1 ? 12 : 0, borderBottom: i < ACTIVITIES.length - 1 ? '1px solid rgba(226,232,240,.5)' : 'none' }}>
              <div style={{ width: 34, height: 34, borderRadius: 10, background: `${a.color}18`, border: `1.5px solid ${a.color}33`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16, flexShrink: 0 }}>{a.icon}</div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: 13, fontWeight: 500, color: '#374151', lineHeight: 1.5 }}>{a.text}</div>
                <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2 }}>{a.time}</div>
              </div>
            </div>
          ))}
        </GCard>

      </div>
    </AppShell>
  )
}
