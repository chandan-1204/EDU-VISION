/**
 * src/App.tsx
 * -----------
 * Phase 53 — Professional Frontend Routing Root.
 *
 * Integrates:
 * - Enterprise AuthProvider session management
 * - Centralized AppRouterRoot (HTML5 History, Route Guards, Deep Linking)
 * - User theme & accessibility preferences
 */

import { useEffect } from 'react'
import { AuthProvider } from './context/AuthContext'
import { ErrorBoundary } from './components/ErrorBoundary'
import AppRouterRoot from './router'
import { getSettings, applyGlobalPreferences } from './services/settingsStore'

export default function App() {
  // Apply stored theme and accessibility preferences on load
  useEffect(() => {
    applyGlobalPreferences(getSettings())
  }, [])

  return (
    <ErrorBoundary>
      <AuthProvider>
        <AppRouterRoot />
      </AuthProvider>
    </ErrorBoundary>
  )
}
