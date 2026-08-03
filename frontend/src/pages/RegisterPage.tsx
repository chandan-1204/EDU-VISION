import { useState } from 'react'
import { Logo, GradBtn, Field, SocialBtn, DarkPanel, GoogleIcon, MsIcon, GhIcon } from '../components/Shared'

type NavFn = (p: string) => void

function FloatingCharts() {
  return (
    <>
      {/* SGPA line chart card */}
      <div style={{ position: 'absolute', top: 55, right: -44, padding: '12px 16px', borderRadius: 14, background: 'rgba(255,255,255,.12)', backdropFilter: 'blur(18px)', border: '1px solid rgba(255,255,255,.22)', boxShadow: '0 6px 24px rgba(99,102,241,.2)', animation: 'floatA 7s ease-in-out infinite', minWidth: 144 }}>
        <div style={{ fontSize: 10, color: 'rgba(255,255,255,.6)', marginBottom: 6 }}>SGPA Trend</div>
        <svg width="112" height="44" viewBox="0 0 112 44">
          <polyline points="0,38 18,28 36,32 54,18 72,22 90,10 112,14" fill="none" stroke="rgba(6,182,212,.85)" strokeWidth="2" strokeLinejoin="round" />
          <polyline points="0,38 18,28 36,32 54,18 72,22 90,10 112,14 112,44 0,44" fill="rgba(6,182,212,.1)" />
          {[[0,38],[18,28],[36,32],[54,18],[72,22],[90,10],[112,14]].map(([x,y],i) => (
            <circle key={i} cx={x} cy={y} r="3" fill="#06b6d4" />
          ))}
        </svg>
      </div>

      {/* Donut chart card */}
      <div style={{ position: 'absolute', bottom: 90, left: -52, padding: '12px 16px', borderRadius: 14, background: 'rgba(255,255,255,.12)', backdropFilter: 'blur(18px)', border: '1px solid rgba(255,255,255,.22)', boxShadow: '0 6px 24px rgba(6,182,212,.18)', animation: 'floatB 9s ease-in-out infinite', minWidth: 134 }}>
        <div style={{ fontSize: 10, color: 'rgba(255,255,255,.6)', marginBottom: 8 }}>Subjects</div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <svg width="44" height="44" viewBox="0 0 44 44">
            <circle cx="22" cy="22" r="16" fill="none" stroke="rgba(255,255,255,.08)" strokeWidth="8" />
            <circle cx="22" cy="22" r="16" fill="none" stroke="#06b6d4" strokeWidth="8" strokeDasharray="60 41" strokeDashoffset="0" />
            <circle cx="22" cy="22" r="16" fill="none" stroke="#6366f1" strokeWidth="8" strokeDasharray="25 76" strokeDashoffset="-60" />
            <circle cx="22" cy="22" r="16" fill="none" stroke="#8b5cf6" strokeWidth="8" strokeDasharray="16 85" strokeDashoffset="-85" />
          </svg>
          <div>
            {[['DSA','#06b6d4'],['DBMS','#6366f1'],['OS','#8b5cf6']].map(([n,c])=>(
              <div key={n} style={{ display:'flex', alignItems:'center', gap:5, marginBottom:3 }}>
                <div style={{ width:6, height:6, borderRadius:'50%', background:c }}/>
                <span style={{ fontSize:10, color:'rgba(255,255,255,.75)' }}>{n}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* SGPA prediction badge */}
      <div style={{ position: 'absolute', bottom: 28, right: -36, padding: '10px 14px', borderRadius: 14, background: 'rgba(255,255,255,.12)', backdropFilter: 'blur(18px)', border: '1px solid rgba(255,255,255,.22)', animation: 'floatA 8s ease-in-out infinite reverse', minWidth: 122 }}>
        <div style={{ fontSize: 10, color: 'rgba(255,255,255,.6)', marginBottom: 4 }}>Predicted SGPA</div>
        <div style={{ fontSize: 22, fontWeight: 800, color: '#fff' }}>8.45<span style={{ fontSize: 12, color: 'rgba(255,255,255,.45)' }}>/10</span></div>
        <div style={{ fontSize: 10, color: '#34d399', marginTop: 2 }}>High Confidence ✓</div>
      </div>

      {/* Accuracy bar card */}
      <div style={{ position: 'absolute', top: 18, left: '50%', transform: 'translateX(-50%)', padding: '6px 14px', borderRadius: 20, whiteSpace: 'nowrap', background: 'rgba(255,255,255,.12)', backdropFilter: 'blur(12px)', border: '1px solid rgba(255,255,255,.24)', display: 'flex', alignItems: 'center', gap: 6, animation: 'floatA 7s ease-in-out infinite' }}>
        <div style={{ width: 7, height: 7, background: '#22c55e', borderRadius: '50%', boxShadow: '0 0 6px #22c55e' }} />
        <span style={{ fontSize: 11, fontWeight: 600, color: 'rgba(255,255,255,.9)' }}>AI Online · Analyzing</span>
      </div>
    </>
  )
}

export default function RegisterPage({ onNav }: { onNav: NavFn }) {
  const [agree, setAgree] = useState(false)
  const [showPw, setShowPw] = useState(false)
  const [showCpw, setShowCpw] = useState(false)
  const [pwFoc, setPwFoc] = useState(false)
  const [cpwFoc, setCpwFoc] = useState(false)

  const eye = (show: boolean, toggle: () => void) => (
    <button onClick={toggle} style={{ border: 'none', background: 'none', cursor: 'pointer', color: '#94a3b8', display: 'flex', padding: 0 }}>
      {show
        ? <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
        : <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
      }
    </button>
  )

  const PwField = ({ label, show, toggle, foc, setFoc }: any) => (
    <div style={{ marginBottom: 14 }}>
      <label style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#374151', marginBottom: 6 }}>{label}</label>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '0 13px', borderRadius: 12, background: foc ? '#fff' : '#f8fafc', border: `1.5px solid ${foc ? '#6366f1' : '#e2e8f0'}`, boxShadow: foc ? '0 0 0 3px rgba(99,102,241,.11)' : 'none', transition: 'all .2s' }}>
        <span style={{ color: foc ? '#6366f1' : '#94a3b8', display: 'flex', flexShrink: 0 }}>
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
        </span>
        <input type={show ? 'text' : 'password'} placeholder="••••••••••" onFocus={() => setFoc(true)} onBlur={() => setFoc(false)} style={{ flex: 1, border: 'none', outline: 'none', background: 'transparent', fontSize: 14, color: '#0f172a', padding: '12px 0', fontFamily: 'Inter,sans-serif' }} />
        {eye(show, toggle)}
      </div>
    </div>
  )

  return (
    <div style={{ display: 'flex', minHeight: '100vh', fontFamily: 'Inter,sans-serif' }}>
      {/* ── LEFT ── */}
      <div style={{ flex: '0 0 50%', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', background: '#fff', padding: '36px 36px', position: 'relative', overflow: 'hidden' }}>
        <div style={{ position: 'absolute', top: -90, right: -90, width: 320, height: 320, background: 'radial-gradient(circle,rgba(99,102,241,.055),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
        <div style={{ position: 'absolute', bottom: -60, left: -60, width: 240, height: 240, background: 'radial-gradient(circle,rgba(6,182,212,.045),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />

        <div style={{ width: '100%', maxWidth: 420, position: 'relative' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 26 }}>
            <Logo />
            <button onClick={() => onNav('landing')} style={{ fontSize: 13, color: '#64748b', background: 'none', border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 5 }}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M19 12H5M12 5l-7 7 7 7"/></svg>
              Home
            </button>
          </div>

          <h1 style={{ fontSize: 26, fontWeight: 800, color: '#0f172a', letterSpacing: '-0.5px', marginBottom: 4 }}>Create Your Account</h1>
          <p style={{ fontSize: 14, color: '#64748b', marginBottom: 24, lineHeight: 1.6 }}>Start your intelligent learning journey</p>

          <Field label="Full Name" placeholder="Chandan P R"
            icon={<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>} />
          <Field label="USN" placeholder="1XX22XX123"
            icon={<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>} />
          <Field label="Email" type="email" placeholder="chandanpr@vtustudent.in"
            icon={<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/></svg>} />
          <PwField label="Password" show={showPw} toggle={() => setShowPw(!showPw)} foc={pwFoc} setFoc={setPwFoc} />
          <PwField label="Confirm Password" show={showCpw} toggle={() => setShowCpw(!showCpw)} foc={cpwFoc} setFoc={setCpwFoc} />

          <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10, marginBottom: 20 }}>
            <div onClick={() => setAgree(!agree)} style={{ width: 18, height: 18, borderRadius: 5, marginTop: 2, background: agree ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : '#fff', border: `1.5px solid ${agree ? 'transparent' : '#cbd5e1'}`, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer', flexShrink: 0, transition: 'all .2s', boxShadow: agree ? '0 2px 8px rgba(99,102,241,.3)' : 'none' }}>
              {agree && <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3"><path d="M5 13l4 4L19 7"/></svg>}
            </div>
            <span style={{ fontSize: 13, color: '#374151', lineHeight: 1.6 }}>
              I agree to the{' '}
              <a href="#" style={{ fontWeight: 600, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text', textDecoration: 'none' }}>Terms & Conditions</a>
              {' '}and{' '}
              <a href="#" style={{ fontWeight: 600, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text', textDecoration: 'none' }}>Privacy Policy</a>
            </span>
          </div>

          <GradBtn onClick={() => onNav('login')}>Register →</GradBtn>

          <div style={{ display: 'flex', alignItems: 'center', gap: 12, margin: '18px 0' }}>
            <div style={{ flex: 1, height: 1, background: '#e2e8f0' }} />
            <span style={{ fontSize: 12, color: '#94a3b8', fontWeight: 500 }}>or sign up with</span>
            <div style={{ flex: 1, height: 1, background: '#e2e8f0' }} />
          </div>

          <div style={{ display: 'flex', gap: 10, marginBottom: 20 }}>
            <SocialBtn label="Google" icon={<GoogleIcon />} />
            <SocialBtn label="Microsoft" icon={<MsIcon />} />
            <SocialBtn label="GitHub" icon={<GhIcon />} />
          </div>

          <p style={{ textAlign: 'center', fontSize: 13, color: '#64748b' }}>
            Already have an account?{' '}
            <a href="#" onClick={e => { e.preventDefault(); onNav('login') }} style={{ fontWeight: 700, textDecoration: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}>Login</a>
          </p>
        </div>
      </div>

      {/* ── RIGHT ── */}
      <DarkPanel>
        <div style={{ position: 'relative', display: 'inline-block' }}>
          {/* Inline brain (smaller) */}
          <div style={{ position: 'relative', display: 'flex', alignItems: 'center', justifyContent: 'center', width: 300, height: 300 }}>
            <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle,rgba(99,102,241,.16) 0%,rgba(6,182,212,.09) 52%,transparent 72%)', animation: 'pulseG 3s ease-in-out infinite' }} />
            <div style={{ position: 'absolute', width: 270, height: 270, borderRadius: '50%', border: '1.5px solid transparent', borderTopColor: 'rgba(99,102,241,.8)', borderRightColor: 'rgba(6,182,212,.5)', borderBottomColor: 'rgba(99,102,241,.15)', borderLeftColor: 'rgba(6,182,212,.15)', animation: 'spinSlow 18s linear infinite' }} />
            <div style={{ position: 'absolute', width: 220, height: 220, borderRadius: '50%', border: '1px solid transparent', borderBottomColor: 'rgba(6,182,212,.7)', borderLeftColor: 'rgba(139,92,246,.5)', animation: 'spinRev 13s linear infinite', transform: 'rotate(45deg)' }} />
            <div style={{ position: 'relative', width: 156, height: 156 }}>
              <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle at 33% 30%,rgba(255,255,255,.88) 0%,rgba(6,182,212,.45) 30%,rgba(99,102,241,.65) 60%,rgba(79,70,229,.88) 100%)', boxShadow: '0 0 45px rgba(99,102,241,.55),0 0 90px rgba(6,182,212,.28),inset 0 0 45px rgba(255,255,255,.18)' }} />
              <div style={{ position: 'absolute', inset: '13%', borderRadius: '50%', background: 'radial-gradient(circle at 28% 28%,rgba(255,255,255,.78) 0%,rgba(147,197,253,.35) 38%,transparent 65%)' }} />
              <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <svg width="120" height="120" viewBox="0 0 200 200" fill="none">
                  <path d="M100 32C72 32 48 55 48 80C48 92 53 103 61 111C58 116 56 122 56 128C56 148 71 164 90 168C90 168 94 174 100 174C106 174 110 168 110 168C129 164 144 148 144 128C144 122 142 116 139 111C147 103 152 92 152 80C152 55 128 32 100 32Z" fill="none" stroke="rgba(255,255,255,.85)" strokeWidth="2"/>
                  <path d="M100 37 L100 168" stroke="rgba(255,255,255,.4)" strokeWidth="1.5" strokeDasharray="4 3"/>
                  <path d="M72 62 Q62 73 67 85 Q72 97 66 108 Q60 119 68 128" stroke="rgba(6,182,212,.9)" strokeWidth="1.5" fill="none"/>
                  <path d="M128 62 Q138 73 133 85 Q128 97 134 108 Q140 119 132 128" stroke="rgba(99,102,241,.9)" strokeWidth="1.5" fill="none"/>
                  {[[72,62],[67,85],[73,95],[66,108],[128,62],[133,85],[127,95],[134,108],[100,92],[100,112]].map(([cx,cy],i)=>(
                    <circle key={i} cx={cx} cy={cy} r="3" fill="rgba(255,255,255,.92)" stroke={i<4?'rgba(6,182,212,.8)':i<8?'rgba(99,102,241,.8)':'rgba(255,255,255,.5)'} strokeWidth="1"/>
                  ))}
                  <rect x="87" y="87" width="26" height="26" rx="6" fill="rgba(255,255,255,.14)" stroke="rgba(255,255,255,.55)" strokeWidth="1"/>
                  <text x="100" y="105" textAnchor="middle" fill="white" fontSize="9" fontWeight="700" fontFamily="Inter">EV</text>
                </svg>
              </div>
            </div>
            {[0,72,144,216,288].map((deg,i)=>(
              <div key={i} style={{ position:'absolute', width:7, height:7, background:i%2===0?'linear-gradient(135deg,#06b6d4,#3b82f6)':'linear-gradient(135deg,#6366f1,#8b5cf6)', borderRadius:'50%', boxShadow:'0 0 7px rgba(99,102,241,.65)', left:`calc(50% + ${Math.cos(deg*Math.PI/180)*141}px)`, top:`calc(50% + ${Math.sin(deg*Math.PI/180)*141}px)`, transform:'translate(-50%,-50%)' }}/>
            ))}
          </div>
          <FloatingCharts />
        </div>

        <h2 style={{ marginTop: 28, fontSize: 23, fontWeight: 800, color: '#fff', letterSpacing: '-0.4px', lineHeight: 1.28 }}>
          AI is Analyzing Your<br />
          <span style={{ background: 'linear-gradient(135deg,#06b6d4,#3b82f6,#a78bfa)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}>Academic Potential</span>
        </h2>

        <div style={{ display: 'flex', gap: 8, justifyContent: 'center', marginTop: 18, flexWrap: 'wrap' }}>
          {[['Collecting Data','#06b6d4'],['Analyzing Patterns','#6366f1'],['Generating Insights','#8b5cf6']].map(([l,c])=>(
            <div key={l} style={{ padding: '5px 12px', borderRadius: 20, background: 'rgba(255,255,255,.08)', border: '1px solid rgba(255,255,255,.14)', display: 'flex', alignItems: 'center', gap: 5 }}>
              <div style={{ width: 6, height: 6, borderRadius: '50%', background: c, boxShadow: `0 0 5px ${c}` }} />
              <span style={{ fontSize: 11, color: 'rgba(255,255,255,.8)', fontWeight: 500 }}>{l}</span>
            </div>
          ))}
        </div>
      </DarkPanel>
    </div>
  )
}
