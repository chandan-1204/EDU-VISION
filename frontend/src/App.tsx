import { useState, useEffect } from 'react'
import { AuthProvider, useAuth } from './context/AuthContext'
import LandingPage          from './pages/LandingPage'
import LoginPage            from './pages/LoginPage'
import RegisterPage         from './pages/RegisterPage'
import ChatbotPage          from './pages/ChatbotPage'
import DashboardPage        from './pages/DashboardPage'
import RAGPage              from './pages/RAGPage'
import TestGeneratorPage    from './pages/TestGeneratorPage'
import TestResultsPage      from './pages/TestResultsPage'
import PerformancePage      from './pages/PerformancePage'
import CareerPage           from './pages/CareerPage'
import StudentDashboardPage from './pages/StudentDashboardPage'
import TeacherDashboardPage from './pages/TeacherDashboardPage'
import AdminDashboardPage   from './pages/AdminDashboardPage'
import LibraryPage          from './pages/LibraryPage'
import NotificationCenterPage from './pages/NotificationCenterPage'
import ProfilePage          from './pages/ProfilePage'
import SettingsPage         from './pages/SettingsPage'
import { AppShell }         from './components/AppShell'
import { getSettings, applyGlobalPreferences } from './services/settingsStore'

type Page =
  | 'landing' | 'login' | 'register' | 'chatbot'
  | 'dashboard' | 'admin-dashboard' | 'rag' | 'testgen' | 'testresults'
  | 'performance' | 'career' | 'library' | 'profile' | 'settings'
  | 'notifications'


// ---------------------------------------------------------------------------
// Coming soon placeholder
// ---------------------------------------------------------------------------

function ComingSoon({ page, onNav }: { page: string; onNav: (p: string) => void }) {
  const labels: Record<string, string> = { profile: 'Profile', settings: 'Settings' }
  const icons:  Record<string, string> = { profile: '👤', settings: '⚙️' }
  return (
    <AppShell active={page} onNav={onNav} title={labels[page] ?? page}>
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '60vh', gap: 20 }}>
        <div style={{ width: 72, height: 72, borderRadius: 22, background: 'linear-gradient(135deg,rgba(6,182,212,.15),rgba(99,102,241,.15))', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 32 }}>
          {icons[page] ?? '🚧'}
        </div>
        <div style={{ textAlign: 'center' }}>
          <h2 style={{ fontSize: 22, fontWeight: 800, color: '#0f172a', letterSpacing: '-0.4px', marginBottom: 8 }}>
            {labels[page]} — Coming Soon
          </h2>
          <p style={{ fontSize: 14, color: '#64748b' }}>This section is being built. Check back soon!</p>
        </div>
        <button
          onClick={() => onNav('dashboard')}
          style={{ padding: '11px 24px', borderRadius: 13, border: 'none', cursor: 'pointer', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: 'white', fontSize: 14, fontWeight: 600, fontFamily: 'Inter,sans-serif', boxShadow: '0 4px 14px rgba(99,102,241,.3)' }}
        >
          ← Back to Dashboard
        </button>
      </div>
    </AppShell>
  )
}

// ---------------------------------------------------------------------------
// Inner router — can access AuthContext
// ---------------------------------------------------------------------------

function AppRouter({ page, nav }: { page: Page; nav: (p: string) => void }) {
  const { user } = useAuth()

  if (page === 'landing')     return <LandingPage       onNav={nav} />
  if (page === 'login')       return <LoginPage         onNav={nav} />
  if (page === 'register')    return <RegisterPage      onNav={nav} />
  if (page === 'chatbot')     return <ChatbotPage       onNav={nav} />

  if (page === 'admin-dashboard') return <AdminDashboardPage onNav={nav} />
  if (page === 'notifications')   return <NotificationCenterPage onNav={nav} />

  // Dashboard: students get student dashboard; admins get AdminDashboardPage; teachers get TeacherDashboardPage
  if (page === 'dashboard') {
    if (user?.role === 'student') return <StudentDashboardPage onNav={nav} />
    if (user?.role === 'admin' || user?.role === 'super_admin') {
      return <AdminDashboardPage onNav={nav} />
    }
    if (user?.role === 'teacher') {
      return <TeacherDashboardPage onNav={nav} />
    }
    return <DashboardPage onNav={nav} />
  }

  if (page === 'rag')         return <RAGPage           onNav={nav} />
  if (page === 'library')     return <LibraryPage       onNav={nav} />
  if (page === 'testgen')     return <TestGeneratorPage onNav={nav} />
  if (page === 'testresults') return <TestResultsPage   onNav={nav} />
  if (page === 'performance') return <PerformancePage   onNav={nav} />
  if (page === 'career')      return <CareerPage        onNav={nav} />
  if (page === 'profile')     return <ProfilePage       onNav={nav} />
  if (page === 'settings')    return <SettingsPage      onNav={nav} />

  return <ComingSoon page={page} onNav={nav} />
}

// ---------------------------------------------------------------------------
// Root — owns page state and supplies nav to AuthProvider
// ---------------------------------------------------------------------------

export default function App() {
  const [page, setPage] = useState<Page>(() => {
    if (typeof window !== 'undefined') {
      const path = window.location.pathname.replace(/^\//, '')
      const hash = window.location.hash.replace(/^#\/?/, '')
      const target = hash || path

      if (target.startsWith('admin')) return 'admin-dashboard'
      if (target.startsWith('notifications')) return 'notifications'
      if (target.startsWith('profile')) return 'profile'
      if (target.startsWith('settings')) return 'settings'
      if (['chatbot', 'rag', 'testgen', 'testresults', 'performance', 'career', 'library'].includes(target)) {
        return target as Page
      }
    }
    return 'landing'
  })

  // Apply stored theme and accessibility preferences on load
  useEffect(() => {
    applyGlobalPreferences(getSettings())
  }, [])

  const nav = (p: string) => {
    setPage(p as Page)
    if (typeof window !== 'undefined') {
      window.location.hash = `#/${p}`
    }
  }

  return (
    <AuthProvider onNav={nav}>
      <AppRouter page={page} nav={nav} />
    </AuthProvider>
  )
}

