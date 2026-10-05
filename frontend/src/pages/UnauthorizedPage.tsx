/**
 * src/pages/UnauthorizedPage.tsx
 * ------------------------------
 * Phase 53 — Professional 403 Access Restricted Page.
 *
 * Explains role scope boundaries clearly and redirects user to their appropriate portal.
 */

import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/AuthContext'
import { getRoleHome } from '../router/navigation'
import { ROUTES } from '../router/routes'

export default function UnauthorizedPage() {
  const { t } = useTranslation(['errors', 'common', 'navigation'])
  const { user } = useAuth()
  const navigate = useNavigate()

  const handleReturnPortal = () => {
    if (user) {
      navigate(getRoleHome(user.role), { replace: true })
    } else {
      navigate(ROUTES.LOGIN, { replace: true })
    }
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'linear-gradient(145deg, #0f172a 0%, #1e1b4b 45%, #0c4a6e 100%)',
        color: '#ffffff',
        fontFamily: 'Inter, sans-serif',
        padding: '24px',
        textAlign: 'center',
        boxSizing: 'border-box',
      }}
    >
      <div
        style={{
          background: 'rgba(255, 255, 255, 0.05)',
          border: '1px solid rgba(255, 255, 255, 0.12)',
          borderRadius: 24,
          padding: '48px 36px',
          maxWidth: 520,
          width: '100%',
          boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.35)',
          backdropFilter: 'blur(16px)',
        }}
      >
        <div style={{ fontSize: 52, marginBottom: 16 }}>🛡️</div>

        <h1 style={{ fontSize: 22, fontWeight: 700, margin: '0 0 12px', color: '#f8fafc' }}>
          {t('errors:unauthorized', 'Access Restricted')}
        </h1>

        <p style={{ fontSize: 14, color: 'rgba(148, 163, 184, 0.9)', lineHeight: 1.6, margin: '0 0 16px' }}>
          {t('errors:unauthorizedDesc', 'You do not have administrative or faculty authorization to view this resource.')}
          {' '}
          (
          <strong style={{ color: '#38bdf8', textTransform: 'uppercase' }}>
            {user?.role ?? 'Unauthenticated'}
          </strong>
          )
        </p>

        <p style={{ fontSize: 12.5, color: '#94a3b8', margin: '0 0 28px', background: 'rgba(255, 255, 255, 0.04)', padding: '10px 14px', borderRadius: 8 }}>
          ℹ️ {t('errors:securityEnforcement', 'Security enforcement is active. Please contact your institution administrator if your faculty or student assignment requires adjustment.')}
        </p>

        <div style={{ display: 'flex', gap: 12, justifyContent: 'center', flexWrap: 'wrap' }}>
          <button
            onClick={() => navigate(-1)}
            style={{
              padding: '12px 22px',
              borderRadius: 12,
              border: '1px solid rgba(255, 255, 255, 0.2)',
              background: 'rgba(255, 255, 255, 0.08)',
              color: '#ffffff',
              fontSize: 14,
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'all 0.2s ease',
            }}
          >
            {t('common:back', '← Previous Page')}
          </button>

          <button
            onClick={handleReturnPortal}
            style={{
              padding: '12px 24px',
              borderRadius: 12,
              border: 'none',
              background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
              color: '#ffffff',
              fontSize: 14,
              fontWeight: 600,
              cursor: 'pointer',
              boxShadow: '0 4px 14px rgba(99, 102, 241, 0.4)',
              transition: 'all 0.2s ease',
            }}
          >
            {t('navigation:returnAuthorized', 'Return to Authorized Portal')}
          </button>
        </div>
      </div>
    </div>
  )
}
