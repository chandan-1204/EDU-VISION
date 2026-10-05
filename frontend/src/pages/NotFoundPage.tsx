/**
 * src/pages/NotFoundPage.tsx
 * --------------------------
 * Phase 53 — Professional 404 Not Found Page.
 *
 * Provides a clean, supportive academic design with role-aware return navigation.
 * Zero confidential information or stack trace exposure.
 */

import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/AuthContext'
import { getRoleHome } from '../router/navigation'
import { ROUTES } from '../router/routes'

export default function NotFoundPage() {
  const { t } = useTranslation(['errors', 'common', 'navigation'])
  const { user } = useAuth()
  const navigate = useNavigate()

  const handleReturnHome = () => {
    if (user) {
      navigate(getRoleHome(user.role), { replace: true })
    } else {
      navigate(ROUTES.HOME, { replace: true })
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
        <div
          style={{
            fontSize: 72,
            fontWeight: 900,
            lineHeight: 1,
            background: 'linear-gradient(135deg, #06b6d4, #6366f1, #a855f7)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            letterSpacing: '-2px',
            marginBottom: 16,
          }}
        >
          404
        </div>

        <h1 style={{ fontSize: 22, fontWeight: 700, margin: '0 0 12px', color: '#f8fafc' }}>
          {t('errors:notFound', 'Academic Resource Not Found')}
        </h1>

        <p style={{ fontSize: 14, color: 'rgba(148, 163, 184, 0.9)', lineHeight: 1.6, margin: '0 0 28px' }}>
          {t('errors:notFoundDesc', 'The URL or module you requested does not exist, has been reorganized, or is no longer accessible.')}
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
            onClick={handleReturnHome}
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
            {user ? t('navigation:returnDashboard', 'Return to Dashboard') : t('navigation:returnHome', 'Return to Home')}
          </button>
        </div>
      </div>
    </div>
  )
}
