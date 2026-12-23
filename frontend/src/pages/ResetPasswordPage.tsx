/**
 * src/pages/ResetPasswordPage.tsx
 * -------------------------------
 * Handles both:
 *   - /forgot-password (request single-use reset link)
 *   - /reset-password?token=...&mode=onboarding (consume token & set password)
 */

import React, { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Logo, GradBtn, DarkPanel, FullLogo } from '../components/Shared'
import { forgotPassword, resetPassword } from '../services/api'
import { ROUTES } from '../router/routes'

function validatePasswordClient(pw: string): string | null {
  if (pw.length < 8) return 'Password must be at least 8 characters long.'
  if (new TextEncoder().encode(pw).length > 72) return 'Password must be at most 72 bytes long.'
  if (!/[A-Z]/.test(pw)) return 'Password must include at least one uppercase letter.'
  if (!/[a-z]/.test(pw)) return 'Password must include at least one lowercase letter.'
  if (!/\d/.test(pw)) return 'Password must include at least one digit.'
  if (!/[^A-Za-z0-9]/.test(pw)) return 'Password must include at least one special character.'
  return null
}

export default function ResetPasswordPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')?.trim() || ''
  const isOnboarding = searchParams.get('mode') === 'onboarding'

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMsg, setSuccessMsg] = useState<string | null>(null)

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccessMsg(null)
    const trimmed = email.trim().toLowerCase()
    if (!trimmed) {
      setError('Please enter your registered email address.')
      return
    }
    setLoading(true)
    try {
      const res = await forgotPassword(trimmed)
      setSuccessMsg(res.message || 'If an account exists with that email, a password reset link has been sent.')
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to send password reset email.')
    } finally {
      setLoading(false)
    }
  }

  const handleSetPassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccessMsg(null)
    const pwErr = validatePasswordClient(password)
    if (pwErr) {
      setError(pwErr)
      return
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    setLoading(true)
    try {
      const res = await resetPassword(token, password)
      setSuccessMsg(res.message || 'Your password has been updated. You can now sign in.')
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'The link is invalid or has expired.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: 'flex', minHeight: '100vh', fontFamily: 'Inter,sans-serif' }}>
      <div
        style={{
          flex: '0 0 50%',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          background: '#fff',
          padding: '44px 38px',
        }}
      >
        <div style={{ width: '100%', maxWidth: 410 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 32 }}>
            <Logo />
            <button
              type="button"
              onClick={() => navigate(ROUTES.LOGIN)}
              style={{
                fontSize: 13,
                color: '#64748b',
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 5,
              }}
            >
              ← Back to Login
            </button>
          </div>

          <h1 style={{ fontSize: 25, fontWeight: 800, color: '#0f172a', margin: '0 0 6px' }}>
            {token
              ? isOnboarding
                ? 'Set Your Account Password'
                : 'Reset Your Password'
              : 'Forgot Your Password?'}
          </h1>
          <p style={{ fontSize: 13.5, color: '#64748b', margin: '0 0 24px', lineHeight: 1.55 }}>
            {token
              ? 'Choose a strong password (8–72 chars with uppercase, lowercase, number, and symbol).'
              : 'Enter your institutional email address and we will send you a single-use password reset link.'}
          </p>

          {error && (
            <div
              role="alert"
              style={{
                marginBottom: 16,
                padding: '11px 14px',
                borderRadius: 10,
                background: '#fef2f2',
                border: '1px solid #fecaca',
                color: '#b91c1c',
                fontSize: 13,
              }}
            >
              {error}
            </div>
          )}

          {successMsg ? (
            <div
              style={{
                padding: '16px 18px',
                borderRadius: 12,
                background: '#f0fdf4',
                border: '1px solid #bbf7d0',
                color: '#166534',
                fontSize: 13.5,
                lineHeight: 1.55,
              }}
            >
              <div style={{ fontWeight: 700, marginBottom: 6 }}>✓ Success</div>
              <div>{successMsg}</div>
              <div style={{ marginTop: 16 }}>
                <GradBtn onClick={() => navigate(ROUTES.LOGIN)}>Proceed to Login →</GradBtn>
              </div>
            </div>
          ) : token ? (
            <form onSubmit={handleSetPassword}>
              <div style={{ marginBottom: 14 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#374151', marginBottom: 6 }}>
                  New Password
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="••••••••••"
                  style={{
                    width: '100%',
                    boxSizing: 'border-box',
                    padding: '11px 13px',
                    borderRadius: 10,
                    border: '1.5px solid #e2e8f0',
                    background: '#f8fafc',
                    fontSize: 14,
                    outline: 'none',
                  }}
                />
              </div>

              <div style={{ marginBottom: 20 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#374151', marginBottom: 6 }}>
                  Confirm New Password
                </label>
                <input
                  type="password"
                  required
                  value={confirmPassword}
                  onChange={e => setConfirmPassword(e.target.value)}
                  placeholder="••••••••••"
                  style={{
                    width: '100%',
                    boxSizing: 'border-box',
                    padding: '11px 13px',
                    borderRadius: 10,
                    border: '1.5px solid #e2e8f0',
                    background: '#f8fafc',
                    fontSize: 14,
                    outline: 'none',
                  }}
                />
              </div>

              <GradBtn type="submit">{loading ? 'Updating Password…' : 'Save Password →'}</GradBtn>
            </form>
          ) : (
            <form onSubmit={handleRequestReset}>
              <div style={{ marginBottom: 18 }}>
                <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#374151', marginBottom: 6 }}>
                  Email Address
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={e => setEmail(e.target.value)}
                  placeholder="name@institution.edu"
                  style={{
                    width: '100%',
                    boxSizing: 'border-box',
                    padding: '11px 13px',
                    borderRadius: 10,
                    border: '1.5px solid #e2e8f0',
                    background: '#f8fafc',
                    fontSize: 14,
                    outline: 'none',
                  }}
                />
              </div>

              <GradBtn type="submit">{loading ? 'Sending Reset Link…' : 'Send Reset Link →'}</GradBtn>
            </form>
          )}
        </div>
      </div>

      <DarkPanel>
        <div style={{ marginBottom: 24 }}>
          <FullLogo dark height={46} />
        </div>
        <h2 style={{ fontSize: 23, fontWeight: 800, color: '#fff', lineHeight: 1.3 }}>
          Secure Account Recovery
        </h2>
        <p style={{ fontSize: 13.5, color: 'rgba(148,163,184,.9)', lineHeight: 1.65, maxWidth: 320, margin: '12px auto 0' }}>
          Single-use expiring verification tokens protect student, faculty, and institutional administrator accounts.
        </p>
      </DarkPanel>
    </div>
  )
}
