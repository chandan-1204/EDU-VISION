import { useState } from 'react'
import { AppShell } from '../components/AppShell'

type NavFn = (p: string) => void

const MONTHS = ['Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar']
const CGPA_DATA = [7.2, 7.5, 7.4, 7.8, 8.0, 7.9, 8.3, 8.6]
const PRED_DATA = [null, null, null, null, null, null, null, 8.6, 8.8, 9.1]
const ALL_MONTHS = ['Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar','Apr','May']

function TrendChart() {
  const W = 560, H = 180, padX = 40, padY = 24
  const minV = 6.5, maxV = 9.5
  const pts = (data: (number|null)[], xTotal: number) =>
    data.map((v, i) => v !== null ? { x: padX + (i / (xTotal - 1)) * (W - padX * 2), y: padY + ((maxV - v) / (maxV - minV)) * (H - padY * 2) } : null)

  const actual = pts(CGPA_DATA.map((v, i) => i < CGPA_DATA.length ? v : null).concat([null, null]), 10)
  const pred   = pts(PRED_DATA, 10)

  const toPath = (ps: ({x:number;y:number}|null)[]) => {
    const valid = ps.filter(Boolean) as {x:number;y:number}[]
    if (!valid.length) return ''
    return valid.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ')
  }
  const toArea = (ps: ({x:number;y:number}|null)[]) => {
    const valid = ps.filter(Boolean) as {x:number;y:number}[]
    if (!valid.length) return ''
    const path = valid.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ')
    return `${path} L ${valid[valid.length - 1].x} ${H - padY} L ${valid[0].x} ${H - padY} Z`
  }

  const actualPts = actual.filter(Boolean) as {x:number;y:number}[]

  return (
    <svg width="100%" viewBox={`0 0 ${W} ${H}`} style={{ overflow: 'visible' }}>
      <defs>
        <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#06b6d4" stopOpacity="0.25"/>
          <stop offset="100%" stopColor="#06b6d4" stopOpacity="0.01"/>
        </linearGradient>
        <linearGradient id="predAreaGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#6366f1" stopOpacity="0.18"/>
          <stop offset="100%" stopColor="#6366f1" stopOpacity="0.01"/>
        </linearGradient>
        <linearGradient id="lineGrad" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#06b6d4"/>
          <stop offset="100%" stopColor="#3b82f6"/>
        </linearGradient>
        <filter id="dotGlow"><feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      </defs>

      {/* Grid lines */}
      {[7, 7.5, 8, 8.5, 9].map(v => {
        const y = padY + ((maxV - v) / (maxV - minV)) * (H - padY * 2)
        return <line key={v} x1={padX} y1={y} x2={W - padX} y2={y} stroke="rgba(226,232,240,.7)" strokeWidth="1" strokeDasharray="4 4"/>
      })}

      {/* Month labels */}
      {ALL_MONTHS.map((m, i) => {
        const x = padX + (i / 9) * (W - padX * 2)
        return <text key={m} x={x} y={H - 4} textAnchor="middle" fontSize="11" fill="#94a3b8" fontFamily="Inter,sans-serif">{m}</text>
      })}

      {/* CGPA area + line */}
      <path d={toArea(actual)} fill="url(#areaGrad)"/>
      <path d={toPath(actual)} fill="none" stroke="url(#lineGrad)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>

      {/* Predicted area + dashed line */}
      <path d={toArea(pred)} fill="url(#predAreaGrad)"/>
      <path d={toPath(pred)} fill="none" stroke="#6366f1" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="6 4" opacity="0.7"/>

      {/* Actual data points */}
      {actualPts.map((p, i) => (
        <g key={i} filter="url(#dotGlow)">
          <circle cx={p.x} cy={p.y} r="5" fill="white" stroke="#06b6d4" strokeWidth="2.5"/>
        </g>
      ))}

      {/* Predicted endpoint highlight */}
      {pred[9] && (
        <g filter="url(#dotGlow)">
          <circle cx={(pred[9] as {x:number;y:number}).x} cy={(pred[9] as {x:number;y:number}).y} r="7" fill="white" stroke="#6366f1" strokeWidth="2.5"/>
          <circle cx={(pred[9] as {x:number;y:number}).x} cy={(pred[9] as {x:number;y:number}).y} r="3" fill="#6366f1"/>
        </g>
      )}
    </svg>
  )
}

function HoloBrain({ size = 200 }: { size?: number }) {
  const c = size / 2
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{ overflow: 'visible' }}>
      <defs>
        <radialGradient id="brainBg" cx="50%" cy="40%" r="55%">
          <stop offset="0%" stopColor="#e0f2fe" stopOpacity="0.9"/>
          <stop offset="100%" stopColor="#c7d2fe" stopOpacity="0.4"/>
        </radialGradient>
        <radialGradient id="brainGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#06b6d4" stopOpacity="0.35"/>
          <stop offset="100%" stopColor="#6366f1" stopOpacity="0"/>
        </radialGradient>
        <linearGradient id="nodeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#06b6d4"/>
          <stop offset="100%" stopColor="#6366f1"/>
        </linearGradient>
        <filter id="brainGlowF"><feGaussianBlur stdDeviation="8" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
        <filter id="nodeGlowF"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      </defs>

      {/* Outer glow */}
      <circle cx={c} cy={c} r={c * 0.82} fill="url(#brainGlow)" style={{ animation: 'pulseG 3s ease-in-out infinite' }}/>

      {/* Orbit rings */}
      <ellipse cx={c} cy={c} rx={c * 0.78} ry={c * 0.22} fill="none" stroke="rgba(6,182,212,.22)" strokeWidth="1.2" style={{ animation: 'spinSlow 18s linear infinite', transformOrigin: `${c}px ${c}px` }}/>
      <ellipse cx={c} cy={c} rx={c * 0.6} ry={c * 0.78} fill="none" stroke="rgba(99,102,241,.2)" strokeWidth="1" strokeDasharray="5 4" style={{ animation: 'spinRev 14s linear infinite', transformOrigin: `${c}px ${c}px` }}/>

      {/* Brain sphere */}
      <circle cx={c} cy={c} r={c * 0.52} fill="url(#brainBg)" stroke="rgba(6,182,212,.35)" strokeWidth="1.5" filter="url(#brainGlowF)"/>

      {/* Circuit paths */}
      {[
        `M ${c} ${c * 0.52} Q ${c * 0.75} ${c * 0.66} ${c * 1.12} ${c * 0.7}`,
        `M ${c} ${c * 0.52} Q ${c * 1.24} ${c * 0.75} ${c * 1.36} ${c}`,
        `M ${c} ${c * 1.48} Q ${c * 0.82} ${c * 1.32} ${c * 0.65} ${c * 1.18}`,
        `M ${c} ${c * 1.48} Q ${c * 1.18} ${c * 1.34} ${c * 1.38} ${c * 1.15}`,
        `M ${c * 0.48} ${c} Q ${c * 0.38} ${c * 0.8} ${c * 0.55} ${c * 0.62}`,
        `M ${c * 1.52} ${c} Q ${c * 1.62} ${c * 1.2} ${c * 1.44} ${c * 1.38}`,
      ].map((d, i) => (
        <path key={i} d={d} fill="none" stroke="rgba(99,102,241,.28)" strokeWidth="1" strokeDasharray="3 3" style={{ animation: `pulseG ${2.5 + i * 0.4}s ease-in-out ${i * 0.3}s infinite` }}/>
      ))}

      {/* Neural nodes */}
      {[
        [c, c * 0.52], [c * 1.12, c * 0.7], [c * 1.36, c], [c * 1.38, c * 1.15],
        [c, c * 1.48], [c * 0.65, c * 1.18], [c * 0.48, c], [c * 0.55, c * 0.62],
      ].map(([x, y], i) => (
        <g key={i} filter="url(#nodeGlowF)">
          <circle cx={x} cy={y} r="5" fill="url(#nodeGrad)" opacity="0.9" style={{ animation: `pulseG ${2 + i * 0.35}s ease-in-out ${i * 0.25}s infinite` }}/>
          <circle cx={x} cy={y} r="2.5" fill="white" opacity="0.8"/>
        </g>
      ))}

      {/* Brain ridges */}
      <path d={`M ${c * 0.64} ${c * 0.78} Q ${c * 0.78} ${c * 0.64} ${c} ${c * 0.68} Q ${c * 1.22} ${c * 0.72} ${c * 1.36} ${c * 0.88}`} fill="none" stroke="rgba(6,182,212,.4)" strokeWidth="1.5" strokeLinecap="round"/>
      <path d={`M ${c * 0.7} ${c} Q ${c * 0.84} ${c * 0.92} ${c} ${c * 0.95} Q ${c * 1.16} ${c * 0.98} ${c * 1.3} ${c}`} fill="none" stroke="rgba(99,102,241,.35)" strokeWidth="1.2" strokeLinecap="round"/>
      <path d={`M ${c * 0.72} ${c * 1.15} Q ${c * 0.88} ${c * 1.08} ${c} ${c * 1.12} Q ${c * 1.14} ${c * 1.16} ${c * 1.26} ${c * 1.1}`} fill="none" stroke="rgba(6,182,212,.3)" strokeWidth="1" strokeLinecap="round"/>
    </svg>
  )
}

const WEAK_AREAS = [
  { subject: 'DBMS',              score: 52, color: '#ef4444' },
  { subject: 'Computer Networks', score: 64, color: '#f59e0b' },
  { subject: 'OS — Deadlock',     score: 70, color: '#f59e0b' },
  { subject: 'DSA — Graphs',      score: 74, color: '#3b82f6' },
  { subject: 'Maths 3',           score: 81, color: '#22c55e' },
]

export default function PerformancePage({ onNav }: { onNav: NavFn }) {
  const [activeSem, setActiveSem] = useState(6)

  return (
    <AppShell active="performance" onNav={onNav} title="AI Performance Prediction">
      <div style={{ position: 'fixed', top: 80, right: -120, width: 500, height: 500, background: 'radial-gradient(circle,rgba(6,182,212,.07),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />
      <div style={{ position: 'fixed', bottom: 0, left: 0, width: 400, height: 400, background: 'radial-gradient(circle,rgba(99,102,241,.06),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />

      <div style={{ position: 'relative', zIndex: 1 }}>

        {/* ── TOP ROW: Brain + CGPA + Confidence ── */}
        <div style={{ display: 'grid', gridTemplateColumns: '280px 1fr 1fr', gap: 18, marginBottom: 18 }}>

          {/* Brain card */}
          <div style={{ background: 'linear-gradient(135deg,#0f172a,#1e1b4b)', borderRadius: 24, padding: '28px 24px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10, position: 'relative', overflow: 'hidden', boxShadow: '0 12px 40px rgba(15,23,42,.35)' }}>
            <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(circle at 50% 40%,rgba(6,182,212,.12),transparent 70%)', pointerEvents: 'none' }} />
            <HoloBrain size={180} />
            <div style={{ textAlign: 'center', position: 'relative' }}>
              <div style={{ fontSize: 11, color: 'rgba(148,163,184,.7)', fontWeight: 700, letterSpacing: '0.8px', textTransform: 'uppercase', marginBottom: 4 }}>AI Brain Active</div>
              <div style={{ fontSize: 12, color: 'rgba(148,163,184,.6)' }}>Analyzing 847 data points</div>
            </div>
          </div>

          {/* Predicted CGPA */}
          <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 24, padding: '28px 28px', boxShadow: '0 8px 32px rgba(99,102,241,.1)', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.6px', textTransform: 'uppercase', marginBottom: 16 }}>Predicted Final CGPA</div>
              <div style={{ display: 'flex', alignItems: 'flex-end', gap: 10 }}>
                <div style={{ fontSize: 64, fontWeight: 900, lineHeight: 1, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text', letterSpacing: '-2px' }}>8.9</div>
                <div style={{ fontSize: 18, color: '#94a3b8', marginBottom: 10, fontWeight: 600 }}>/ 10.0</div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 7, marginTop: 6 }}>
                <div style={{ padding: '4px 12px', borderRadius: 20, background: 'rgba(34,197,94,.1)', border: '1.5px solid rgba(34,197,94,.25)', fontSize: 12, fontWeight: 700, color: '#16a34a' }}>↑ +0.6 from current</div>
              </div>
            </div>
            <div>
              <div style={{ fontSize: 12, color: '#94a3b8', marginBottom: 8, fontWeight: 600 }}>Semester Progress</div>
              <div style={{ display: 'flex', gap: 6 }}>
                {[7.2, 7.5, 7.8, 8.1, 8.4, 8.6, null, null].map((v, i) => (
                  <div key={i} onClick={() => setActiveSem(i + 1)}
                    style={{ flex: 1, cursor: 'pointer', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
                    <div style={{ width: '100%', height: 40, borderRadius: 7, background: v ? 'linear-gradient(180deg,#06b6d4,#6366f1)' : 'rgba(226,232,240,.7)', opacity: activeSem === i + 1 ? 1 : 0.6, position: 'relative', display: 'flex', alignItems: 'flex-end', justifyContent: 'center', paddingBottom: 3, border: activeSem === i + 1 ? '2px solid #6366f1' : '1px solid transparent', transition: 'all .2s' }}>
                      {v && <span style={{ fontSize: 9, fontWeight: 700, color: 'white' }}>{v}</span>}
                      {!v && <span style={{ fontSize: 9, color: '#94a3b8', fontWeight: 600 }}>TBD</span>}
                    </div>
                    <span style={{ fontSize: 9.5, color: '#94a3b8', fontWeight: 600 }}>S{i+1}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Confidence + quick stats */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '20px 22px', boxShadow: '0 4px 20px rgba(0,0,0,.05)', flex: 1 }}>
              <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.6px', textTransform: 'uppercase', marginBottom: 14 }}>Confidence Score</div>
              <div style={{ position: 'relative', marginBottom: 12 }}>
                <div style={{ height: 10, borderRadius: 10, background: '#f1f5f9', overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: '87%', borderRadius: 10, background: 'linear-gradient(90deg,#06b6d4,#22c55e)', boxShadow: '0 2px 8px rgba(6,182,212,.4)' }} />
                </div>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: 32, fontWeight: 900, background: 'linear-gradient(135deg,#06b6d4,#22c55e)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}>87%</span>
                <span style={{ fontSize: 12, color: '#94a3b8', fontWeight: 600, textAlign: 'right' }}>High<br/>Confidence</span>
              </div>
            </div>

            {[
              { label: 'Current SGPA', value: '8.4', icon: '📈', color: '#3b82f6' },
              { label: 'Class Rank',   value: '#7 / 60', icon: '🏅', color: '#d97706' },
            ].map(s => (
              <div key={s.label} style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 18, padding: '14px 18px', display: 'flex', alignItems: 'center', gap: 14, boxShadow: '0 4px 16px rgba(0,0,0,.04)' }}>
                <span style={{ fontSize: 22 }}>{s.icon}</span>
                <div>
                  <div style={{ fontSize: 11, color: '#94a3b8', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.4px' }}>{s.label}</div>
                  <div style={{ fontSize: 20, fontWeight: 800, color: s.color }}>{s.value}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* ── TREND + INTERNALS + ATTENDANCE ── */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 220px 220px', gap: 18, marginBottom: 18 }}>

          {/* Trend graph */}
          <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 22, padding: '22px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 20 }}>
              <div>
                <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>SGPA Trend & Prediction</div>
                <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 3 }}>Semester 5 (Aug–May)</div>
              </div>
              <div style={{ display: 'flex', gap: 14 }}>
                {[{ label: 'Actual', color: '#06b6d4', dash: false }, { label: 'Predicted', color: '#6366f1', dash: true }].map(l => (
                  <div key={l.label} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: '#64748b', fontWeight: 600 }}>
                    <svg width="24" height="10"><line x1="0" y1="5" x2="24" y2="5" stroke={l.color} strokeWidth="2.5" strokeDasharray={l.dash ? '5 3' : 'none'} strokeLinecap="round"/></svg>
                    {l.label}
                  </div>
                ))}
              </div>
            </div>
            <TrendChart />
          </div>

          {/* Attendance */}
          <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 22, padding: '22px 22px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>Attendance</div>
            {[
              { sub: 'OS',   pct: 92, ok: true },
              { sub: 'DBMS', pct: 76, ok: true },
              { sub: 'DSA',  pct: 68, ok: false },
              { sub: 'CN',   pct: 85, ok: true },
              { sub: 'Math', pct: 90, ok: true },
            ].map(a => (
              <div key={a.sub} style={{ marginBottom: 12 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 5, fontSize: 12.5 }}>
                  <span style={{ fontWeight: 600, color: '#374151' }}>{a.sub}</span>
                  <span style={{ fontWeight: 700, color: a.ok ? '#16a34a' : '#dc2626' }}>{a.pct}%</span>
                </div>
                <div style={{ height: 6, borderRadius: 6, background: '#f1f5f9', overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: `${a.pct}%`, borderRadius: 6, background: a.ok ? 'linear-gradient(90deg,#22c55e,#06b6d4)' : 'linear-gradient(90deg,#ef4444,#f59e0b)' }} />
                </div>
              </div>
            ))}
            <div style={{ marginTop: 14, padding: '8px 11px', borderRadius: 11, background: 'rgba(34,197,94,.08)', border: '1.5px solid rgba(34,197,94,.22)', fontSize: 12, fontWeight: 600, color: '#16a34a' }}>Avg 82.2% — On Track ✓</div>
          </div>

          {/* Internal Marks */}
          <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 22, padding: '22px 22px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>Internal Marks</div>
            {[
              { sub: 'OS',   ia1: 24, ia2: 26, max: 30 },
              { sub: 'DBMS', ia1: 18, ia2: 21, max: 30 },
              { sub: 'DSA',  ia1: 22, ia2: 25, max: 30 },
              { sub: 'CN',   ia1: 20, ia2: 23, max: 30 },
              { sub: 'Math', ia1: 19, ia2: 24, max: 30 },
            ].map(m => (
              <div key={m.sub} style={{ marginBottom: 11 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 2, fontSize: 12 }}>
                  <span style={{ fontWeight: 600, color: '#374151' }}>{m.sub}</span>
                  <span style={{ color: '#94a3b8' }}>IA1: <strong style={{ color: '#374151' }}>{m.ia1}</strong> · IA2: <strong style={{ color: '#374151' }}>{m.ia2}</strong></span>
                </div>
                <div style={{ height: 5, borderRadius: 5, background: '#f1f5f9', overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: `${(m.ia2 / m.max) * 100}%`, background: 'linear-gradient(90deg,#3b82f6,#06b6d4)', borderRadius: 5 }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* ── WEAK AREAS + AI SUGGESTIONS ── */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 18 }}>

          {/* Weak areas */}
          <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 22, padding: '22px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
            <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a', marginBottom: 18 }}>Weak Areas Detected</div>
            {WEAK_AREAS.map(w => (
              <div key={w.subject} style={{ marginBottom: 16 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 7, fontSize: 13 }}>
                  <span style={{ fontWeight: 600, color: '#374151' }}>{w.subject}</span>
                  <span style={{ fontWeight: 700, color: w.color }}>{w.score}%</span>
                </div>
                <div style={{ height: 8, borderRadius: 8, background: '#f1f5f9', overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: `${w.score}%`, background: w.color, borderRadius: 8, opacity: 0.75 }} />
                </div>
              </div>
            ))}
          </div>

          {/* AI Suggestions */}
          <div style={{ background: 'linear-gradient(135deg,rgba(6,182,212,.06),rgba(99,102,241,.08))', backdropFilter: 'blur(24px)', border: '1.5px solid rgba(99,102,241,.2)', borderRadius: 22, padding: '22px 24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 18 }}>
              <div style={{ width: 36, height: 36, borderRadius: 11, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
              </div>
              <div style={{ fontSize: 14, fontWeight: 700, color: '#0f172a' }}>AI Suggestions for CGPA 9.0+</div>
            </div>
            {[
              { icon: '🎯', title: 'Focus on DBMS & CN', desc: 'Spend 2 extra hours/week. Target 70%+ in next assessment.', urgency: 'Urgent', color: '#ef4444' },
              { icon: '📚', title: 'Complete RAG Notes', desc: 'Upload your handwritten notes for AI-powered revision.', urgency: 'This Week', color: '#f59e0b' },
              { icon: '🧪', title: 'Take 3 Mock Tests', desc: 'OS and DSA mocks before your internal exam on Mar 15.', urgency: 'Scheduled', color: '#3b82f6' },
              { icon: '💻', title: 'Build DSA Projects', desc: 'A GitHub portfolio boosts your placement readiness score.', urgency: 'This Month', color: '#8b5cf6' },
            ].map((s, i) => (
              <div key={i} style={{ display: 'flex', gap: 12, padding: '13px 0', borderBottom: i < 3 ? '1px solid rgba(226,232,240,.5)' : 'none' }}>
                <span style={{ fontSize: 22, flexShrink: 0 }}>{s.icon}</span>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 13.5, fontWeight: 700, color: '#0f172a' }}>{s.title}</div>
                  <div style={{ fontSize: 12, color: '#64748b', marginTop: 3, lineHeight: 1.5 }}>{s.desc}</div>
                </div>
                <div style={{ padding: '3px 10px', borderRadius: 20, fontSize: 11, fontWeight: 700, color: s.color, background: `${s.color}15`, border: `1.5px solid ${s.color}30`, alignSelf: 'flex-start', whiteSpace: 'nowrap', flexShrink: 0 }}>{s.urgency}</div>
              </div>
            ))}
            <div style={{ display: 'flex', gap: 10, marginTop: 16 }}>
              <button onClick={() => onNav('chatbot')} style={{ flex: 1, padding: '11px 0', borderRadius: 13, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 13, fontWeight: 700, fontFamily: 'Inter,sans-serif', boxShadow: '0 4px 16px rgba(99,102,241,.35)' }}>Ask EduAI</button>
              <button onClick={() => onNav('testgen')} style={{ flex: 1, padding: '11px 0', borderRadius: 13, border: '1.5px solid rgba(99,102,241,.3)', cursor: 'pointer', background: 'rgba(255,255,255,.7)', color: '#6366f1', fontSize: 13, fontWeight: 700, fontFamily: 'Inter,sans-serif' }}>Generate Test</button>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  )
}
