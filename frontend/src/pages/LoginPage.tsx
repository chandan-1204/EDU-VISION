import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Logo, FullLogo, AIBrain, GradBtn, SocialBtn, DarkPanel, GoogleIcon, MsIcon, GhIcon } from '../components/Shared'
import { LanguageSelector } from '../components/LanguageSelector'
import { useAuth } from '../context/AuthContext'
import { getRoleHome, sanitizeReturnTo } from '../router/navigation'
import { ROUTES } from '../router/routes'
import { getApiBaseUrl, setCustomApiUrl } from '../services/api'

type NavFn = (p: string) => void

export default function LoginPage({ onNav }: { onNav?: NavFn }) {
  const { t } = useTranslation(['auth', 'common', 'errors', 'navigation'])
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { login, loginWithToken } = useAuth()

  const rawReturnTo = searchParams.get('returnTo')
  const returnTo = sanitizeReturnTo(rawReturnTo)

  const handleNav = (target: string) => {
    navigate(target)
    if (onNav) onNav(target)
  }

  const emailRef    = useRef<HTMLInputElement>(null)
  const passwordRef = useRef<HTMLInputElement>(null)

  const [remember,  setRemember]  = useState(false)
  const [showPw,    setShowPw]    = useState(false)
  const [pwFoc,     setPwFoc]     = useState(false)
  const [emailFoc,  setEmailFoc]  = useState(false)
  const [loading,   setLoading]   = useState(false)
  const [ssoLoading, setSsoLoading] = useState(false)
  const [error,     setError]     = useState<string | null>(null)

  // Server URL configuration for mobile / emulator
  const [showServerModal, setShowServerModal] = useState(false)
  const [serverUrlInput, setServerUrlInput] = useState(() => getApiBaseUrl())
  const [pingStatus, setPingStatus] = useState<'idle' | 'testing' | 'success' | 'error'>('idle')
  const [pingMsg, setPingMsg] = useState<string | null>(null)

  const BASE_URL = getApiBaseUrl()

  const eyeOff = <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
  const eyeOn  = <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>

  // ── Process SSO Callback / Tickets on Mount ──────────────────────────────
  useEffect(() => {
    const processCallback = async () => {
      if (typeof window === 'undefined') return

      // Check query params in window.location.search or window.location.hash
      const currentSearch = new URLSearchParams(window.location.search)
      const hashQuery = window.location.hash.includes('?')
        ? window.location.hash.substring(window.location.hash.indexOf('?') + 1)
        : ''
      const hashParams = new URLSearchParams(hashQuery)

      const ssoTicket = currentSearch.get('sso_ticket') || hashParams.get('sso_ticket')
      const ssoError  = currentSearch.get('sso_error')  || hashParams.get('sso_error')
      const code      = currentSearch.get('code')       || hashParams.get('code')
      const state     = currentSearch.get('state')      || hashParams.get('state')

      // Clean URL query immediately to prevent replay or history leakage
      if (ssoTicket || ssoError || code) {
        window.history.replaceState({}, document.title, window.location.pathname)
      }

      if (ssoError) {
        setError(decodeURIComponent(ssoError))
        return
      }

      if (ssoTicket) {
        setSsoLoading(true)
        setError(null)
        try {
          const res = await fetch(`${BASE_URL}/auth/sso/ticket/exchange`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ticket: ssoTicket }),
          })
          if (!res.ok) {
            const errData = await res.json().catch(() => null)
            throw new Error(errData?.detail ?? 'SSO authentication session expired. Please try again.')
          }
          const data = await res.json()
          const loggedUser = await loginWithToken(data.access_token)
          const destination = returnTo || getRoleHome(loggedUser?.role)
          navigate(destination, { replace: true })
          if (onNav) onNav(destination)
        } catch (err: unknown) {
          setError(err instanceof Error ? err.message : 'SSO sign-in failed.')
        } finally {
          setSsoLoading(false)
        }
        return
      }

      if (code && state) {
        setSsoLoading(true)
        setError(null)
        try {
          const callbackUrl = `${window.location.origin}/login`
          const storedProvider = sessionStorage.getItem('edu_vision_sso_provider') || 'oidc'
          sessionStorage.removeItem('edu_vision_sso_provider')
          const safeProvider = /^[a-z0-9_-]+$/i.test(storedProvider) ? storedProvider.toLowerCase() : 'oidc'
          const res = await fetch(`${BASE_URL}/auth/sso/${safeProvider}/callback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code, state, redirect_uri: callbackUrl }),
          })
          if (!res.ok) {
            const errData = await res.json().catch(() => null)
            throw new Error(errData?.detail ?? 'Failed to complete SSO authorization code exchange.')
          }
          const data = await res.json()
          const loggedUser = await loginWithToken(data.access_token)
          const destination = returnTo || getRoleHome(loggedUser?.role)
          navigate(destination, { replace: true })
          if (onNav) onNav(destination)
        } catch (err: unknown) {
          setError(err instanceof Error ? err.message : 'SSO authentication exchange failed.')
        } finally {
          setSsoLoading(false)
        }
      }
    }

    processCallback()
  }, [BASE_URL, loginWithToken, onNav, navigate, returnTo])

  // ── Standard Email/Password Login ─────────────────────────────────────────
  const handleLogin = async () => {
    const email    = emailRef.current?.value.trim() ?? ''
    const password = passwordRef.current?.value ?? ''
    if (!email || !password) {
      setError('Please enter your email and password.')
      return
    }
    setError(null)
    setLoading(true)
    try {
      const loggedUser = await login(email, password)
      const destination = returnTo || getRoleHome(loggedUser?.role)
      navigate(destination, { replace: true })
      if (onNav) onNav(destination)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Login failed. Please try again.'
      if (msg.toLowerCase().includes('failed to fetch') || msg.toLowerCase().includes('networkerror')) {
        setError('Failed to reach backend server. Tap "⚙️ Server Settings" below to connect to your PC.')
      } else {
        setError(msg)
      }
    } finally {
      setLoading(false)
    }
  }

  const handleTestConnection = async (target = serverUrlInput) => {
    setPingStatus('testing')
    setPingMsg('Connecting to server...')
    try {
      const cleaned = target.trim().replace(/\/$/, '')
      const testUrl = cleaned.endsWith('/api/v1') ? `${cleaned}/auth/me` : `${cleaned}/api/v1/auth/me`
      const controller = new AbortController()
      const timeoutId = setTimeout(() => controller.abort(), 4000)
      const res = await fetch(testUrl, { method: 'GET', signal: controller.signal })
      clearTimeout(timeoutId)
      if (res.status === 401 || res.status === 403 || res.ok) {
        setPingStatus('success')
        setPingMsg('✅ Connected successfully! Server is online and reachable.')
      } else {
        setPingStatus('success')
        setPingMsg(`✅ Connected! (Status: ${res.status})`)
      }
    } catch {
      setPingStatus('error')
      setPingMsg('❌ Connection failed. Check Wi-Fi or USB reverse.')
    }
  }

  // ── Enterprise SSO Login Initiation ───────────────────────────────────────
  const handleSSOLogin = async (provider: string = 'oidc') => {
    setError(null)
    setSsoLoading(true)
    try {
      const callbackUrl = `${window.location.origin}/login`
      const res = await fetch(
        `${BASE_URL}/auth/sso/${provider}/authorize?redirect_uri=${encodeURIComponent(callbackUrl)}`,
      )
      if (!res.ok) {
        const errData = await res.json().catch(() => null)
        throw new Error(errData?.detail ?? `SSO provider '${provider}' is currently not available.`)
      }
      const data = await res.json()
      if (data?.authorization_url) {
        sessionStorage.setItem('edu_vision_sso_provider', provider)
        window.location.href = data.authorization_url
      } else {
        throw new Error('Unable to construct SSO authorization link.')
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Enterprise SSO initialization failed.')
      setSsoLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') handleLogin()
  }

  return (
    <div style={{ display: 'flex', minHeight: '100vh', fontFamily: 'Inter,sans-serif' }}>
      {/* ── LEFT ── */}
      <div style={{ flex: '0 0 50%', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', background: '#fff', padding: '44px 38px', position: 'relative', overflow: 'hidden' }}>
        <div style={{ position: 'absolute', top: -80, right: -80, width: 300, height: 300, background: 'radial-gradient(circle,rgba(99,102,241,.055),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />
        <div style={{ position: 'absolute', bottom: -60, left: -60, width: 240, height: 240, background: 'radial-gradient(circle,rgba(6,182,212,.045),transparent)', borderRadius: '50%', pointerEvents: 'none' }} />

        <div style={{ width: '100%', maxWidth: 400, position: 'relative' }}>
          {/* Logo + Language + back */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 34 }}>
            <Logo />
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <LanguageSelector variant="compact" />
              <button onClick={() => handleNav(ROUTES.HOME)} title={t('navigation:home', 'Home')} aria-label={t('navigation:home', 'Home')} style={{ fontSize: 13, color: '#64748b', background: 'none', border: 'none', cursor: 'pointer', fontFamily: 'Inter,sans-serif', display: 'flex', alignItems: 'center', gap: 5 }}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M19 12H5M12 5l-7 7 7 7"/></svg>
                {t('navigation:home', 'Home')}
              </button>
            </div>
          </div>

          <h1 style={{ fontSize: 27, fontWeight: 800, color: '#0f172a', letterSpacing: '-0.5px', marginBottom: 5 }}>{t('auth:welcomeBack', 'Welcome Back! 👋')}</h1>
          <p style={{ fontSize: 14, color: '#64748b', marginBottom: 28, lineHeight: 1.6 }}>{t('auth:loginSubtitle', 'Login to continue your learning journey')}</p>

          {/* Error banner */}
          {error && (
            <div id="login-error" role="alert" style={{ marginBottom: 16, padding: '11px 14px', borderRadius: 11, background: 'rgba(239,68,68,.07)', border: '1.5px solid rgba(239,68,68,.25)', display: 'flex', alignItems: 'center', gap: 8 }}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="2" style={{ flexShrink: 0 }}><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
              <span style={{ fontSize: 13, color: '#dc2626', fontWeight: 500 }}>{error}</span>
            </div>
          )}

          {/* Email */}
          <div style={{ marginBottom: 14 }}>
            <label htmlFor="login-email" style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#374151', marginBottom: 6 }}>{t('auth:email', 'Email')}</label>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '0 13px', borderRadius: 12, background: emailFoc ? '#fff' : '#f8fafc', border: `1.5px solid ${emailFoc ? '#6366f1' : '#e2e8f0'}`, boxShadow: emailFoc ? '0 0 0 3px rgba(99,102,241,.11)' : 'none', transition: 'all .2s' }}>
              <span style={{ color: emailFoc ? '#6366f1' : '#94a3b8', display: 'flex', flexShrink: 0 }}>
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/></svg>
              </span>
              <input
                id="login-email"
                ref={emailRef}
                type="email"
                placeholder={t('auth:emailPlaceholder', 'student@example.com')}
                aria-label={t('auth:email', 'Email')}
                onFocus={() => setEmailFoc(true)}
                onBlur={() => setEmailFoc(false)}
                onKeyDown={handleKeyDown}
                style={{ flex: 1, border: 'none', outline: 'none', background: 'transparent', fontSize: 14, color: '#0f172a', padding: '12px 0', fontFamily: 'Inter,sans-serif' }}
              />
            </div>
          </div>

          {/* Password */}
          <div style={{ marginBottom: 16 }}>
            <label htmlFor="login-password" style={{ display: 'block', fontSize: 13, fontWeight: 600, color: '#374151', marginBottom: 6 }}>{t('auth:password', 'Password')}</label>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '0 13px', borderRadius: 12, background: pwFoc ? '#fff' : '#f8fafc', border: `1.5px solid ${pwFoc ? '#6366f1' : '#e2e8f0'}`, boxShadow: pwFoc ? '0 0 0 3px rgba(99,102,241,.11)' : 'none', transition: 'all .2s' }}>
              <span style={{ color: pwFoc ? '#6366f1' : '#94a3b8', display: 'flex', flexShrink: 0 }}>
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
              </span>
              <input
                id="login-password"
                ref={passwordRef}
                type={showPw ? 'text' : 'password'}
                placeholder="••••••••••"
                aria-label={t('auth:password', 'Password')}
                onFocus={() => setPwFoc(true)}
                onBlur={() => setPwFoc(false)}
                onKeyDown={handleKeyDown}
                style={{ flex: 1, border: 'none', outline: 'none', background: 'transparent', fontSize: 14, color: '#0f172a', padding: '12px 0', fontFamily: 'Inter,sans-serif' }}
              />
              <button onClick={() => setShowPw(!showPw)} aria-label="Toggle password visibility" style={{ border: 'none', background: 'none', cursor: 'pointer', color: '#94a3b8', display: 'flex', padding: 0 }}>{showPw ? eyeOff : eyeOn}</button>
            </div>
          </div>

          {/* Remember + Forgot */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 22 }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
              <div onClick={() => setRemember(!remember)} style={{ width: 18, height: 18, borderRadius: 5, background: remember ? 'linear-gradient(135deg,#06b6d4,#6366f1)' : '#fff', border: `1.5px solid ${remember ? 'transparent' : '#cbd5e1'}`, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer', transition: 'all .2s', boxShadow: remember ? '0 2px 8px rgba(99,102,241,.3)' : 'none' }}>
                {remember && <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3"><path d="M5 13l4 4L19 7"/></svg>}
              </div>
              <span style={{ fontSize: 13, color: '#374151', fontWeight: 500 }}>{t('auth:rememberMe', 'Remember Me')}</span>
            </label>
            <a
              href={ROUTES.FORGOT_PASSWORD}
              onClick={e => { e.preventDefault(); handleNav(ROUTES.FORGOT_PASSWORD) }}
              style={{ fontSize: 13, fontWeight: 600, textDecoration: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}
            >
              {t('auth:forgotPassword', 'Forgot Password?')}
            </a>
          </div>

          <GradBtn onClick={handleLogin} style={{ opacity: loading || ssoLoading ? 0.75 : 1, cursor: loading || ssoLoading ? 'not-allowed' : 'pointer' }}>
            {loading
              ? <span style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" style={{ animation: 'spinSlow 1s linear infinite' }}><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>
                  {t('auth:signingIn', 'Signing in…')}
                </span>
              : t('auth:login', 'Login →')}
          </GradBtn>

          {/* Divider */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, margin: '18px 0' }}>
            <div style={{ flex: 1, height: 1, background: '#e2e8f0' }} />
            <span style={{ fontSize: 12, color: '#94a3b8', fontWeight: 500 }}>{t('auth:orEnterprise', 'or enterprise sign-in')}</span>
            <div style={{ flex: 1, height: 1, background: '#e2e8f0' }} />
          </div>

          {/* Enterprise SSO Button */}
          <button
            id="sso-login-btn"
            type="button"
            onClick={() => handleSSOLogin('oidc')}
            disabled={ssoLoading || loading}
            style={{
              width: '100%',
              padding: '11px 16px',
              borderRadius: 12,
              background: '#0f172a',
              color: '#fff',
              border: '1.5px solid rgba(15,23,42,.9)',
              fontSize: 13,
              fontWeight: 600,
              fontFamily: 'Inter,sans-serif',
              cursor: ssoLoading ? 'not-allowed' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 9,
              marginBottom: 14,
              boxShadow: '0 2px 10px rgba(15,23,42,.15)',
              transition: 'all .2s ease',
            }}
          >
            {ssoLoading ? (
              <span style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ animation: 'spinSlow 1s linear infinite' }}><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>
                {t('auth:connectingIdp', 'Connecting to Identity Provider…')}
              </span>
            ) : (
              <>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                </svg>
                {t('auth:enterpriseSso', 'Continue with Enterprise SSO')}
              </>
            )}
          </button>

          {/* Social Provider Buttons */}
          <div style={{ display: 'flex', gap: 10, marginBottom: 20 }}>
            <SocialBtn label="Google" icon={<GoogleIcon />} onClick={() => handleSSOLogin('google')} />
            <SocialBtn label="Microsoft" icon={<MsIcon />} onClick={() => handleSSOLogin('microsoft')} />
            <SocialBtn label="GitHub" icon={<GhIcon />} onClick={() => handleSSOLogin('oidc')} />
          </div>

          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 6, marginBottom: 12, fontSize: 12 }}>
            <span style={{ color: '#64748b' }}>{t('auth:pendingOtp', 'Have a pending OTP?')}</span>
            <a
              href="#"
              onClick={e => { e.preventDefault(); handleNav(ROUTES.REGISTER) }}
              style={{ fontWeight: 600, color: '#6366f1', textDecoration: 'none' }}
            >
              {t('auth:verifyOtpLink', 'Verify OTP code →')}
            </a>
          </div>

          <p style={{ textAlign: 'center', fontSize: 13, color: '#64748b' }}>
            {t('auth:noAccount', "Don't have an account? ")}
            <a href="#" onClick={e => { e.preventDefault(); handleNav(ROUTES.REGISTER) }} style={{ fontWeight: 700, textDecoration: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}>{t('auth:signUp', 'Sign up')}</a>
          </p>

          {/* Server Connection Settings Button (Especially helpful for Mobile Apps) */}
          <div style={{ marginTop: 24, textAlign: 'center' }}>
            <button
              type="button"
              onClick={() => {
                setServerUrlInput(getApiBaseUrl())
                setPingStatus('idle')
                setPingMsg(null)
                setShowServerModal(true)
              }}
              style={{
                background: 'none',
                border: 'none',
                color: '#94a3b8',
                fontSize: 11.5,
                fontWeight: 600,
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: 5,
                padding: '4px 8px',
                borderRadius: 6,
                transition: 'all .15s',
              }}
              onMouseEnter={e => { e.currentTarget.style.color = '#6366f1' }}
              onMouseLeave={e => { e.currentTarget.style.color = '#94a3b8' }}
            >
              <span>⚙️ Server:</span>
              <span style={{ textDecoration: 'underline' }}>{getApiBaseUrl().replace('/api/v1', '')}</span>
            </button>
          </div>
        </div>
      </div>

      {/* ── RIGHT ── */}
      <DarkPanel>
        <div style={{ marginBottom: 24 }}>
          <FullLogo dark height={46} />
        </div>
        <AIBrain size={320} />
        <h2 style={{ marginTop: 30, fontSize: 24, fontWeight: 800, color: '#fff', letterSpacing: '-0.4px', lineHeight: 1.28 }}>
          Your AI-Powered<br />
          <span style={{ background: 'linear-gradient(135deg,#06b6d4,#3b82f6,#a78bfa)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}>Academic Companion</span>
        </h2>
        <p style={{ marginTop: 12, fontSize: 14, color: 'rgba(148,163,184,.9)', lineHeight: 1.7, maxWidth: 300, margin: '12px auto 0' }}>
          Learn smarter, predict your performance, and accelerate your academic growth.
        </p>
        <div style={{ display: 'flex', gap: 10, justifyContent: 'center', marginTop: 26, flexWrap: 'wrap' }}>
          {[['10K+','Students','#06b6d4'],['95%','Accuracy','#6366f1'],['24/7','AI Support','#8b5cf6']].map(([v,l,c])=>(
            <div key={l} style={{ padding: '7px 15px', borderRadius: 20, background: 'rgba(255,255,255,.08)', border: '1px solid rgba(255,255,255,.15)', backdropFilter: 'blur(12px)', display: 'flex', alignItems: 'center', gap: 7 }}>
              <span style={{ fontSize: 14, fontWeight: 700, color: c }}>{v}</span>
              <span style={{ fontSize: 12, color: 'rgba(148,163,184,.85)', fontWeight: 500 }}>{l}</span>
            </div>
          ))}
        </div>
      </DarkPanel>

      {/* ── Server Connection Modal ── */}
      {showServerModal && (
        <div
          style={{
            position: 'fixed', inset: 0,
            background: 'rgba(15,23,42,0.7)',
            backdropFilter: 'blur(8px)',
            zIndex: 9999,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            padding: 20,
          }}
          onClick={() => setShowServerModal(false)}
        >
          <div
            style={{
              background: '#fff',
              borderRadius: 20,
              maxWidth: 440,
              width: '100%',
              padding: '24px 26px',
              boxShadow: '0 25px 50px rgba(0,0,0,0.25)',
              border: '1px solid #e2e8f0',
            }}
            onClick={e => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
              <div style={{ fontSize: 16, fontWeight: 800, color: '#0f172a' }}>⚙️ Mobile & Server Settings</div>
              <button
                type="button"
                onClick={() => setShowServerModal(false)}
                style={{ background: 'none', border: 'none', fontSize: 20, cursor: 'pointer', color: '#94a3b8' }}
              >
                &times;
              </button>
            </div>

            <p style={{ fontSize: 12.5, color: '#64748b', lineHeight: 1.5, marginBottom: 14 }}>
              If you are testing from a physical mobile phone, select your computer's Wi-Fi IP or use USB Reverse Proxy.
            </p>

            <label style={{ display: 'block', fontSize: 12, fontWeight: 700, color: '#334155', marginBottom: 6 }}>
              Backend API URL:
            </label>
            <input
              type="text"
              value={serverUrlInput}
              onChange={e => setServerUrlInput(e.target.value)}
              placeholder="https://api.yourdomain.edu/api/v1"
              style={{
                width: '100%', boxSizing: 'border-box', padding: '10px 12px',
                borderRadius: 10, border: '1.5px solid #cbd5e1', fontSize: 13,
                fontFamily: 'monospace', outline: 'none', marginBottom: 12,
              }}
            />

            <div style={{ fontSize: 11.5, fontWeight: 700, color: '#64748b', marginBottom: 6 }}>Quick Presets:</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 16 }}>
              <button
                type="button"
                onClick={() => {
                  const url = 'http://localhost:8000/api/v1'
                  setServerUrlInput(url)
                  handleTestConnection(url)
                }}
                style={{ padding: '6px 10px', borderRadius: 8, border: '1px solid #e2e8f0', background: '#f8fafc', fontSize: 11.5, fontWeight: 600, cursor: 'pointer' }}
              >
                🔌 Local / USB Reverse (localhost)
              </button>
              <button
                type="button"
                onClick={() => {
                  const url = 'http://10.0.2.2:8000/api/v1'
                  setServerUrlInput(url)
                  handleTestConnection(url)
                }}
                style={{ padding: '6px 10px', borderRadius: 8, border: '1px solid #e2e8f0', background: '#f8fafc', fontSize: 11.5, fontWeight: 600, cursor: 'pointer' }}
              >
                💻 Android Emulator
              </button>
              <button
                type="button"
                onClick={() => {
                  setServerUrlInput('')
                  setPingStatus('idle')
                  setPingMsg('Cleared custom URL. Save to restore default.')
                }}
                style={{ padding: '6px 10px', borderRadius: 8, border: '1px solid #e2e8f0', background: '#f8fafc', fontSize: 11.5, fontWeight: 600, cursor: 'pointer' }}
              >
                ↺ Reset Default
              </button>
            </div>

            {pingMsg && (
              <div
                style={{
                  padding: '8px 12px', borderRadius: 8, marginBottom: 14, fontSize: 12, fontWeight: 600,
                  background: pingStatus === 'success' ? '#ecfdf5' : pingStatus === 'testing' ? '#eff6ff' : '#fef2f2',
                  color: pingStatus === 'success' ? '#047857' : pingStatus === 'testing' ? '#2563eb' : '#b91c1c',
                  border: `1px solid ${pingStatus === 'success' ? '#a7f3d0' : pingStatus === 'testing' ? '#bfdbfe' : '#fecaca'}`,
                }}
              >
                {pingMsg}
              </div>
            )}

            <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
              <button
                type="button"
                onClick={() => handleTestConnection()}
                disabled={pingStatus === 'testing'}
                style={{
                  padding: '8px 14px', borderRadius: 10, border: '1px solid #cbd5e1',
                  background: '#fff', color: '#334155', fontSize: 12.5, fontWeight: 700, cursor: 'pointer',
                }}
              >
                {pingStatus === 'testing' ? 'Testing...' : 'Test Connection'}
              </button>
              <button
                type="button"
                onClick={() => {
                  const ok = setCustomApiUrl(serverUrlInput)
                  if (!ok) {
                    setPingStatus('error')
                    setPingMsg('Invalid server URL. Use HTTPS in production (or HTTP only for localhost).')
                    return
                  }
                  setShowServerModal(false)
                  window.location.reload()
                }}
                style={{
                  padding: '8px 16px', borderRadius: 10, border: 'none',
                  background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff',
                  fontSize: 12.5, fontWeight: 700, cursor: 'pointer',
                }}
              >
                Save & Apply
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
