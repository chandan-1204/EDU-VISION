/**
 * src/context/AuthContext.tsx
 * ---------------------------
 * Phase 28 — Authentication context.
 *
 * Provides:
 *   - JWT token management (sessionStorage — session-only, not localStorage)
 *   - login(email, password) → POST /api/v1/auth/login
 *   - logout()
 *   - currentUser (id, full_name, email, role)
 *   - useAuth() hook
 *
 * Security notes:
 *   - Token stored only in sessionStorage (not localStorage) to prevent
 *     cross-tab persistence and reduce XSS impact.
 *   - Internal error details from the backend are NOT forwarded to the UI.
 *   - 401/403 responses automatically trigger logout.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react'
import { notificationWs } from '../services/notificationWs'
import { getApiBaseUrl } from '../services/api'

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface UserProfile {
  id: string
  full_name: string
  email: string
  role: 'student' | 'teacher' | 'admin' | 'super_admin'
  is_active: boolean
  is_verified: boolean
  phone_number?: string | null
  college_id?: string | null
  college_code?: string | null
  college_name?: string | null
  usn?: string | null
  branch?: string | null
  semester?: number | null
  section?: string | null
  teacher_id?: string | null
  status?: string | null
}

export interface AuthState {
  token: string | null
  user: UserProfile | null
  loading: boolean
}

export interface AuthContextValue extends AuthState {
  login: (email: string, password: string) => Promise<UserProfile | null>
  loginWithToken: (jwt: string) => Promise<UserProfile | null>
  logout: () => void
  refreshUser: () => Promise<void>
}

// ---------------------------------------------------------------------------
// Storage key
// ---------------------------------------------------------------------------

const TOKEN_KEY = 'edu_vision_token'

// ---------------------------------------------------------------------------
// Context
// ---------------------------------------------------------------------------

const AuthContext = createContext<AuthContextValue | null>(null)

// ---------------------------------------------------------------------------
// Provider
// ---------------------------------------------------------------------------

export function AuthProvider({
  children,
  onNav,
}: {
  children: React.ReactNode
  onNav?: (page: string) => void
}) {
  const [token, setToken] = useState<string | null>(
    () => sessionStorage.getItem(TOKEN_KEY),
  )
  const [user, setUser] = useState<UserProfile | null>(null)
  const [loading, setLoading] = useState<boolean>(!!sessionStorage.getItem(TOKEN_KEY))

  // ── Logout ────────────────────────────────────────────────────────────────
  const logout = useCallback(() => {
    notificationWs.disconnect()
    sessionStorage.removeItem(TOKEN_KEY)
    setToken(null)
    setUser(null)
    if (onNav) {
      onNav('login')
    }
  }, [onNav])

  // ── Fetch current user ────────────────────────────────────────────────────
  const fetchMe = useCallback(
    async (jwt: string): Promise<UserProfile | null> => {
      try {
        const baseUrl = getApiBaseUrl()
        const res = await fetch(`${baseUrl}/auth/me`, {
          headers: { Authorization: `Bearer ${jwt}` },
        })
        if (res.status === 401 || res.status === 403) {
          logout()
          return null
        }
        if (!res.ok) return null
        const data: UserProfile = await res.json()
        setUser(data)
        // Ensure WebSocket is connected for real-time alerts
        notificationWs.connect(jwt)
        return data
      } catch {
        // Network error — keep existing state, user can retry
        return null
      } finally {
        setLoading(false)
      }
    },
    [logout],
  )

  // ── Restore session on mount & handle global 401 expiration events ────────
  useEffect(() => {
    if (token) {
      fetchMe(token)
    } else {
      setLoading(false)
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const handleUnauthorized = () => logout()
    window.addEventListener('edu-vision:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('edu-vision:unauthorized', handleUnauthorized)
  }, [logout])

  // ── Login ─────────────────────────────────────────────────────────────────
  const login = useCallback(
    async (email: string, password: string): Promise<UserProfile | null> => {
      const baseUrl = getApiBaseUrl()
      const res = await fetch(`${baseUrl}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      })

      if (!res.ok) {
        if (res.status === 401) throw new Error('Invalid email or password.')
        if (res.status === 403) {
          try {
            const errData = await res.json()
            if (errData?.detail) throw new Error(errData.detail)
          } catch (e: any) {
            if (e.message && e.message !== 'Failed to parse') throw e
          }
          throw new Error('Account is not active or awaiting administrator verification.')
        }
        throw new Error('Login failed. Please try again.')
      }

      const data: { access_token: string; token_type: string } = await res.json()
      const jwt = data.access_token

      sessionStorage.setItem(TOKEN_KEY, jwt)
      setToken(jwt)

      // Connect real-time notifications
      notificationWs.connect(jwt)

      // Fetch profile immediately so user is available before navigation
      return await fetchMe(jwt)
    },
    [fetchMe],
  )

  // ── Login with Token (SSO / OAuth Callback) ───────────────────────────────
  const loginWithToken = useCallback(
    async (jwt: string): Promise<UserProfile | null> => {
      sessionStorage.setItem(TOKEN_KEY, jwt)
      setToken(jwt)
      notificationWs.connect(jwt)
      return await fetchMe(jwt)
    },
    [fetchMe],
  )

  // ── Refresh user profile ──────────────────────────────────────────────────
  const refreshUser = useCallback(async () => {
    if (token) {
      await fetchMe(token)
    }
  }, [fetchMe, token])

  // ── Context value ─────────────────────────────────────────────────────────
  const value = useMemo<AuthContextValue>(
    () => ({ token, user, loading, login, loginWithToken, logout, refreshUser }),
    [token, user, loading, login, loginWithToken, logout, refreshUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
