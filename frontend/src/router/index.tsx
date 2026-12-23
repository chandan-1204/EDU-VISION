/**
 * src/router/index.tsx
 * --------------------
 * Phase 53 — Professional Frontend Router & Centralized Routing Tree.
 *
 * Implements:
 * - Declarative React Router v7 configuration
 * - Browser history & deep-linking support
 * - Zero-flicker auth state restoration
 * - Strict role guards (Student, Teacher, Admin)
 * - Safe returnTo parameter redirect on login
 * - Enterprise SSO ticket and code callback preservation
 * - Transparent migration of legacy hash URLs (#/...) to HTML5 History
 * - Professional 404 and 403 experiences
 * - 100% backward compatibility for all pages and components
 */

import { Suspense, lazy, useEffect, useMemo } from 'react'
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  useLocation,
  useNavigate,
} from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { ROUTES, ROUTE_METADATA } from './routes'
import {
  getRoleHome,
  resolveLegacyNav,
  updateDocumentTitle,
} from './navigation'
import {
  AuthLoading,
  ProtectedRoute,
  StudentRoute,
  TeacherRoute,
  AdminRoute,
  PublicOnlyRoute,
} from './guards'

// Route-level code splitting for fast initial load
const LandingPage = lazy(() => import('../pages/LandingPage'))
const LoginPage = lazy(() => import('../pages/LoginPage'))
const RegisterPage = lazy(() => import('../pages/RegisterPage'))
const ResetPasswordPage = lazy(() => import('../pages/ResetPasswordPage'))
const StudentDashboardPage = lazy(() => import('../pages/StudentDashboardPage'))
const TeacherDashboardPage = lazy(() => import('../pages/TeacherDashboardPage'))
const AdminDashboardPage = lazy(() => import('../pages/AdminDashboardPage'))
const PerformancePage = lazy(() => import('../pages/PerformancePage'))
const LibraryPage = lazy(() => import('../pages/LibraryPage'))
const TestGeneratorPage = lazy(() => import('../pages/TestGeneratorPage'))
const TestResultsPage = lazy(() => import('../pages/TestResultsPage'))
const ChatbotPage = lazy(() => import('../pages/ChatbotPage'))
const RAGPage = lazy(() => import('../pages/RAGPage'))
const CareerPage = lazy(() => import('../pages/CareerPage'))
const NotificationCenterPage = lazy(() => import('../pages/NotificationCenterPage'))
const ProfilePage = lazy(() => import('../pages/ProfilePage'))
const SettingsPage = lazy(() => import('../pages/SettingsPage'))
const NotFoundPage = lazy(() => import('../pages/NotFoundPage'))
const UnauthorizedPage = lazy(() => import('../pages/UnauthorizedPage'))

// ─── Legacy Redirect Adapters ────────────────────────────────────────────────

function LegacyDashboardRedirect() {
  const { user } = useAuth()
  return <Navigate to={getRoleHome(user?.role)} replace />
}

function LegacyNotificationsRedirect() {
  const { user } = useAuth()
  if (user?.role === 'teacher') return <Navigate to={ROUTES.TEACHER_NOTIFICATIONS} replace />
  if (user?.role === 'admin' || user?.role === 'super_admin') return <Navigate to={ROUTES.ADMIN_NOTIFICATIONS} replace />
  return <Navigate to={ROUTES.STUDENT_NOTIFICATIONS} replace />
}

function LegacyProfileRedirect() {
  const { user } = useAuth()
  if (user?.role === 'teacher') return <Navigate to={ROUTES.TEACHER_PROFILE} replace />
  if (user?.role === 'admin' || user?.role === 'super_admin') return <Navigate to={ROUTES.ADMIN_PROFILE} replace />
  return <Navigate to={ROUTES.STUDENT_PROFILE} replace />
}

function LegacySettingsRedirect() {
  const { user } = useAuth()
  if (user?.role === 'teacher') return <Navigate to={ROUTES.TEACHER_SETTINGS} replace />
  if (user?.role === 'admin' || user?.role === 'super_admin') return <Navigate to={ROUTES.ADMIN_SETTINGS} replace />
  return <Navigate to={ROUTES.STUDENT_SETTINGS} replace />
}

// ─── Route Manager (Titles, Hash Migration & Centralized Navigation) ─────────

function RouteManager() {
  const location = useLocation()
  const navigate = useNavigate()
  const { user } = useAuth()

  // 1. Transparent migration from legacy hash routing (#/...) to HTML5 History
  useEffect(() => {
    if (typeof window === 'undefined') return
    const hash = window.location.hash
    if (hash && hash.startsWith('#/')) {
      const hashContent = hash.substring(2) // remove '#/'
      const [path, query] = hashContent.split('?')
      const canonical = resolveLegacyNav(path, user?.role)
      const fullTarget = query ? `${canonical}?${query}` : canonical
      navigate(fullTarget, { replace: true })
    }
  }, [navigate, user?.role])

  // 2. Synchronize route-aware document titles (with reactive language change support)
  useEffect(() => {
    const syncTitle = () => {
      const meta = ROUTE_METADATA[location.pathname]
      if (meta?.title) {
        updateDocumentTitle(meta.title)
      } else {
        updateDocumentTitle()
      }
    }
    syncTitle()
    window.addEventListener('languagechange', syncTitle)
    return () => window.removeEventListener('languagechange', syncTitle)
  }, [location.pathname])

  // 3. Reusable backward-compatible onNav adapter for all existing components
  const onNav = useMemo(() => {
    return (pageKey: string) => {
      const target = resolveLegacyNav(pageKey, user?.role)
      navigate(target)
    }
  }, [navigate, user?.role])

  return (
    <Suspense fallback={<AuthLoading />}>
      <Routes>
      {/* ── Public Routes ── */}
      <Route path={ROUTES.HOME} element={<LandingPage onNav={onNav} />} />
      <Route
        path={ROUTES.LOGIN}
        element={
          <PublicOnlyRoute>
            <LoginPage onNav={onNav} />
          </PublicOnlyRoute>
        }
      />
      <Route
        path={ROUTES.REGISTER}
        element={
          <PublicOnlyRoute>
            <RegisterPage onNav={onNav} />
          </PublicOnlyRoute>
        }
      />
      <Route
        path={ROUTES.VERIFY_OTP}
        element={
          <PublicOnlyRoute>
            <RegisterPage onNav={onNav} />
          </PublicOnlyRoute>
        }
      />
      <Route path={ROUTES.FORGOT_PASSWORD} element={<ResetPasswordPage />} />
      <Route path={ROUTES.RESET_PASSWORD} element={<ResetPasswordPage />} />
      <Route path={ROUTES.SSO_CALLBACK} element={<LoginPage onNav={onNav} />} />
      <Route path={ROUTES.UNAUTHORIZED} element={<UnauthorizedPage />} />
      <Route path={ROUTES.NOT_FOUND} element={<NotFoundPage />} />

      {/* ── Student Routes ── */}
      <Route path={ROUTES.STUDENT_ROOT} element={<Navigate to={ROUTES.STUDENT_DASHBOARD} replace />} />
      <Route
        path={ROUTES.STUDENT_DASHBOARD}
        element={
          <StudentRoute>
            <StudentDashboardPage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_PERFORMANCE}
        element={
          <StudentRoute>
            <PerformancePage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_STUDY}
        element={
          <StudentRoute>
            <LibraryPage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_MOCK_EXAM}
        element={
          <StudentRoute>
            <TestGeneratorPage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_MOCK_RESULTS}
        element={
          <StudentRoute>
            <TestResultsPage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_CHATBOT}
        element={
          <StudentRoute>
            <ChatbotPage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_RAG}
        element={
          <StudentRoute>
            <RAGPage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_CAREER}
        element={
          <StudentRoute>
            <CareerPage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_NOTIFICATIONS}
        element={
          <StudentRoute>
            <NotificationCenterPage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_PROFILE}
        element={
          <StudentRoute>
            <ProfilePage onNav={onNav} />
          </StudentRoute>
        }
      />
      <Route
        path={ROUTES.STUDENT_SETTINGS}
        element={
          <StudentRoute>
            <SettingsPage onNav={onNav} />
          </StudentRoute>
        }
      />

      {/* ── Teacher Routes ── */}
      <Route path={ROUTES.TEACHER_ROOT} element={<Navigate to={ROUTES.TEACHER_DASHBOARD} replace />} />
      <Route
        path={ROUTES.TEACHER_DASHBOARD}
        element={
          <TeacherRoute>
            <TeacherDashboardPage onNav={onNav} />
          </TeacherRoute>
        }
      />
      <Route
        path={ROUTES.TEACHER_STUDENTS}
        element={
          <TeacherRoute>
            <TeacherDashboardPage onNav={onNav} />
          </TeacherRoute>
        }
      />
      <Route
        path={ROUTES.TEACHER_INTERVENTIONS}
        element={
          <TeacherRoute>
            <TeacherDashboardPage onNav={onNav} />
          </TeacherRoute>
        }
      />
      <Route
        path={ROUTES.TEACHER_REPORTS}
        element={
          <TeacherRoute>
            <TeacherDashboardPage onNav={onNav} />
          </TeacherRoute>
        }
      />
      <Route
        path={ROUTES.TEACHER_NOTIFICATIONS}
        element={
          <TeacherRoute>
            <NotificationCenterPage onNav={onNav} />
          </TeacherRoute>
        }
      />
      <Route
        path={ROUTES.TEACHER_PROFILE}
        element={
          <TeacherRoute>
            <ProfilePage onNav={onNav} />
          </TeacherRoute>
        }
      />
      <Route
        path={ROUTES.TEACHER_SETTINGS}
        element={
          <TeacherRoute>
            <SettingsPage onNav={onNav} />
          </TeacherRoute>
        }
      />

      {/* ── Admin Routes ── */}
      <Route path={ROUTES.ADMIN_ROOT} element={<Navigate to={ROUTES.ADMIN_DASHBOARD} replace />} />
      <Route
        path={ROUTES.ADMIN_DASHBOARD}
        element={
          <AdminRoute>
            <AdminDashboardPage onNav={onNav} />
          </AdminRoute>
        }
      />
      <Route
        path={ROUTES.ADMIN_ACADEMIC}
        element={
          <AdminRoute>
            <AdminDashboardPage onNav={onNav} />
          </AdminRoute>
        }
      />
      <Route
        path={ROUTES.ADMIN_ANALYTICS}
        element={
          <AdminRoute>
            <AdminDashboardPage onNav={onNav} />
          </AdminRoute>
        }
      />
      <Route
        path={ROUTES.ADMIN_STUDENTS}
        element={
          <AdminRoute>
            <AdminDashboardPage onNav={onNav} />
          </AdminRoute>
        }
      />
      <Route
        path={ROUTES.ADMIN_TEACHERS}
        element={
          <AdminRoute>
            <AdminDashboardPage onNav={onNav} />
          </AdminRoute>
        }
      />
      <Route
        path={ROUTES.ADMIN_INSTITUTION}
        element={
          <AdminRoute>
            <AdminDashboardPage onNav={onNav} />
          </AdminRoute>
        }
      />
      <Route
        path={ROUTES.ADMIN_NOTIFICATIONS}
        element={
          <AdminRoute>
            <NotificationCenterPage onNav={onNav} />
          </AdminRoute>
        }
      />
      <Route
        path={ROUTES.ADMIN_PROFILE}
        element={
          <AdminRoute>
            <ProfilePage onNav={onNav} />
          </AdminRoute>
        }
      />
      <Route
        path={ROUTES.ADMIN_SETTINGS}
        element={
          <AdminRoute>
            <SettingsPage onNav={onNav} />
          </AdminRoute>
        }
      />

      {/* ── Deep-Linking Resource Routes ── */}
      <Route
        path={ROUTES.DOCUMENTS}
        element={
          <ProtectedRoute>
            <LibraryPage onNav={onNav} />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.DOCUMENT_DETAIL}
        element={
          <ProtectedRoute>
            <LibraryPage onNav={onNav} />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.REPORTS}
        element={
          <TeacherRoute>
            <TeacherDashboardPage onNav={onNav} />
          </TeacherRoute>
        }
      />
      <Route
        path={ROUTES.REPORT_COHORT}
        element={
          <TeacherRoute>
            <TeacherDashboardPage onNav={onNav} />
          </TeacherRoute>
        }
      />
      <Route
        path={ROUTES.REPORT_STUDENT}
        element={
          <ProtectedRoute>
            <PerformancePage onNav={onNav} />
          </ProtectedRoute>
        }
      />

      {/* ── Legacy Aliases ── */}
      <Route
        path={ROUTES.LEGACY_DASHBOARD}
        element={
          <ProtectedRoute>
            <LegacyDashboardRedirect />
          </ProtectedRoute>
        }
      />
      <Route path={ROUTES.LEGACY_ADMIN_DASHBOARD} element={<Navigate to={ROUTES.ADMIN_DASHBOARD} replace />} />
      <Route path={ROUTES.LEGACY_PERFORMANCE} element={<Navigate to={ROUTES.STUDENT_PERFORMANCE} replace />} />
      <Route path={ROUTES.LEGACY_LIBRARY} element={<Navigate to={ROUTES.STUDENT_STUDY} replace />} />
      <Route path="/study" element={<Navigate to={ROUTES.STUDENT_STUDY} replace />} />
      <Route path={ROUTES.LEGACY_TESTGEN} element={<Navigate to={ROUTES.STUDENT_MOCK_EXAM} replace />} />
      <Route path="/mock-exam" element={<Navigate to={ROUTES.STUDENT_MOCK_EXAM} replace />} />
      <Route path={ROUTES.LEGACY_TESTRESULTS} element={<Navigate to={ROUTES.STUDENT_MOCK_RESULTS} replace />} />
      <Route path={ROUTES.LEGACY_CHATBOT} element={<Navigate to={ROUTES.STUDENT_CHATBOT} replace />} />
      <Route path={ROUTES.LEGACY_RAG} element={<Navigate to={ROUTES.STUDENT_RAG} replace />} />
      <Route path={ROUTES.LEGACY_CAREER} element={<Navigate to={ROUTES.STUDENT_CAREER} replace />} />
      <Route
        path={ROUTES.LEGACY_NOTIFICATIONS}
        element={
          <ProtectedRoute>
            <LegacyNotificationsRedirect />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.LEGACY_PROFILE}
        element={
          <ProtectedRoute>
            <LegacyProfileRedirect />
          </ProtectedRoute>
        }
      />
      <Route
        path={ROUTES.LEGACY_SETTINGS}
        element={
          <ProtectedRoute>
            <LegacySettingsRedirect />
          </ProtectedRoute>
        }
      />

      {/* ── 404 Catch-All ── */}
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
    </Suspense>
  )
}

export function AppRouterRoot() {
  return (
    <BrowserRouter>
      <RouteManager />
    </BrowserRouter>
  )
}

export default AppRouterRoot
