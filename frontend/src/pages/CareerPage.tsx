import { useState } from 'react'
import { AppShell } from '../components/AppShell'

type NavFn = (p: string) => void

type Milestone = {
  sem: number
  title: string
  date: string
  skills: string[]
  certs: string[]
  projects: string[]
  internship?: string
  status: 'done' | 'active' | 'upcoming'
  highlight?: string
}

const MILESTONES: Milestone[] = [
  {
    sem: 1, title: 'Foundation Semester', date: 'Aug 2022 – Dec 2022',
    skills: ['C Programming', 'Engineering Maths', 'Basic Electronics'],
    certs: ['NPTEL: Programming in C'],
    projects: ['Basic Calculator in C', 'Number Pattern Programs'],
    status: 'done',
    highlight: 'SGPA 7.2 · Built first program 🎉',
  },
  {
    sem: 2, title: 'Core CS Basics', date: 'Jan 2023 – May 2023',
    skills: ['Data Structures', 'OOP with Java', 'Digital Electronics'],
    certs: ['NPTEL: JAVA', 'HackerRank: Problem Solving'],
    projects: ['Student Record System (Java)', 'Linked List Visualizer'],
    status: 'done',
    highlight: 'SGPA 7.5 · First GitHub repo',
  },
  {
    sem: 3, title: 'System Programming', date: 'Aug 2023 – Dec 2023',
    skills: ['OS Concepts', 'DBMS', 'Discrete Mathematics'],
    certs: ['Coursera: Databases & SQL'],
    projects: ['Mini Shell (C)', 'Library Management DB'],
    status: 'done',
    highlight: 'SGPA 7.8 · Won college hackathon',
  },
  {
    sem: 4, title: 'Advanced CS', date: 'Jan 2024 – May 2024',
    skills: ['Computer Networks', 'Algorithm Design', 'Software Engineering'],
    certs: ['AWS Cloud Practitioner', 'NPTEL: Algorithms'],
    projects: ['Chat App (Socket Programming)', 'E-commerce Backend'],
    status: 'done',
    highlight: 'SGPA 8.1 · AWS Certified ☁️',
  },
  {
    sem: 5, title: 'Full-Stack & AI', date: 'Aug 2024 – Dec 2024',
    skills: ['React.js', 'Node.js', 'Machine Learning Basics', 'Python'],
    certs: ['Meta: Front-End Dev', 'Google: ML Crash Course'],
    projects: ['AI Chatbot', 'Portfolio Website', 'Recommendation Engine'],
    internship: 'Infosys InStep Internship (Remote) · 3 months',
    status: 'done',
    highlight: 'SGPA 8.4 · First internship 🚀',
  },
  {
    sem: 6, title: 'Deep Specialization', date: 'Jan 2025 – May 2025',
    skills: ['Deep Learning', 'System Design', 'Docker & Kubernetes', 'TypeScript'],
    certs: ['Coursera: Deep Learning Specialization', 'Microsoft AZ-900'],
    projects: ['EDU VISION AI Platform', 'Distributed File System'],
    internship: 'Target: Flipkart / Amazon SDE Internship',
    status: 'active',
    highlight: 'SGPA 8.6 (predicted) · Current semester 📍',
  },
  {
    sem: 7, title: 'Pre-Placement Prep', date: 'Aug 2025 – Dec 2025',
    skills: ['LeetCode 300+', 'System Design Patterns', 'Behavioural Interviews'],
    certs: ['Google Cloud Associate', 'GATE 2026 Prep'],
    projects: ['Open Source Contribution', 'SaaS Micro-startup MVP'],
    internship: 'Target: Google / Microsoft Pre-Placement Offer',
    status: 'upcoming',
    highlight: 'Target SGPA 9.0 · Placement season 💼',
  },
  {
    sem: 8, title: 'Dream Job & Graduation', date: 'Jan 2026 – May 2026',
    skills: ['Leadership', 'Product Thinking', 'Team Collaboration'],
    certs: ['VTU Gold Medal Target', 'GATE Score Card'],
    projects: ['Capstone: AI Startup', 'Research Paper Submission'],
    internship: 'Full-Time Offer: Target ₹20–40 LPA Product Company',
    status: 'upcoming',
    highlight: '🏆 Dream Job — SDE at Google / Flipkart',
  },
]

const COLOR = {
  done:     { bg: 'rgba(34,197,94,.1)',   border: 'rgba(34,197,94,.3)',   dot: '#22c55e',  text: '#16a34a' },
  active:   { bg: 'rgba(99,102,241,.1)',  border: 'rgba(99,102,241,.35)', dot: '#6366f1',  text: '#6366f1' },
  upcoming: { bg: 'rgba(148,163,184,.07)', border: 'rgba(148,163,184,.2)', dot: '#cbd5e1', text: '#94a3b8' },
}

function Chip({ label, color }: { label: string; color: string }) {
  return (
    <span style={{ padding: '3px 10px', borderRadius: 20, background: `${color}15`, border: `1.5px solid ${color}30`, fontSize: 11.5, fontWeight: 600, color, whiteSpace: 'nowrap', display: 'inline-block', margin: '2px' }}>
      {label}
    </span>
  )
}

function TrophyCard() {
  return (
    <div style={{ background: 'linear-gradient(135deg,#0f172a,#1e1b4b)', borderRadius: 24, padding: '28px 28px', display: 'flex', gap: 20, alignItems: 'center', marginBottom: 22, boxShadow: '0 12px 40px rgba(15,23,42,.35)', position: 'relative', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(circle at 80% 50%,rgba(245,158,11,.12),transparent 60%)', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', inset: 0, background: 'radial-gradient(circle at 20% 50%,rgba(6,182,212,.1),transparent 60%)', pointerEvents: 'none' }} />

      {/* Trophy SVG */}
      <div style={{ flexShrink: 0, position: 'relative' }}>
        <svg width="80" height="80" viewBox="0 0 100 100">
          <defs>
            <linearGradient id="trophyGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#f59e0b"/>
              <stop offset="50%" stopColor="#fbbf24"/>
              <stop offset="100%" stopColor="#d97706"/>
            </linearGradient>
            <filter id="trophyGlow"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
          </defs>
          <g filter="url(#trophyGlow)">
            <path d="M 20 10 L 80 10 L 80 55 Q 80 75 50 78 Q 20 75 20 55 Z" fill="url(#trophyGrad)"/>
            <rect x="42" y="78" width="16" height="14" rx="2" fill="#f59e0b"/>
            <rect x="30" y="90" width="40" height="6" rx="3" fill="#d97706"/>
            <path d="M 20 10 Q 5 12 8 35 Q 11 52 22 52" fill="none" stroke="#fbbf24" strokeWidth="5" strokeLinecap="round"/>
            <path d="M 80 10 Q 95 12 92 35 Q 89 52 78 52" fill="none" stroke="#fbbf24" strokeWidth="5" strokeLinecap="round"/>
          </g>
          <text x="50" y="52" textAnchor="middle" fontSize="24" fill="rgba(255,255,255,.9)" style={{ animation: 'pulseG 2s ease-in-out infinite' }}>★</text>
        </svg>
      </div>

      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 11, fontWeight: 700, color: 'rgba(245,158,11,.8)', letterSpacing: '0.8px', textTransform: 'uppercase', marginBottom: 6 }}>Dream Career Goal</div>
        <div style={{ fontSize: 22, fontWeight: 900, color: '#fff', letterSpacing: '-0.5px', marginBottom: 4 }}>SDE at Google / Flipkart</div>
        <div style={{ fontSize: 13, color: 'rgba(148,163,184,.8)' }}>Package target: <span style={{ color: '#fbbf24', fontWeight: 700 }}>₹20–40 LPA</span> · Location: Bangalore / Remote</div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 10, flexShrink: 0 }}>
        {[
          { label: 'Placement Score', value: '74%', color: '#06b6d4' },
          { label: 'Readiness',       value: 'Good',color: '#22c55e' },
        ].map(s => (
          <div key={s.label} style={{ textAlign: 'center', padding: '10px 18px', borderRadius: 14, background: 'rgba(255,255,255,.07)', border: '1px solid rgba(255,255,255,.12)' }}>
            <div style={{ fontSize: 18, fontWeight: 900, color: s.color }}>{s.value}</div>
            <div style={{ fontSize: 10.5, color: 'rgba(148,163,184,.7)', fontWeight: 600, marginTop: 2 }}>{s.label}</div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function CareerPage({ onNav }: { onNav: NavFn }) {
  const [selected, setSelected] = useState(6)
  const active = MILESTONES.find(m => m.sem === selected)!
  const c = COLOR[active.status]

  return (
    <AppShell active="career" onNav={onNav} title="AI Career Roadmap">
      <div style={{ position: 'fixed', top: 80, right: -120, width: 500, height: 500, background: 'radial-gradient(circle,rgba(99,102,241,.07),transparent 70%)', borderRadius: '50%', pointerEvents: 'none', zIndex: 0 }} />

      <div style={{ position: 'relative', zIndex: 1 }}>
        <TrophyCard />

        <div style={{ display: 'grid', gridTemplateColumns: '260px 1fr', gap: 18 }}>

          {/* ── TIMELINE ── */}
          <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 22, padding: '20px 16px', boxShadow: '0 4px 24px rgba(0,0,0,.05)', height: 'fit-content' }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.6px', textTransform: 'uppercase', marginBottom: 16, paddingLeft: 8 }}>Semester Roadmap</div>

            {/* Progress bar */}
            <div style={{ margin: '0 8px 20px', height: 4, borderRadius: 4, background: '#f1f5f9', overflow: 'hidden' }}>
              <div style={{ height: '100%', width: `${(5 / 8) * 100}%`, background: 'linear-gradient(90deg,#22c55e,#06b6d4,#6366f1)', borderRadius: 4 }} />
            </div>

            <div style={{ position: 'relative' }}>
              {/* Vertical line */}
              <div style={{ position: 'absolute', left: 25, top: 18, bottom: 18, width: 2, background: 'linear-gradient(180deg,#22c55e,#06b6d4 62%,#94a3b8)', borderRadius: 2 }} />

              {MILESTONES.map((m, i) => {
                const isActive = selected === m.sem
                const col = COLOR[m.status]
                return (
                  <div key={m.sem} onClick={() => setSelected(m.sem)}
                    style={{ display: 'flex', gap: 12, alignItems: 'flex-start', padding: '10px 10px', borderRadius: 14, marginBottom: 4, cursor: 'pointer', position: 'relative', background: isActive ? col.bg : 'transparent', border: `1.5px solid ${isActive ? col.border : 'transparent'}`, transition: 'all .2s' }}
                    onMouseEnter={e => { if (!isActive) e.currentTarget.style.background = 'rgba(248,250,252,1)' }}
                    onMouseLeave={e => { if (!isActive) e.currentTarget.style.background = 'transparent' }}>

                    {/* Dot */}
                    <div style={{ flexShrink: 0, width: 18, height: 18, borderRadius: '50%', background: col.dot, border: `2.5px solid white`, boxShadow: `0 0 0 2px ${col.dot}`, display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1, marginTop: 1 }}>
                      {m.status === 'done' && <svg width="8" height="8" viewBox="0 0 12 12" fill="none"><path d="M2 6l3 3 5-5" stroke="white" strokeWidth="2" strokeLinecap="round"/></svg>}
                      {m.status === 'active' && <div style={{ width: 5, height: 5, borderRadius: '50%', background: 'white', animation: 'pulseG 1.5s ease-in-out infinite' }} />}
                    </div>

                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                        <span style={{ fontSize: 12.5, fontWeight: isActive ? 700 : 600, color: isActive ? col.text : '#374151', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: 130 }}>Sem {m.sem} · {m.title.split(' ').slice(0, 2).join(' ')}</span>
                        {m.status === 'active' && <span style={{ fontSize: 9.5, fontWeight: 700, color: '#6366f1', background: 'rgba(99,102,241,.1)', padding: '2px 6px', borderRadius: 8, flexShrink: 0 }}>NOW</span>}
                      </div>
                      <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2 }}>{m.date.split(' – ')[0]}</div>
                    </div>
                  </div>
                )
              })}
            </div>

            <div style={{ marginTop: 16, padding: '12px', borderRadius: 14, background: 'linear-gradient(135deg,rgba(6,182,212,.08),rgba(99,102,241,.08))', border: '1.5px solid rgba(99,102,241,.2)', textAlign: 'center' }}>
              <div style={{ fontSize: 12, fontWeight: 700, color: '#0f172a' }}>5 of 8 Semesters</div>
              <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2 }}>62.5% Journey Complete</div>
            </div>
          </div>

          {/* ── DETAIL PANEL ── */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>

            {/* Header */}
            <div style={{ background: c.bg, border: `1.5px solid ${c.border}`, borderRadius: 22, padding: '22px 26px', backdropFilter: 'blur(24px)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 10 }}>
                <div>
                  <div style={{ fontSize: 11, fontWeight: 700, color: c.text, textTransform: 'uppercase', letterSpacing: '0.6px', marginBottom: 5 }}>Semester {active.sem}</div>
                  <div style={{ fontSize: 22, fontWeight: 900, color: '#0f172a', letterSpacing: '-0.5px' }}>{active.title}</div>
                  <div style={{ fontSize: 13, color: '#64748b', marginTop: 4 }}>{active.date}</div>
                </div>
                <div style={{ padding: '5px 14px', borderRadius: 20, background: c.border, fontSize: 12, fontWeight: 700, color: c.text, border: `1.5px solid ${c.border}` }}>
                  {active.status === 'done' ? '✅ Completed' : active.status === 'active' ? '🔄 In Progress' : '⏳ Upcoming'}
                </div>
              </div>
              {active.highlight && (
                <div style={{ padding: '10px 14px', borderRadius: 12, background: 'rgba(255,255,255,.7)', border: '1px solid rgba(255,255,255,.9)', fontSize: 13, fontWeight: 600, color: '#374151', backdropFilter: 'blur(12px)' }}>
                  {active.highlight}
                </div>
              )}
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>

              {/* Skills */}
              <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '18px 20px', boxShadow: '0 4px 20px rgba(0,0,0,.05)' }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.5px', textTransform: 'uppercase', marginBottom: 12 }}>💡 Skills Acquired</div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                  {active.skills.map(s => <Chip key={s} label={s} color="#3b82f6" />)}
                </div>
              </div>

              {/* Certifications */}
              <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '18px 20px', boxShadow: '0 4px 20px rgba(0,0,0,.05)' }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.5px', textTransform: 'uppercase', marginBottom: 12 }}>🏅 Certifications</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {active.certs.map(cert => (
                    <div key={cert} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '7px 11px', borderRadius: 10, background: 'rgba(245,158,11,.07)', border: '1.5px solid rgba(245,158,11,.22)' }}>
                      <span style={{ fontSize: 14 }}>🎓</span>
                      <span style={{ fontSize: 12.5, fontWeight: 600, color: '#374151' }}>{cert}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Projects */}
              <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '18px 20px', boxShadow: '0 4px 20px rgba(0,0,0,.05)' }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.5px', textTransform: 'uppercase', marginBottom: 12 }}>🔨 Projects</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {active.projects.map((p, i) => (
                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '7px 11px', borderRadius: 10, background: 'rgba(99,102,241,.06)', border: '1.5px solid rgba(99,102,241,.2)' }}>
                      <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', flexShrink: 0 }} />
                      <span style={{ fontSize: 12.5, fontWeight: 600, color: '#374151' }}>{p}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Internship */}
              {active.internship ? (
                <div style={{ background: 'linear-gradient(135deg,rgba(6,182,212,.08),rgba(99,102,241,.1))', backdropFilter: 'blur(24px)', border: '1.5px solid rgba(99,102,241,.25)', borderRadius: 20, padding: '18px 20px' }}>
                  <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', letterSpacing: '0.5px', textTransform: 'uppercase', marginBottom: 12 }}>💼 Internship / Placement</div>
                  <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                    <span style={{ fontSize: 28, flexShrink: 0 }}>{active.status === 'done' ? '✅' : active.status === 'active' ? '🎯' : '⭐'}</span>
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a', lineHeight: 1.5 }}>{active.internship}</div>
                      {active.status !== 'done' && (
                        <div style={{ fontSize: 11.5, color: '#6366f1', fontWeight: 600, marginTop: 5 }}>AI predicts 78% success probability</div>
                      )}
                    </div>
                  </div>
                </div>
              ) : (
                <div style={{ background: 'rgba(255,255,255,.6)', backdropFilter: 'blur(16px)', border: '1.5px dashed rgba(148,163,184,.35)', borderRadius: 20, padding: '18px 20px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
                  <span style={{ fontSize: 30 }}>🔜</span>
                  <div style={{ fontSize: 13, fontWeight: 600, color: '#94a3b8', textAlign: 'center' }}>No internship this semester</div>
                </div>
              )}
            </div>

            {/* AI Tip for this semester */}
            <div style={{ background: 'linear-gradient(135deg,rgba(6,182,212,.06),rgba(99,102,241,.08))', backdropFilter: 'blur(24px)', border: '1.5px solid rgba(99,102,241,.2)', borderRadius: 20, padding: '18px 22px', display: 'flex', gap: 14, alignItems: 'center' }}>
              <div style={{ width: 42, height: 42, borderRadius: 13, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, boxShadow: '0 4px 14px rgba(99,102,241,.3)' }}>
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M12 3C8 3 5 6 5 9.5C5 11.2 5.7 12.7 6.8 13.8C6.4 14.5 6.2 15.2 6.2 16C6.2 18.8 8.3 21 11 21.5C11 21.5 11.4 22 12 22C12.6 22 13 21.5 13 21.5C15.7 21 17.8 18.8 17.8 16C17.8 15.2 17.6 14.5 17.2 13.8C18.3 12.7 19 11.2 19 9.5C19 6 16 3 12 3Z" fill="white"/></svg>
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a', marginBottom: 3 }}>
                  EduAI Tip for Semester {active.sem}
                </div>
                <div style={{ fontSize: 12.5, color: '#64748b', lineHeight: 1.6 }}>
                  {active.status === 'done'
                    ? `Great work this semester! Your consistent performance is building a strong foundation for placements.`
                    : active.status === 'active'
                    ? `Focus on your ${active.skills[0]} and ${active.skills[1]} skills. ${active.internship ? 'Your internship application is key — refine your GitHub portfolio.' : 'Start 2 side projects to strengthen your resume.'}`
                    : `Start preparing for Semester ${active.sem} now. ${active.certs[0]} certification would significantly boost your profile.`}
                </div>
              </div>
              <button onClick={() => onNav('chatbot')} style={{ padding: '9px 18px', borderRadius: 12, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 12.5, fontWeight: 700, fontFamily: 'Inter,sans-serif', whiteSpace: 'nowrap', boxShadow: '0 4px 14px rgba(99,102,241,.3)', flexShrink: 0 }}>Ask EduAI →</button>
            </div>

            {/* Placement readiness */}
            <div style={{ background: 'rgba(255,255,255,.88)', backdropFilter: 'blur(24px)', border: '1px solid rgba(255,255,255,.9)', borderRadius: 20, padding: '20px 24px', boxShadow: '0 4px 24px rgba(0,0,0,.05)' }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: '#0f172a', marginBottom: 16 }}>Placement Preparation Score</div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12 }}>
                {[
                  { label: 'DSA',      score: 72, color: '#3b82f6' },
                  { label: 'System Design', score: 45, color: '#f59e0b' },
                  { label: 'Projects', score: 85, color: '#22c55e' },
                  { label: 'Aptitude', score: 68, color: '#6366f1' },
                ].map(s => (
                  <div key={s.label} style={{ textAlign: 'center' }}>
                    <div style={{ position: 'relative', width: 60, height: 60, margin: '0 auto 8px' }}>
                      <svg width="60" height="60" viewBox="0 0 60 60" style={{ transform: 'rotate(-90deg)' }}>
                        <circle cx="30" cy="30" r="24" fill="none" stroke="#f1f5f9" strokeWidth="6"/>
                        <circle cx="30" cy="30" r="24" fill="none" stroke={s.color} strokeWidth="6"
                          strokeDasharray={`${(s.score / 100) * 150.8} 150.8`} strokeLinecap="round"/>
                      </svg>
                      <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13, fontWeight: 800, color: s.color }}>{s.score}</div>
                    </div>
                    <div style={{ fontSize: 11.5, fontWeight: 600, color: '#64748b' }}>{s.label}</div>
                  </div>
                ))}
              </div>
              <div style={{ marginTop: 16, display: 'flex', gap: 10 }}>
                <button onClick={() => onNav('testgen')} style={{ flex: 1, padding: '10px 0', borderRadius: 12, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 13, fontWeight: 700, fontFamily: 'Inter,sans-serif', boxShadow: '0 4px 14px rgba(99,102,241,.3)' }}>Practice Test</button>
                <button onClick={() => onNav('rag')} style={{ flex: 1, padding: '10px 0', borderRadius: 12, border: '1.5px solid rgba(99,102,241,.3)', cursor: 'pointer', background: 'rgba(255,255,255,.8)', color: '#6366f1', fontSize: 13, fontWeight: 700, fontFamily: 'Inter,sans-serif' }}>Study Resources</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  )
}
