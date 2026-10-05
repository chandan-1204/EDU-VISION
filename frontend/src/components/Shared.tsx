import { useState } from 'react'

// ─── Logo ────────────────────────────────────────────────────────────────────
export function Logo({
  dark = false,
  size = 'default',
}: {
  dark?: boolean
  size?: 'default' | 'large' | 'compact'
}) {
  if (size === 'compact') {
    return (
      <img
        src="/edu_vision_icon.png"
        alt="EDU VISION"
        style={{ width: 34, height: 34, objectFit: 'contain', borderRadius: 8, flexShrink: 0 }}
      />
    )
  }

  const iconDim = size === 'large' ? 42 : 34
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
      <img
        src="/edu_vision_icon.png"
        alt="EDU VISION Emblem"
        style={{
          width: iconDim,
          height: iconDim,
          objectFit: 'contain',
          borderRadius: 8,
          flexShrink: 0,
          filter: 'drop-shadow(0 3px 8px rgba(6,182,212,.35))',
        }}
      />
      <div>
        <div style={{
          fontSize: size === 'large' ? 19 : 16.5,
          fontWeight: 800,
          letterSpacing: '-0.3px',
          background: dark
            ? 'linear-gradient(135deg,#38bdf8,#818cf8,#c084fc)'
            : 'linear-gradient(135deg,#0284c7 0%,#2563eb 50%,#4f46e5 100%)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          backgroundClip: 'text',
          lineHeight: 1.15,
        }}>
          EDU VISION
        </div>
        <div style={{
          fontSize: size === 'large' ? 10.5 : 9,
          color: dark ? 'rgba(148,163,184,.85)' : '#64748b',
          fontWeight: 700,
          letterSpacing: '0.4px',
          textTransform: 'uppercase',
          marginTop: 1,
        }}>
          Learn • Grow • Belong
        </div>
      </div>
    </div>
  )
}

// ─── Full Horizontal Logo with Tagline ───────────────────────────────────────
export function FullLogo({
  dark = false,
  height = 42,
}: {
  dark?: boolean
  height?: number
}) {
  return (
    <img
      src={dark ? '/edu_vision_logo_dark.png' : '/edu_vision_logo_light.png'}
      alt="EDU VISION — Learn • Grow • Belong"
      style={{
        height,
        width: 'auto',
        maxWidth: '100%',
        objectFit: 'contain',
        display: 'block',
      }}
    />
  )
}

// ─── AI Mascot Avatar ───────────────────────────────────────────────────────
export function AIBotAvatar({
  size = 40,
  glow = true,
}: {
  size?: number
  glow?: boolean
}) {
  return (
    <img
      src="/edu_vision_ai_bot.png"
      alt="EDU-VISION AI Assistant"
      style={{
        width: size,
        height: size,
        borderRadius: '50%',
        objectFit: 'cover',
        boxShadow: glow ? '0 4px 16px rgba(6,182,212,.4)' : 'none',
        border: '2px solid rgba(255,255,255,.9)',
        flexShrink: 0,
      }}
    />
  )
}


// ─── AI Brain ────────────────────────────────────────────────────────────────
export function AIBrain({ size = 380 }: { size?: number }) {
  const s = size / 380
  return (
    <div style={{ position: 'relative', display: 'flex', alignItems: 'center', justifyContent: 'center', width: size, height: size }}>
      <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle,rgba(99,102,241,.16) 0%,rgba(6,182,212,.09) 52%,transparent 72%)', animation: 'pulseG 3s ease-in-out infinite' }} />
      <div style={{ position: 'absolute', width: size * .9, height: size * .9, borderRadius: '50%', border: '1.5px solid transparent', borderTopColor: 'rgba(99,102,241,.8)', borderRightColor: 'rgba(6,182,212,.5)', borderBottomColor: 'rgba(99,102,241,.15)', borderLeftColor: 'rgba(6,182,212,.15)', animation: 'spinSlow 18s linear infinite' }} />
      <div style={{ position: 'absolute', width: size * .73, height: size * .73, borderRadius: '50%', border: '1px solid transparent', borderBottomColor: 'rgba(6,182,212,.7)', borderLeftColor: 'rgba(139,92,246,.5)', borderTopColor: 'rgba(6,182,212,.12)', borderRightColor: 'transparent', animation: 'spinRev 13s linear infinite', transform: 'rotate(45deg)' }} />
      <div style={{ position: 'absolute', width: size * .57, height: size * .57, borderRadius: '50%', border: '1px solid rgba(139,92,246,.22)', borderTopColor: 'rgba(139,92,246,.6)', animation: 'spinSlow 10s linear infinite', transform: 'rotate(-30deg)' }} />
      <div style={{ position: 'relative', width: size * .52, height: size * .52 }}>
        <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle at 33% 30%,rgba(255,255,255,.88) 0%,rgba(6,182,212,.45) 30%,rgba(99,102,241,.65) 60%,rgba(79,70,229,.88) 100%)', boxShadow: `0 0 ${52 * s}px rgba(99,102,241,.55),0 0 ${100 * s}px rgba(6,182,212,.28),inset 0 0 ${50 * s}px rgba(255,255,255,.18)` }} />
        <div style={{ position: 'absolute', inset: '13%', borderRadius: '50%', background: 'radial-gradient(circle at 28% 28%,rgba(255,255,255,.78) 0%,rgba(147,197,253,.35) 38%,transparent 65%)' }} />
        <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg width={size * .46} height={size * .46} viewBox="0 0 200 200" fill="none">
            <path d="M100 32C72 32 48 55 48 80C48 92 53 103 61 111C58 116 56 122 56 128C56 148 71 164 90 168C90 168 94 174 100 174C106 174 110 168 110 168C129 164 144 148 144 128C144 122 142 116 139 111C147 103 152 92 152 80C152 55 128 32 100 32Z" fill="none" stroke="rgba(255,255,255,.85)" strokeWidth="2" />
            <path d="M100 37 L100 168" stroke="rgba(255,255,255,.4)" strokeWidth="1.5" strokeDasharray="4 3" />
            <path d="M72 62 Q62 73 67 85 Q72 97 66 108 Q60 119 68 128" stroke="rgba(6,182,212,.9)" strokeWidth="1.5" fill="none" />
            <path d="M82 52 Q74 61 77 73 Q80 85 73 95" stroke="rgba(6,182,212,.65)" strokeWidth="1" fill="none" />
            <path d="M58 90 L78 90M60 107 L80 107M62 124 L82 124" stroke="rgba(6,182,212,.55)" strokeWidth="1" />
            <path d="M128 62 Q138 73 133 85 Q128 97 134 108 Q140 119 132 128" stroke="rgba(99,102,241,.9)" strokeWidth="1.5" fill="none" />
            <path d="M118 52 Q126 61 123 73 Q120 85 127 95" stroke="rgba(99,102,241,.65)" strokeWidth="1" fill="none" />
            <path d="M122 90 L142 90M120 107 L140 107M118 124 L138 124" stroke="rgba(99,102,241,.55)" strokeWidth="1" />
            {[[72,62],[82,52],[67,85],[68,128],[73,95],[58,90],[66,108],[128,62],[118,52],[133,85],[132,128],[127,95],[142,90],[134,108],[100,92],[100,112],[100,132]].map(([cx, cy], i) => (
              <circle key={i} cx={cx} cy={cy} r="3" fill="rgba(255,255,255,.92)" stroke={i < 7 ? 'rgba(6,182,212,.8)' : i < 14 ? 'rgba(99,102,241,.8)' : 'rgba(255,255,255,.5)'} strokeWidth="1" />
            ))}
            <rect x="87" y="87" width="26" height="26" rx="6" fill="rgba(255,255,255,.14)" stroke="rgba(255,255,255,.55)" strokeWidth="1" />
            <text x="100" y="105" textAnchor="middle" fill="white" fontSize="9" fontWeight="700" fontFamily="Inter">EV</text>
            {[[86,46],[114,46],[50,72],[150,72],[49,112],[151,112],[66,148],[134,148]].map(([cx, cy], i) => (
              <circle key={`d${i}`} cx={cx} cy={cy} r="2.5" fill={i % 2 === 0 ? 'rgba(6,182,212,.9)' : 'rgba(99,102,241,.9)'} />
            ))}
            <path d="M48 80 L34 80M152 80 L166 80" stroke="rgba(6,182,212,.55)" strokeWidth="1" strokeDasharray="3 2" />
          </svg>
        </div>
        <div style={{ position: 'absolute', top: '11%', left: '16%', width: '34%', height: '24%', background: 'radial-gradient(ellipse,rgba(255,255,255,.82) 0%,transparent 70%)', borderRadius: '50%', transform: 'rotate(-20deg)' }} />
      </div>
      {[0, 72, 144, 216, 288].map((deg, i) => (
        <div key={i} style={{ position: 'absolute', width: 8 * s, height: 8 * s, background: i % 2 === 0 ? 'linear-gradient(135deg,#06b6d4,#3b82f6)' : 'linear-gradient(135deg,#6366f1,#8b5cf6)', borderRadius: '50%', boxShadow: '0 0 8px rgba(99,102,241,.6)', left: `calc(50% + ${Math.cos(deg * Math.PI / 180) * size * .47}px)`, top: `calc(50% + ${Math.sin(deg * Math.PI / 180) * size * .47}px)`, transform: 'translate(-50%,-50%)' }} />
      ))}
    </div>
  )
}

// ─── Gradient Button ─────────────────────────────────────────────────────────
export function GradBtn({ children, onClick, type = 'button', style: extra }: { children: React.ReactNode; onClick?: () => void; type?: 'button' | 'submit'; style?: React.CSSProperties }) {
  const [hov, setHov] = useState(false)
  return (
    <button type={type} onClick={onClick} onMouseEnter={() => setHov(true)} onMouseLeave={() => setHov(false)}
      style={{ width: '100%', padding: '14px', borderRadius: 14, border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif', fontSize: 15, fontWeight: 700, color: 'white', background: 'linear-gradient(135deg,#06b6d4 0%,#3b82f6 50%,#6366f1 100%)', backgroundSize: '200% 200%', animation: 'gradShift 4s ease infinite', boxShadow: hov ? '0 10px 32px rgba(99,102,241,.52)' : '0 6px 22px rgba(99,102,241,.35)', transform: hov ? 'translateY(-1px)' : 'translateY(0)', transition: 'box-shadow .25s,transform .25s', ...extra }}>
      {children}
    </button>
  )
}

// ─── Input Field ─────────────────────────────────────────────────────────────
export function Field({ label, type = 'text', placeholder, icon }: { label: string; type?: string; placeholder: string; icon: React.ReactNode }) {
  const [foc, setFoc] = useState(false)
  return (
    <div style={{ marginBottom: 14 }}>
      <label style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#374151', marginBottom: 6 }}>{label}</label>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '0 13px', borderRadius: 12, background: foc ? '#fff' : '#f8fafc', border: `1.5px solid ${foc ? '#6366f1' : '#e2e8f0'}`, boxShadow: foc ? '0 0 0 3px rgba(99,102,241,.11)' : 'none', transition: 'all .2s' }}>
        <span style={{ color: foc ? '#6366f1' : '#94a3b8', display: 'flex', flexShrink: 0 }}>{icon}</span>
        <input type={type} placeholder={placeholder} onFocus={() => setFoc(true)} onBlur={() => setFoc(false)} style={{ flex: 1, border: 'none', outline: 'none', background: 'transparent', fontSize: 14, color: '#0f172a', padding: '12px 0', fontFamily: 'Inter,sans-serif' }} />
      </div>
    </div>
  )
}

// ─── Social Button ────────────────────────────────────────────────────────────
export function SocialBtn({ icon, label, onClick }: { icon: React.ReactNode; label: string; onClick?: () => void }) {
  const [hov, setHov] = useState(false)
  return (
    <button type="button" onClick={onClick} onMouseEnter={() => setHov(true)} onMouseLeave={() => setHov(false)}
      style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 7, padding: '11px 6px', borderRadius: 12, cursor: 'pointer', background: hov ? 'rgba(99,102,241,.05)' : '#f8fafc', border: `1.5px solid ${hov ? 'rgba(99,102,241,.28)' : '#e2e8f0'}`, transition: 'all .22s', fontSize: 13, fontWeight: 600, color: '#374151', fontFamily: 'Inter,sans-serif' }}>
      {icon}<span>{label}</span>
    </button>
  )
}

// ─── Dark right panel wrapper ─────────────────────────────────────────────────
export function DarkPanel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ flex: 1, position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', background: 'linear-gradient(145deg,#0f172a 0%,#1e1b4b 45%,#0c4a6e 100%)', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', inset: 0, opacity: .07, backgroundImage: 'linear-gradient(rgba(255,255,255,.5) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.5) 1px,transparent 1px)', backgroundSize: '40px 40px', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', top: -90, right: -90, width: 360, height: 360, background: 'radial-gradient(circle,rgba(99,102,241,.22),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
      <div style={{ position: 'absolute', bottom: -60, left: -60, width: 280, height: 280, background: 'radial-gradient(circle,rgba(6,182,212,.18),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
      <div style={{ position: 'relative', textAlign: 'center', padding: '0 32px' }}>{children}</div>
    </div>
  )
}

// ─── Social icons ─────────────────────────────────────────────────────────────
export const GoogleIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24">
    <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4" />
    <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853" />
    <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05" />
    <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335" />
  </svg>
)
export const MsIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24">
    <rect x="1" y="1" width="10.5" height="10.5" fill="#F25022" /><rect x="12.5" y="1" width="10.5" height="10.5" fill="#7FBA00" />
    <rect x="1" y="12.5" width="10.5" height="10.5" fill="#00A4EF" /><rect x="12.5" y="12.5" width="10.5" height="10.5" fill="#FFB900" />
  </svg>
)
export const GhIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="#1f2937">
    <path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0 0 24 12c0-6.63-5.37-12-12-12z" />
  </svg>
)
