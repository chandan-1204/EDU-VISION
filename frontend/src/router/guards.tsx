/**
 * src/router/guards.tsx
 * ---------------------
 * Phase 53 — Professional Route Guards & Authorization Controls.
 *
 * Implements:
 * - ProtectedRoute (with returnTo preservation & zero-flicker auth state restoration)
 * - RoleGuard (strict role-based frontend access control)
 * - StudentRoute, TeacherRoute, AdminRoute
 * - PublicOnlyRoute (redirects authenticated users away from /login and /register)
 */

import React from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { ROUTES, UserRole } from './routes'
import { getRoleHome, sanitizeReturnTo } from './navigation'

/**
 * Branded loading screen while authenticating/restoring session from storage.
 * Eliminates redirect flicker on browser refresh.
 */
export function AuthLoading() {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '100vh',
        background: 'linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0c4a6e 100%)',
        color: '#fff',
        fontFamily: 'Inter, sans-serif',
      }}
    >
      <div
        style={{
          width: 48,
          height: 48,
          borderRadius: '50%',
          border: '4px solid rgba(6, 182, 212, 0.2)',
          borderTopColor: '#06b6d4',
          animation: 'spin 1s linear infinite',
          marginBottom: 20,
        }}
      />
      <h2 style={{ fontSize: 18, fontWeight: 700, margin: 0, letterSpacing: '-0.3px' }}>
        EDU-VISION
      </h2>
      <p style={{ fontSize: 13, color: 'rgba(148, 163, 184, 0.85)', marginTop: 8 }}>
        Restoring academic session security...
      </p>
    </div>
  )
}

/**
 * Ensures user is authenticated before accessing the route.
 * Preserves the intended URL in query parameter returnTo.
 */
export function ProtectedRoute({ children }: { children?: React.ReactNode }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return <AuthLoading />
  }

  if (!user) {
    const rawTarget = location.pathname + location.search
    const returnTo = sanitizeReturnTo(rawTarget)
    const loginUrl = returnTo && returnTo !== ROUTES.HOME && returnTo !== ROUTES.LOGIN
      ? `${ROUTES.LOGIN}?returnTo=${encodeURIComponent(returnTo)}`
      : ROUTES.LOGIN

    return <Navigate to={loginUrl} state={{ from: location }} replace />
  }

  return <>{children}</>
}

/**
 * Enforces role-based access for authenticated users.
 * Redirects to /unauthorized if the user's role is not in allowedRoles.
 */
export function RoleGuard({
  allowedRoles,
  children,
}: {
  allowedRoles: UserRole[]
  children?: React.ReactNode
}) {
  const { user, loading } = useAuth()

  if (loading) {
    return <AuthLoading />
  }

  if (!user) {
    return <Navigate to={ROUTES.LOGIN} replace />
  }

  if (!allowedRoles.includes(user.role as UserRole)) {
    return <Navigate to={ROUTES.UNAUTHORIZED} replace />
  }

  return <>{children}</>
}

/** Specialized guard for Student-only routes */
export function StudentRoute({ children }: { children?: React.ReactNode }) {
  return (
    <ProtectedRoute>
      <RoleGuard allowedRoles={['student']}>
        {children}
      </RoleGuard>
    </ProtectedRoute>
  )
}

/** Specialized guard for Faculty / Teacher-only routes */
export function TeacherRoute({ children }: { children?: React.ReactNode }) {
  return (
    <ProtectedRoute>
      <RoleGuard allowedRoles={['teacher']}>
        {children}
      </RoleGuard>
    </ProtectedRoute>
  )
}

/** Specialized guard for College Administrator and Super Administrator routes */
export function AdminRoute({ children }: { children?: React.ReactNode }) {
  return (
    <ProtectedRoute>
      <RoleGuard allowedRoles={['admin', 'super_admin']}>
        {children}
      </RoleGuard>
    </ProtectedRoute>
  )
}

/**
 * For guest-only routes like /login and /register.
 * If user is already authenticated, redirects directly to their role dashboard.
 */
export function PublicOnlyRoute({ children }: { children?: React.ReactNode }) {
  const { user, loading } = useAuth()

  if (loading) {
    return <AuthLoading />
  }

  if (user) {
    return <Navigate to={getRoleHome(user.role)} replace />
  }

  return <>{children}</>
}
