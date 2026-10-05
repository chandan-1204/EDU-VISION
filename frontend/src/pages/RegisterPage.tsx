import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Logo, FullLogo, GradBtn, DarkPanel, GoogleIcon, MsIcon, GhIcon } from '../components/Shared'
import { verifyOtp, resendOtp } from '../services/api'
import { ROUTES } from '../router/routes'

type NavFn = (p: string) => void

interface InstitutionItem {
  id: string
  code: string
  name: string
}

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

export default function RegisterPage({ onNav }: { onNav?: NavFn }) {
  const navigate = useNavigate()
  const handleNav = (p: string) => {
    if (p === 'login') navigate(ROUTES.LOGIN)
    else if (p === 'landing') navigate(ROUTES.HOME)
    else navigate(p)
    if (onNav) onNav(p)
  }

  // Role selection
  type RegisterRole = 'student' | 'teacher' | 'admin'
  const [role, setRole] = useState<RegisterRole>('student')

  // Form fields
  const [fullName, setFullName] = useState('')
  const [collegeId, setCollegeId] = useState('61ffdc5b-3ba8-4b42-9d9a-396c2b30c30d')
  const [usn, setUsn] = useState('')
  const [branch, setBranch] = useState('Computer Science & Engineering')
  const [semester, setSemester] = useState(4)
  const [section, setSection] = useState('A')
  const [department, setDepartment] = useState('Computer Science & Engineering')
  const [teacherId, setTeacherId] = useState('')
  const [designation, setDesignation] = useState('Academic Administrator')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [agree, setAgree] = useState(false)

  // Passwords toggle
  const [showPw, setShowPw] = useState(false)
  const [showCpw, setShowCpw] = useState(false)

  // Lifecycle state
  const [step, setStep] = useState<'register' | 'verify_otp' | 'success'>('register')
  const [institutions, setInstitutions] = useState<InstitutionItem[]>([
    {
      id: '61ffdc5b-3ba8-4b42-9d9a-396c2b30c30d',
      code: 'SZ',
      name: 'Sampoorna Institute of Technology and Research',
    },
  ])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [infoMsg, setInfoMsg] = useState<string | null>(null)

  // OTP state
  const [otpCode, setOtpCode] = useState('')
  const [registeredEmail, setRegisteredEmail] = useState('')
  const [otpLoading, setOtpLoading] = useState(false)
  const [accountFinalStatus, setAccountFinalStatus] = useState<string>('')

  const BASE_URL = (import.meta as any).env?.VITE_API_URL ?? 'http://localhost:8000/api/v1'

  // Fetch active institutions with graceful fallback
  useEffect(() => {
    fetch(`${BASE_URL}/institutions`)
      .then(res => res.ok ? res.json() : [])
      .then((data: InstitutionItem[]) => {
        if (Array.isArray(data) && data.length > 0) {
          setInstitutions(data)
          setCollegeId(prev => (prev && data.some(d => d.id === prev)) ? prev : data[0].id)
        }
      })
      .catch(() => {
        // Fallback already in default state
      })
  }, [BASE_URL])

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setInfoMsg(null)

    if (!agree) {
      setError('Please agree to the Terms & Conditions and Privacy Policy.')
      return
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    if (!collegeId) {
      setError('Please select an institution / college.')
      return
    }

    const payload: Record<string, any> = {
      role,
      full_name: fullName.trim(),
      college_id: collegeId,
      email: email.trim().toLowerCase(),
      password,
      confirm_password: confirmPassword,
    }

    if (role === 'student') {
      if (!usn.trim()) {
        setError('Please enter your University Seat Number (USN).')
        return
      }
      payload.usn = usn.trim().toUpperCase()
      payload.branch = branch.trim()
      payload.semester = Number(semester)
      payload.section = section.trim().toUpperCase()
    } else if (role === 'teacher') {
      payload.department = department.trim() || 'Computer Science & Engineering'
      payload.branch = payload.department
      if (teacherId.trim()) {
        payload.teacher_id = teacherId.trim().toUpperCase()
      }
    } else if (role === 'admin') {
      payload.designation = designation.trim() || 'Academic Administrator'
    }

    setLoading(true)

    try {
      const res = await fetch(`${BASE_URL}/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      const data = await res.json()

      if (!res.ok) {
        throw new Error(data.detail || 'Registration failed. Please check your information.')
      }

      // Reset OTP code so user enters the code received in email
      setOtpCode('')

      // Success -> move to OTP verification step
      setRegisteredEmail(email.trim().toLowerCase())
      setStep('verify_otp')
      setInfoMsg('Account registered! A 6-digit verification code has been dispatched from eduvision2027@gmail.com to your email. Please check your inbox.')
    } catch (err: any) {
      setError(err.message || 'An unexpected error occurred during registration.')
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setInfoMsg(null)

    if (!otpCode.trim() || otpCode.trim().length !== 6) {
      setError('Please enter the valid 6-digit OTP code.')
      return
    }

    setOtpLoading(true)
    try {
      const res = await verifyOtp(registeredEmail, otpCode.trim())
      setAccountFinalStatus(res.status)
      setStep('success')
    } catch (err: any) {
      setError(err.message || 'Invalid or expired OTP code.')
    } finally {
      setOtpLoading(false)
    }
  }

  const handleResendOtp = async () => {
    setError(null)
    setInfoMsg(null)
    setOtpLoading(true)
    try {
      await resendOtp(registeredEmail)
      setOtpCode('')
      setInfoMsg('A fresh verification OTP has been sent from eduvision2027@gmail.com to your email.')
    } catch (err: any) {
      setError(err.message || 'Failed to resend OTP.')
    } finally {
      setOtpLoading(false)
    }
  }

  const eye = (show: boolean, toggle: () => void) => (
    <button type="button" onClick={toggle} style={{ border: 'none', background: 'none', cursor: 'pointer', color: '#94a3b8', display: 'flex', padding: 0 }}>
      {show
        ? <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
        : <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
      }
    </button>
  )

  return (
    <div style={{ display: 'flex', minHeight: '100vh', fontFamily: 'Inter,sans-serif' }}>
      {/* ── LEFT FORM AREA ── */}
      <div style={{ flex: '0 0 52%', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', background: '#fff', padding: '36px 42px', position: 'relative', overflowY: 'auto' }}>
        <div style={{ position: 'absolute', top: -90, right: -90, width: 320, height: 320, background: 'radial-gradient(circle,rgba(99,102,241,.055),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
        <div style={{ position: 'absolute', bottom: -60, left: -60, width: 240, height: 240, background: 'radial-gradient(circle,rgba(6,182,212,.045),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />

        <div style={{ width: '100%', maxWidth: 460, position: 'relative' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 }}>
            <Logo />
            <button onClick={() => handleNav('landing')} style={{ fontSize: 13, color: '#64748b', background: 'none', border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 5 }}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M19 12H5M12 5l-7 7 7 7"/></svg>
              Home
            </button>
          </div>

          {/* ────────── STEP 1: REGISTRATION FORM ────────── */}
          {step === 'register' && (
            <>
              {/* Role Selection Tabs */}
              <div style={{
                display: 'flex',
                background: '#f1f5f9',
                padding: 4,
                borderRadius: 14,
                marginBottom: 20,
                border: '1px solid #e2e8f0',
                gap: 4,
              }}>
                {[
                  { id: 'student', label: 'Student', icon: '🎓', desc: 'VTU Student' },
                  { id: 'teacher', label: 'Teacher / Faculty', icon: '👨‍🏫', desc: 'Evaluator' },
                  { id: 'admin', label: 'College Admin', icon: '🏛️', desc: 'Administration' },
                ].map(r => {
                  const isSel = role === r.id
                  return (
                    <button
                      key={r.id}
                      type="button"
                      onClick={() => { setRole(r.id as RegisterRole); setError(null); }}
                      style={{
                        flex: 1,
                        padding: '8px 8px',
                        borderRadius: 10,
                        border: 'none',
                        cursor: 'pointer',
                        fontFamily: 'Inter,sans-serif',
                        background: isSel ? 'linear-gradient(135deg, #06b6d4, #6366f1)' : 'transparent',
                        color: isSel ? '#ffffff' : '#64748b',
                        boxShadow: isSel ? '0 4px 12px rgba(99,102,241,.25)' : 'none',
                        transition: 'all .2s ease',
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        gap: 2,
                      }}
                    >
                      <span style={{ fontSize: 12, fontWeight: 700, display: 'flex', alignItems: 'center', gap: 5 }}>
                        <span>{r.icon}</span>
                        <span>{r.label}</span>
                      </span>
                      <span style={{ fontSize: 10, opacity: isSel ? 0.92 : 0.7 }}>{r.desc}</span>
                    </button>
                  )
                })}
              </div>

              <h1 style={{ fontSize: 25, fontWeight: 800, color: '#0f172a', letterSpacing: '-0.5px', marginBottom: 4 }}>
                {role === 'student' && 'Create Student Account'}
                {role === 'teacher' && 'Create Faculty Account'}
                {role === 'admin' && 'Create College Admin Account'}
              </h1>
              <p style={{ fontSize: 13, color: '#64748b', marginBottom: 18, lineHeight: 1.5 }}>
                {role === 'student' && 'Institution-verified academic registration for VTU students.'}
                {role === 'teacher' && 'Institutional portal for professors, evaluators, and academic mentors.'}
                {role === 'admin' && 'Administrative management and intelligence control portal for institutions.'}
              </p>

              {error && (
                <div style={{ padding: '12px 14px', borderRadius: 10, background: '#fef2f2', border: '1px solid #fecaca', color: '#b91c1c', fontSize: 13, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                  <span>{error}</span>
                </div>
              )}

              <form onSubmit={handleRegister}>
                {/* Full Name */}
                <div style={{ marginBottom: 12 }}>
                  <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Full Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={e => setFullName(e.target.value)}
                    placeholder={role === 'teacher' ? 'e.g. Prof. Ananya Sharma' : role === 'admin' ? 'e.g. Dr. K. N. Rao' : 'e.g. Ramesh Kumar'}
                    style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                  />
                </div>

                {/* College / Institution */}
                <div style={{ marginBottom: 12 }}>
                  <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Institution / College</label>
                  <select
                    required
                    value={collegeId}
                    onChange={e => setCollegeId(e.target.value)}
                    style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                  >
                    {institutions.map(inst => (
                      <option key={inst.id} value={inst.id}>
                        {inst.name} ({inst.code})
                      </option>
                    ))}
                  </select>
                </div>

                {/* Student specific: USN & Branch, Semester & Section */}
                {role === 'student' && (
                  <>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 12 }}>
                      <div>
                        <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>USN</label>
                        <input
                          type="text"
                          required
                          value={usn}
                          onChange={e => setUsn(e.target.value)}
                          placeholder="1SZ23CI002"
                          style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                        />
                      </div>
                      <div>
                        <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Branch</label>
                        <input
                          type="text"
                          value={branch}
                          onChange={e => setBranch(e.target.value)}
                          placeholder="CSE / ECE / ISE"
                          style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                        />
                      </div>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 12 }}>
                      <div>
                        <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Semester</label>
                        <select
                          value={semester}
                          onChange={e => setSemester(Number(e.target.value))}
                          style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                        >
                          {[1, 2, 3, 4, 5, 6, 7, 8].map(s => (
                            <option key={s} value={s}>Semester {s}</option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Section</label>
                        <input
                          type="text"
                          value={section}
                          onChange={e => setSection(e.target.value)}
                          placeholder="A"
                          maxLength={5}
                          style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                        />
                      </div>
                    </div>
                  </>
                )}

                {/* Teacher specific: Department & Teacher ID */}
                {role === 'teacher' && (
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginBottom: 12 }}>
                    <div>
                      <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Department</label>
                      <input
                        type="text"
                        required
                        value={department}
                        onChange={e => setDepartment(e.target.value)}
                        placeholder="Computer Science & Engg"
                        style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                      />
                    </div>
                    <div>
                      <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Teacher ID (Optional)</label>
                      <input
                        type="text"
                        value={teacherId}
                        onChange={e => setTeacherId(e.target.value)}
                        placeholder="e.g. SZ-CSE-101"
                        style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                      />
                    </div>
                  </div>
                )}

                {/* Admin specific: Designation */}
                {role === 'admin' && (
                  <div style={{ marginBottom: 12 }}>
                    <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Administrative Designation</label>
                    <input
                      type="text"
                      required
                      value={designation}
                      onChange={e => setDesignation(e.target.value)}
                      placeholder="e.g. Academic Administrator / Principal Office"
                      style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                    />
                  </div>
                )}

                {/* Email */}
                <div style={{ marginBottom: 12 }}>
                  <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>
                    {role === 'admin' ? 'Official / Administrator Email' : role === 'teacher' ? 'Faculty / Institutional Email' : 'Student Email Address'}
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={e => setEmail(e.target.value)}
                    placeholder={role === 'admin' ? 'admin@sz.edu' : role === 'teacher' ? 'faculty@sz.edu' : 'student@example.edu'}
                    style={{ width: '100%', boxSizing: 'border-box', padding: '10px 12px', borderRadius: 10, border: '1.5px solid #e2e8f0', background: '#f8fafc', fontSize: 13, color: '#0f172a', outline: 'none' }}
                  />
                </div>

                {/* Password */}
                <div style={{ marginBottom: 12 }}>
                  <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Password (min 8 chars, 1 uppercase, 1 special)</label>
                  <div style={{ display: 'flex', alignItems: 'center', padding: '0 12px', borderRadius: 10, background: '#f8fafc', border: '1.5px solid #e2e8f0' }}>
                    <input
                      type={showPw ? 'text' : 'password'}
                      required
                      minLength={8}
                      value={password}
                      onChange={e => setPassword(e.target.value)}
                      placeholder="••••••••••"
                      style={{ flex: 1, border: 'none', outline: 'none', background: 'transparent', fontSize: 13, color: '#0f172a', padding: '10px 0' }}
                    />
                    {eye(showPw, () => setShowPw(!showPw))}
                  </div>
                </div>

                {/* Confirm Password */}
                <div style={{ marginBottom: 16 }}>
                  <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 5 }}>Confirm Password</label>
                  <div style={{ display: 'flex', alignItems: 'center', padding: '0 12px', borderRadius: 10, background: '#f8fafc', border: '1.5px solid #e2e8f0' }}>
                    <input
                      type={showCpw ? 'text' : 'password'}
                      required
                      minLength={8}
                      value={confirmPassword}
                      onChange={e => setConfirmPassword(e.target.value)}
                      placeholder="••••••••••"
                      style={{ flex: 1, border: 'none', outline: 'none', background: 'transparent', fontSize: 13, color: '#0f172a', padding: '10px 0' }}
                    />
                    {eye(showCpw, () => setShowCpw(!showCpw))}
                  </div>
                </div>

                {/* Terms agreement */}
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8, marginBottom: 18 }}>
                  <input
                    type="checkbox"
                    id="agreeCheck"
                    checked={agree}
                    onChange={e => setAgree(e.target.checked)}
                    style={{ marginTop: 3, cursor: 'pointer' }}
                  />
                  <label htmlFor="agreeCheck" style={{ fontSize: 12, color: '#475569', lineHeight: 1.4, cursor: 'pointer' }}>
                    I acknowledge that accounts are subject to institutional verification and college governance.
                  </label>
                </div>

                <GradBtn type="submit">
                  {loading
                    ? 'Submitting Registration...'
                    : role === 'student'
                    ? 'Register as Student →'
                    : role === 'teacher'
                    ? 'Register as Faculty →'
                    : 'Register as Administrator →'}
                </GradBtn>
              </form>

              <div style={{ display: 'flex', alignItems: 'center', gap: 12, margin: '16px 0' }}>
                <div style={{ flex: 1, height: 1, background: '#e2e8f0' }} />
                <span style={{ fontSize: 11, color: '#94a3b8', fontWeight: 500 }}>or sign up with</span>
                <div style={{ flex: 1, height: 1, background: '#e2e8f0' }} />
              </div>

              <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
                <button type="button" onClick={() => {}} style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6, padding: '9px 4px', borderRadius: 10, border: '1px solid #e2e8f0', background: '#f8fafc', fontSize: 12, fontWeight: 600, color: '#475569', cursor: 'pointer' }}><GoogleIcon /> Google</button>
                <button type="button" onClick={() => {}} style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6, padding: '9px 4px', borderRadius: 10, border: '1px solid #e2e8f0', background: '#f8fafc', fontSize: 12, fontWeight: 600, color: '#475569', cursor: 'pointer' }}><MsIcon /> Microsoft</button>
                <button type="button" onClick={() => {}} style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6, padding: '9px 4px', borderRadius: 10, border: '1px solid #e2e8f0', background: '#f8fafc', fontSize: 12, fontWeight: 600, color: '#475569', cursor: 'pointer' }}><GhIcon /> GitHub</button>
              </div>

              <p style={{ textAlign: 'center', fontSize: 13, color: '#64748b', marginTop: 10 }}>
                Already have an account?{' '}
                <a href="#" onClick={e => { e.preventDefault(); handleNav('login') }} style={{ fontWeight: 700, textDecoration: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}>Login</a>
              </p>
            </>
          )}

          {/* ────────── STEP 2: OTP VERIFICATION ────────── */}
          {step === 'verify_otp' && (
            <div>
              <div style={{ width: 50, height: 50, borderRadius: 12, background: 'linear-gradient(135deg,#06b6d4,#6366f1)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', marginBottom: 16 }}>
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
              </div>

              <h2 style={{ fontSize: 24, fontWeight: 800, color: '#0f172a', marginBottom: 6 }}>Verify Your Identity</h2>
              <p style={{ fontSize: 13, color: '#64748b', lineHeight: 1.5, marginBottom: 18 }}>
                We sent a 6-digit verification OTP code from <strong style={{ color: '#0f172a' }}>eduvision2027@gmail.com</strong> to <strong>{registeredEmail}</strong>. Please check your inbox (and spam folder) and enter it below to confirm your account.
              </p>

              {infoMsg && (
                <div style={{ padding: '12px 14px', borderRadius: 10, background: '#f0fdf4', border: '1px solid #bbf7d0', color: '#15803d', fontSize: 13, marginBottom: 16 }}>
                  {infoMsg}
                </div>
              )}

              {error && (
                <div style={{ padding: '12px 14px', borderRadius: 10, background: '#fef2f2', border: '1px solid #fecaca', color: '#b91c1c', fontSize: 13, marginBottom: 16 }}>
                  {error}
                </div>
              )}

              <form onSubmit={handleVerifyOtp}>
                <div style={{ marginBottom: 18 }}>
                  <label style={{ display: 'block', fontSize: 12, fontWeight: 600, color: '#374151', marginBottom: 6 }}>6-Digit Verification Code</label>
                  <input
                    type="text"
                    required
                    maxLength={6}
                    value={otpCode}
                    onChange={e => setOtpCode(e.target.value.replace(/\D/g, ''))}
                    placeholder="123456"
                    style={{
                      width: '100%',
                      boxSizing: 'border-box',
                      padding: '14px 16px',
                      borderRadius: 12,
                      border: '2px solid #6366f1',
                      background: '#f8fafc',
                      fontSize: 22,
                      fontWeight: 700,
                      color: '#0f172a',
                      textAlign: 'center',
                      letterSpacing: '8px',
                      outline: 'none',
                    }}
                  />
                </div>

                <GradBtn type="submit">
                  {otpLoading ? 'Verifying OTP...' : 'Confirm & Verify OTP →'}
                </GradBtn>
              </form>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 18 }}>
                <button
                  type="button"
                  onClick={handleResendOtp}
                  disabled={otpLoading}
                  style={{ background: 'none', border: 'none', color: '#4f46e5', fontSize: 13, fontWeight: 600, cursor: 'pointer', padding: 0 }}
                >
                  Resend OTP Code
                </button>
                <button
                  type="button"
                  onClick={() => setStep('register')}
                  style={{ background: 'none', border: 'none', color: '#64748b', fontSize: 13, cursor: 'pointer', padding: 0 }}
                >
                  ← Edit details
                </button>
              </div>
            </div>
          )}

          {/* ────────── STEP 3: SUCCESS CONFIRMATION ────────── */}
          {step === 'success' && (
            <div style={{ textAlign: 'center', padding: '20px 0' }}>
              <div style={{ width: 64, height: 64, borderRadius: '50%', background: '#dcfce7', color: '#16a34a', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 16px auto' }}>
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"><polyline points="20 6 9 17 4 12"/></svg>
              </div>

              <h2 style={{ fontSize: 24, fontWeight: 800, color: '#0f172a', marginBottom: 8 }}>
                {accountFinalStatus === 'active'
                  ? `${role === 'admin' ? 'Admin' : role === 'teacher' ? 'Faculty' : 'Student'} Account Activated!`
                  : 'Application Submitted!'}
              </h2>

              <p style={{ fontSize: 14, color: '#475569', lineHeight: 1.6, marginBottom: 24 }}>
                {accountFinalStatus === 'active' ? (
                  role === 'admin'
                    ? 'Your administrator account has been verified and activated. You can now log in and access institutional governance, user provisioning, and institution-wide analytics.'
                    : role === 'teacher'
                    ? 'Your faculty account has been verified and activated. You can now log in to view cohort intelligence, diagnose learning gaps, and track interventions.'
                    : 'Your student account has been verified and activated. You can now log in to explore personalized mock exams, gap diagnostics, and learning recommendations.'
                ) : (
                  'Your email has been verified successfully. Your student profile is linked to your institution and is awaiting administrator approval before you can log in.'
                )}
              </p>

              <GradBtn onClick={() => handleNav('login')}>
                Proceed to Login →
              </GradBtn>
            </div>
          )}
        </div>
      </div>

      {/* ── RIGHT VISUAL PANEL ── */}
      <DarkPanel>
        <div style={{ marginBottom: 24 }}>
          <FullLogo dark height={46} />
        </div>
        <div style={{ position: 'relative', display: 'inline-block' }}>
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
          </div>
          <FloatingCharts />
        </div>

        <h2 style={{ marginTop: 28, fontSize: 23, fontWeight: 800, color: '#fff', letterSpacing: '-0.4px', lineHeight: 1.28 }}>
          Institution-Verified<br />
          <span style={{ background: 'linear-gradient(135deg,#06b6d4,#3b82f6,#a78bfa)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}>Identity & Security</span>
        </h2>

        <div style={{ display: 'flex', gap: 8, justifyContent: 'center', marginTop: 18, flexWrap: 'wrap' }}>
          {[['Institution Boundaries','#06b6d4'],['OTP Verified','#6366f1'],['Multi-College RBAC','#8b5cf6']].map(([l,c])=>(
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
