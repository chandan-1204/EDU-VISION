import { useState } from 'react'
import { AppShell } from '../components/AppShell'

type NavFn = (p: string) => void

// ─── Holographic crystal cubes ───────────────────────────────────────────────
function CrystalScene() {
  return (
    <div style={{ position: 'relative', width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      {/* Ambient glow */}
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 50% 50%,rgba(99,102,241,.18) 0%,rgba(6,182,212,.1) 40%,transparent 70%)', borderRadius: '50%', animation: 'pulseG 4s ease-in-out infinite' }} />

      {/* Large center cube */}
      <div style={{ position: 'absolute', left: '50%', top: '40%', transform: 'translate(-50%,-50%)', animation: 'floatA 6s ease-in-out infinite' }}>
        <div style={{ width: 110, height: 110, borderRadius: 24, background: 'linear-gradient(145deg,rgba(255,255,255,.85) 0%,rgba(6,182,212,.4) 40%,rgba(99,102,241,.6) 80%,rgba(79,70,229,.8) 100%)', boxShadow: '0 0 50px rgba(99,102,241,.45),0 0 100px rgba(6,182,212,.25),inset 0 0 40px rgba(255,255,255,.3)', border: '1px solid rgba(255,255,255,.7)', position: 'relative', overflow: 'hidden' }}>
          {/* Shine */}
          <div style={{ position: 'absolute', top: '8%', left: '12%', width: '40%', height: '30%', background: 'radial-gradient(ellipse,rgba(255,255,255,.85) 0%,transparent 70%)', borderRadius: '50%', transform: 'rotate(-25deg)' }} />
          {/* Grid lines */}
          <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: .35 }} viewBox="0 0 110 110">
            {[22,44,66,88].map(x=><line key={x} x1={x} y1="0" x2={x} y2="110" stroke="white" strokeWidth=".8"/>)}
            {[22,44,66,88].map(y=><line key={y} x1="0" y1={y} x2="110" y2={y} stroke="white" strokeWidth=".8"/>)}
          </svg>
          {/* EV label */}
          <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 22, fontWeight: 900, color: 'rgba(255,255,255,.9)', fontFamily: 'Inter,sans-serif', letterSpacing: '-1px' }}>EV</div>
        </div>
      </div>

      {/* Medium cube TL */}
      <div style={{ position: 'absolute', left: '14%', top: '22%', animation: 'floatB 8s ease-in-out infinite' }}>
        <div style={{ width: 68, height: 68, borderRadius: 16, background: 'linear-gradient(145deg,rgba(255,255,255,.8) 0%,rgba(6,182,212,.5) 45%,rgba(99,102,241,.7) 100%)', boxShadow: '0 0 30px rgba(6,182,212,.4),inset 0 0 25px rgba(255,255,255,.25)', border: '1px solid rgba(255,255,255,.6)', position: 'relative', transform: 'rotate(15deg)' }}>
          <div style={{ position: 'absolute', top: '10%', left: '14%', width: '38%', height: '28%', background: 'radial-gradient(ellipse,rgba(255,255,255,.8) 0%,transparent 70%)', borderRadius: '50%' }} />
        </div>
      </div>

      {/* Medium cube TR */}
      <div style={{ position: 'absolute', right: '10%', top: '18%', animation: 'floatA 9s ease-in-out infinite reverse' }}>
        <div style={{ width: 72, height: 72, borderRadius: 18, background: 'linear-gradient(145deg,rgba(255,255,255,.8) 0%,rgba(139,92,246,.5) 45%,rgba(99,102,241,.75) 100%)', boxShadow: '0 0 32px rgba(139,92,246,.4),inset 0 0 28px rgba(255,255,255,.22)', border: '1px solid rgba(255,255,255,.55)', transform: 'rotate(-12deg)', position: 'relative' }}>
          <div style={{ position: 'absolute', top: '10%', left: '14%', width: '38%', height: '28%', background: 'radial-gradient(ellipse,rgba(255,255,255,.8) 0%,transparent 70%)', borderRadius: '50%' }} />
        </div>
      </div>

      {/* Small cube BL */}
      <div style={{ position: 'absolute', left: '8%', bottom: '22%', animation: 'floatB 7s ease-in-out infinite' }}>
        <div style={{ width: 44, height: 44, borderRadius: 12, background: 'linear-gradient(145deg,rgba(6,182,212,.7),rgba(99,102,241,.9))', boxShadow: '0 0 20px rgba(6,182,212,.35)', border: '1px solid rgba(255,255,255,.5)', transform: 'rotate(22deg)' }} />
      </div>

      {/* Small cube BR */}
      <div style={{ position: 'absolute', right: '6%', bottom: '26%', animation: 'floatA 10s ease-in-out infinite' }}>
        <div style={{ width: 38, height: 38, borderRadius: 10, background: 'linear-gradient(145deg,rgba(255,255,255,.7),rgba(139,92,246,.7))', boxShadow: '0 0 16px rgba(139,92,246,.35)', border: '1px solid rgba(255,255,255,.5)', transform: 'rotate(-18deg)' }} />
      </div>

      {/* Orbit ring */}
      <div style={{ position: 'absolute', left: '50%', top: '40%', transform: 'translate(-50%,-50%)', width: 220, height: 220, borderRadius: '50%', border: '1.5px solid transparent', borderTopColor: 'rgba(99,102,241,.6)', borderRightColor: 'rgba(6,182,212,.4)', animation: 'spinSlow 14s linear infinite', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', left: '50%', top: '40%', transform: 'translate(-50%,-50%)', width: 170, height: 170, borderRadius: '50%', border: '1px solid rgba(6,182,212,.25)', borderBottomColor: 'rgba(6,182,212,.5)', animation: 'spinRev 10s linear infinite', pointerEvents: 'none' }} />

      {/* Floating dots */}
      {[[15,60,'#06b6d4'],[85,30,'#6366f1'],[70,70,'#8b5cf6'],[20,35,'#3b82f6'],[80,60,'#06b6d4'],[50,80,'#6366f1']].map(([l,t,c],i)=>(
        <div key={i} style={{ position: 'absolute', left:`${l}%`, top:`${t}%`, width: i<3?8:6, height: i<3?8:6, borderRadius:'50%', background:c as string, boxShadow:`0 0 8px ${c}`, animation:`floatA ${6+i}s ease-in-out ${i*.5}s infinite` }}/>
      ))}

      {/* AI label */}
      <div style={{ position: 'absolute', bottom: '10%', left: '50%', transform: 'translateX(-50%)', padding: '6px 18px', borderRadius: 20, background: 'rgba(255,255,255,.18)', backdropFilter: 'blur(10px)', border: '1px solid rgba(255,255,255,.35)', whiteSpace: 'nowrap', display: 'flex', alignItems: 'center', gap: 7 }}>
        <div style={{ width: 7, height: 7, borderRadius: '50%', background: '#22c55e', boxShadow: '0 0 6px #22c55e' }} />
        <span style={{ fontSize: 12, fontWeight: 600, color: 'rgba(255,255,255,.9)' }}>AI Test Engine Active</span>
      </div>
    </div>
  )
}

// ─── Select ───────────────────────────────────────────────────────────────────
function Select({ label, options, value, onChange, icon }: { label: string; options: string[]; value: string; onChange: (v: string) => void; icon?: React.ReactNode }) {
  const [open, setOpen] = useState(false)
  return (
    <div style={{ marginBottom: 18, position: 'relative' }}>
      <label style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#374151', marginBottom: 7 }}>{label}</label>
      <div onClick={() => setOpen(!open)} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '12px 14px', borderRadius: 13, background: open ? '#fff' : '#f8fafc', border: `1.5px solid ${open ? '#6366f1' : '#e2e8f0'}`, boxShadow: open ? '0 0 0 3px rgba(99,102,241,.11)' : 'none', cursor: 'pointer', transition: 'all .2s', userSelect: 'none' }}>
        {icon && <span style={{ color: open ? '#6366f1' : '#94a3b8', display: 'flex' }}>{icon}</span>}
        <span style={{ flex: 1, fontSize: 14, color: value ? '#0f172a' : '#94a3b8', fontFamily: 'Inter,sans-serif' }}>{value || `Select ${label}`}</span>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke={open ? '#6366f1' : '#94a3b8'} strokeWidth="2" style={{ transition: 'transform .2s', transform: open ? 'rotate(180deg)' : 'none' }}><path d="M6 9l6 6 6-6"/></svg>
      </div>
      {open && (
        <div style={{ position: 'absolute', top: '100%', left: 0, right: 0, marginTop: 4, background: 'white', borderRadius: 13, border: '1.5px solid rgba(226,232,240,.9)', boxShadow: '0 8px 30px rgba(0,0,0,.1)', zIndex: 50, overflow: 'hidden' }}>
          {options.map(o => (
            <div key={o} onClick={() => { onChange(o); setOpen(false) }}
              style={{ padding: '11px 14px', fontSize: 14, color: value === o ? '#6366f1' : '#374151', fontWeight: value === o ? 600 : 400, background: value === o ? 'linear-gradient(135deg,rgba(6,182,212,.07),rgba(99,102,241,.07))' : 'transparent', cursor: 'pointer', transition: 'background .15s', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}
              onMouseEnter={e => { if (value !== o) e.currentTarget.style.background = '#f8fafc' }}
              onMouseLeave={e => { if (value !== o) e.currentTarget.style.background = 'transparent' }}>
              {o}
              {value === o && <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#6366f1" strokeWidth="2.5"><path d="M5 13l4 4L19 7"/></svg>}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ─── Number stepper ───────────────────────────────────────────────────────────
function Stepper({ label, value, min, max, onChange, icon }: { label: string; value: number; min: number; max: number; onChange: (v: number) => void; icon?: React.ReactNode }) {
  return (
    <div style={{ marginBottom: 18 }}>
      <label style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#374151', marginBottom: 7 }}>{label}</label>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 14px', borderRadius: 13, background: '#f8fafc', border: '1.5px solid #e2e8f0' }}>
        {icon && <span style={{ color: '#94a3b8', display: 'flex' }}>{icon}</span>}
        <button onClick={() => onChange(Math.max(min, value - (label.includes('Mark') ? 1 : 5)))}
          style={{ width: 30, height: 30, borderRadius: 8, border: '1.5px solid #e2e8f0', background: 'white', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b', flexShrink: 0, fontSize: 16, lineHeight: 1 }}>−</button>
        <span style={{ flex: 1, textAlign: 'center', fontSize: 16, fontWeight: 700, color: '#0f172a', fontFamily: 'Inter,sans-serif' }}>{value}</span>
        <button onClick={() => onChange(Math.min(max, value + (label.includes('Mark') ? 1 : 5)))}
          style={{ width: 30, height: 30, borderRadius: 8, border: '1.5px solid #e2e8f0', background: 'white', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b', flexShrink: 0, fontSize: 16, lineHeight: 1 }}>+</button>
      </div>
    </div>
  )
}

const MCQ_PREVIEW = [
  { q: 'What is the time complexity of searching in a B+ tree with n keys?', opts: ['O(n)','O(log n)','O(n log n)','O(1)'], ans: 1 },
  { q: 'Which condition is NOT required for deadlock to occur?', opts: ['Mutual Exclusion','Hold and Wait','Preemption','Circular Wait'], ans: 2 },
  { q: 'A relation in BCNF is also in:', opts: ['1NF only','2NF only','3NF','None of these'], ans: 2 },
]

export default function TestGeneratorPage({ onNav }: { onNav: NavFn }) {
  const [subject,    setSubject]    = useState('')
  const [module,     setModule]     = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [qCount,     setQCount]     = useState(10)
  const [marks,      setMarks]      = useState(2)
  const [generating, setGenerating] = useState(false)
  const [generated,  setGenerated]  = useState(false)
  const [selected,   setSelected]   = useState<Record<number, number>>({})
  const [step,       setStep]       = useState<1|2|3>(1)

  const handleGenerate = () => {
    if (!subject || !difficulty) return
    setGenerating(true)
    setGenerated(false)
    setStep(2)
    setTimeout(() => { setGenerating(false); setGenerated(true); setStep(3) }, 2200)
  }

  const configured = subject && difficulty && module

  return (
    <AppShell active="testgen" onNav={onNav} title="Test Generator">
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, height: 'calc(100vh - 106px)' }}>

        {/* ── LEFT: Config form ── */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16, overflow: 'hidden' }}>
          {/* Step progress */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 18, padding: '16px 20px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 0 }}>
              {[['1','Configure','#6366f1'],['2','Generate','#3b82f6'],['3','Review','#06b6d4']].map(([n,l,c],i)=>(
                <div key={n} style={{ display: 'flex', alignItems: 'center', flex: i<2?1:'auto' }}>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 5 }}>
                    <div style={{ width: 32, height: 32, borderRadius: '50%', background: step >= i+1 ? `linear-gradient(135deg,${c},${c}cc)` : '#f1f5f9', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13, fontWeight: 700, color: step >= i+1 ? 'white' : '#94a3b8', transition: 'all .3s', boxShadow: step >= i+1 ? `0 3px 10px ${c}55` : 'none' }}>
                      {step > i+1 ? <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3"><path d="M5 13l4 4L19 7"/></svg> : n}
                    </div>
                    <span style={{ fontSize: 11, fontWeight: 600, color: step >= i+1 ? '#374151' : '#94a3b8' }}>{l}</span>
                  </div>
                  {i < 2 && <div style={{ flex: 1, height: 2, margin: '0 8px', marginBottom: 16, background: step > i+1 ? `linear-gradient(90deg,${c},#3b82f6)` : '#e2e8f0', borderRadius: 1, transition: 'background .3s' }} />}
                </div>
              ))}
            </div>
          </div>

          {/* Form card */}
          <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '22px 24px', flex: 1, overflowY: 'auto' }}>
            <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', marginBottom: 20 }}>Configure Your Test</h3>

            <Select label="Subject" value={subject} onChange={setSubject}
              options={['Data Structures & Algorithms','Database Management Systems','Operating Systems','Computer Networks','Software Engineering','Python Programming']}
              icon={<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>} />

            <Select label="Module / Unit" value={module} onChange={setModule}
              options={['Unit 1 — Introduction','Unit 2 — Trees & Graphs','Unit 3 — Sorting & Searching','Unit 4 — Advanced Topics','Unit 5 — Applications','All Units']}
              icon={<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>} />

            <Select label="Difficulty Level" value={difficulty} onChange={setDifficulty}
              options={['Easy — Basic Concepts','Medium — Applied Knowledge','Hard — Advanced Problems','Mixed — Balanced Difficulty']}
              icon={<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>} />

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
              <Stepper label="No. of Questions" value={qCount} min={5} max={50} onChange={setQCount}
                icon={<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>} />
              <Stepper label="Marks per Question" value={marks} min={1} max={5} onChange={setMarks}
                icon={<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>} />
            </div>

            {/* Summary */}
            <div style={{ padding: '14px 16px', borderRadius: 14, background: 'linear-gradient(135deg,rgba(6,182,212,.07),rgba(99,102,241,.07))', border: '1px solid rgba(99,102,241,.15)', marginBottom: 20 }}>
              <div style={{ fontSize: 12, fontWeight: 700, color: '#64748b', marginBottom: 10, textTransform: 'uppercase', letterSpacing: '.3px' }}>Test Summary</div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 10 }}>
                {[
                  { label:'Questions', value:`${qCount}`, icon:'📝' },
                  { label:'Total Marks', value:`${qCount * marks}`, icon:'⭐' },
                  { label:'Duration', value:`${qCount * 2}m`, icon:'⏱️' },
                ].map(s => (
                  <div key={s.label} style={{ textAlign: 'center', padding: '10px 6px', borderRadius: 11, background: 'rgba(255,255,255,.7)', border: '1px solid rgba(255,255,255,.9)' }}>
                    <div style={{ fontSize: 18 }}>{s.icon}</div>
                    <div style={{ fontSize: 17, fontWeight: 800, color: '#0f172a', marginTop: 3 }}>{s.value}</div>
                    <div style={{ fontSize: 10, color: '#94a3b8', marginTop: 1 }}>{s.label}</div>
                  </div>
                ))}
              </div>
            </div>

            <button onClick={handleGenerate} disabled={!configured}
              style={{ width: '100%', padding: '15px', borderRadius: 14, border: 'none', cursor: configured ? 'pointer' : 'not-allowed', fontFamily: 'Inter,sans-serif', fontSize: 15, fontWeight: 700, color: 'white', background: configured ? 'linear-gradient(135deg,#06b6d4 0%,#3b82f6 50%,#6366f1 100%)' : '#e2e8f0', backgroundSize: '200% 200%', animation: configured ? 'gradShift 4s ease infinite' : 'none', boxShadow: configured ? '0 6px 22px rgba(99,102,241,.4)' : 'none', transition: 'all .25s', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10 }}>
              {generating
                ? <><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" style={{ animation: 'spinSlow 1s linear infinite' }}><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>Generating with AI...</>
                : <><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z"/></svg>Generate Test</>
              }
            </button>
          </div>
        </div>

        {/* ── RIGHT: Visual / Preview ── */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16, overflow: 'hidden' }}>
          {/* Crystal visualization */}
          {!generated && (
            <div style={{ background: 'linear-gradient(145deg,#0f172a 0%,#1e1b4b 50%,#0c4a6e 100%)', borderRadius: 20, border: '1px solid rgba(255,255,255,.08)', flex: generating ? '0 0 200px' : 1, position: 'relative', overflow: 'hidden', minHeight: 220 }}>
              <div style={{ position: 'absolute', inset: 0, opacity: .06, backgroundImage: 'linear-gradient(rgba(255,255,255,.5) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.5) 1px,transparent 1px)', backgroundSize: '36px 36px' }} />
              <CrystalScene />
            </div>
          )}

          {/* Generating animation */}
          {generating && (
            <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '32px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 18, flex: 1 }}>
              <div style={{ width: 64, height: 64, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 6px 24px rgba(99,102,241,.4)', animation: 'pulseG 1.5s ease-in-out infinite' }}>
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
              </div>
              <div style={{ textAlign: 'center' }}>
                <p style={{ fontSize: 17, fontWeight: 700, color: '#0f172a', marginBottom: 6 }}>AI Generating Your Test</p>
                <p style={{ fontSize: 13.5, color: '#64748b', lineHeight: 1.6 }}>Analyzing syllabus and creating {qCount} questions<br/>from <strong>{subject || 'selected subject'}</strong>...</p>
              </div>
              <div style={{ display: 'flex', gap: 7 }}>
                {[0,1,2].map(i => <div key={i} style={{ width: 10, height: 10, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', animation: `blink 1.2s ease-in-out ${i*.22}s infinite` }} />)}
              </div>
              {['Analyzing syllabus content...','Selecting topic-relevant questions...','Applying difficulty filter...','Formatting test paper...'].map((s,i)=>(
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#22c55e" strokeWidth="2.5"><path d="M5 13l4 4L19 7"/></svg>
                  <span style={{ fontSize: 13, color: '#64748b' }}>{s}</span>
                </div>
              ))}
            </div>
          )}

          {/* Generated preview */}
          {generated && (
            <div style={{ background: 'rgba(255,255,255,.85)', backdropFilter: 'blur(20px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '20px', flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
                <div>
                  <h3 style={{ fontSize: 15, fontWeight: 700, color: '#0f172a' }}>Test Preview ✓</h3>
                  <p style={{ fontSize: 12, color: '#94a3b8', marginTop: 2 }}>{subject} · {qCount} Questions · {qCount * marks} Marks</p>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button style={{ padding: '7px 14px', borderRadius: 10, border: '1.5px solid rgba(99,102,241,.25)', background: 'rgba(99,102,241,.06)', color: '#6366f1', fontSize: 12.5, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter,sans-serif' }}>Preview</button>
                  <button onClick={() => onNav('testresults')} style={{ padding: '7px 14px', borderRadius: 10, border: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 12.5, fontWeight: 600, cursor: 'pointer', fontFamily: 'Inter,sans-serif' }}>Start Test →</button>
                </div>
              </div>
              <div style={{ overflowY: 'auto', flex: 1 }}>
                {MCQ_PREVIEW.map((q, qi) => (
                  <div key={qi} style={{ marginBottom: 18, padding: '15px 16px', borderRadius: 14, background: 'rgba(248,250,252,.8)', border: '1.5px solid rgba(226,232,240,.8)' }}>
                    <p style={{ fontSize: 13.5, fontWeight: 600, color: '#0f172a', marginBottom: 12, lineHeight: 1.55 }}>
                      <span style={{ color: '#6366f1', marginRight: 6 }}>Q{qi + 1}.</span>{q.q}
                    </p>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 7 }}>
                      {q.opts.map((opt, oi) => (
                        <div key={oi} onClick={() => setSelected(s => ({ ...s, [qi]: oi }))}
                          style={{ padding: '9px 12px', borderRadius: 10, cursor: 'pointer', fontSize: 13, fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 8, transition: 'all .18s', background: selected[qi] === oi ? 'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))' : 'white', border: `1.5px solid ${selected[qi] === oi ? 'rgba(99,102,241,.35)' : 'rgba(226,232,240,.8)'}`, color: selected[qi] === oi ? '#6366f1' : '#374151', fontWeight: selected[qi] === oi ? 600 : 400 }}>
                          <div style={{ width: 18, height: 18, borderRadius: '50%', border: `2px solid ${selected[qi] === oi ? '#6366f1' : '#cbd5e1'}`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, background: selected[qi] === oi ? '#6366f1' : 'transparent' }}>
                            {selected[qi] === oi && <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'white' }} />}
                          </div>
                          {String.fromCharCode(65 + oi)}. {opt}
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
                <div style={{ padding: '14px', borderRadius: 14, background: 'linear-gradient(135deg,rgba(6,182,212,.07),rgba(99,102,241,.07))', border: '1px solid rgba(99,102,241,.15)', textAlign: 'center', color: '#64748b', fontSize: 13 }}>
                  ... and {qCount - 3} more questions generated
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  )
}
