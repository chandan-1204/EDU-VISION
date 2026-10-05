/**
 * src/router/navigation.ts
 * ------------------------
 * Phase 53 — Safe navigation, redirect resolution, and route utilities.
 *
 * Implements:
 * - Role-based home resolution
 * - Safe returnTo validation (prevents Open Redirect vulnerabilities)
 * - Legacy navigation resolver (100% backward compatibility with onNav('...'))
 * - Route-aware document title management
 */

import { ROUTES, type UserRole } from './routes.ts'

/**
 * Returns the canonical dashboard path for a given user role.
 */
export function getRoleHome(role?: string | null): string {
  if (!role) return ROUTES.LOGIN
  switch (role) {
    case 'student':
      return ROUTES.STUDENT_DASHBOARD
    case 'teacher':
      return ROUTES.TEACHER_DASHBOARD
    case 'admin':
    case 'super_admin':
      return ROUTES.ADMIN_DASHBOARD
    default:
      return ROUTES.LOGIN
  }
}

/**
 * Sanitizes returnTo parameter to prevent Open Redirect attacks.
 * Only allows relative paths starting with a single '/' and rejects external protocols or protocol-relative '//'.
 */
export function sanitizeReturnTo(url?: string | null): string | null {
  if (!url || typeof url !== 'string') return null

  const trimmed = url.trim()

  // Must begin with a single '/' and not '//' (protocol-relative)
  if (!trimmed.startsWith('/') || trimmed.startsWith('//')) {
    return null
  }

  // Reject URLs with embedded scheme like '/\example.com' or '/http://'
  if (/^[/\\]{2,}/.test(trimmed)) {
    return null
  }

  // Reject protocol strings
  if (/[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)) {
    return null
  }

  // Reject non-printable or control characters
  if (/[\x00-\x1F\x7F]/.test(trimmed)) {
    return null
  }

  return trimmed
}

/**
 * Maps legacy page keys (from Phase 28-52 onNav('...')) to modern canonical URLs.
 * Also gracefully handles if modern URLs or relative paths are passed directly.
 */
export function resolveLegacyNav(pageKey: string, role?: string | null): string {
  if (!pageKey) return getRoleHome(role)

  // If already a path starting with '/', return it
  if (pageKey.startsWith('/')) {
    return pageKey
  }

  switch (pageKey) {
    case 'landing':
    case 'home':
      return ROUTES.HOME
    case 'login':
      return ROUTES.LOGIN
    case 'register':
      return ROUTES.REGISTER
    case 'dashboard':
      return getRoleHome(role)
    case 'admin-dashboard':
    case 'admin':
      return ROUTES.ADMIN_DASHBOARD
    case 'performance':
      return ROUTES.STUDENT_PERFORMANCE
    case 'library':
    case 'study':
      return ROUTES.STUDENT_STUDY
    case 'testgen':
    case 'mock-exam':
      return ROUTES.STUDENT_MOCK_EXAM
    case 'testresults':
    case 'mock-exam-results':
      return ROUTES.STUDENT_MOCK_RESULTS
    case 'chatbot':
      return ROUTES.STUDENT_CHATBOT
    case 'rag':
      return ROUTES.STUDENT_RAG
    case 'career':
      return ROUTES.STUDENT_CAREER
    case 'notifications':
      if (role === 'teacher') return ROUTES.TEACHER_NOTIFICATIONS
      if (role === 'admin' || role === 'super_admin') return ROUTES.ADMIN_NOTIFICATIONS
      return ROUTES.STUDENT_NOTIFICATIONS
    case 'profile':
      if (role === 'teacher') return ROUTES.TEACHER_PROFILE
      if (role === 'admin' || role === 'super_admin') return ROUTES.ADMIN_PROFILE
      return ROUTES.STUDENT_PROFILE
    case 'settings':
      if (role === 'teacher') return ROUTES.TEACHER_SETTINGS
      if (role === 'admin' || role === 'super_admin') return ROUTES.ADMIN_SETTINGS
      return ROUTES.STUDENT_SETTINGS
    default:
      return `/${pageKey}`
  }
}

const TITLE_MAP_KN: Record<string, string> = {
  'Intelligent Academic Platform': 'ಬುದ್ಧಿವಂತ ಶೈಕ್ಷಣಿಕ ವೇದಿಕೆ',
  'Sign In': 'ಲಾಗಿನ್',
  'Register Account': 'ಖಾತೆ ನೋಂದಣಿ',
  'Student Dashboard': 'ವಿದ್ಯಾರ್ಥಿ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್',
  'Performance Intelligence': 'ಕಾರ್ಯಕ್ಷಮತೆ ವಿಶ್ಲೇಷಣೆ',
  'Curriculum Library & Notes': 'ಪಠ್ಯಕ್ರಮ ಗ್ರಂಥಾಲಯ ಮತ್ತು ಟಿಪ್ಪಣಿಗಳು',
  'Mock Exam Generator': 'ಮಾದರಿ ಪರೀಕ್ಷೆ ತಯಾರಕ',
  'Exam Performance Results': 'ಪರೀಕ್ಷಾ ಫಲಿತಾಂಶಗಳು',
  'AI Academic Assistant': 'ಕೃತಕ ಬುದ್ಧಿಮತ್ತೆ ಶೈಕ್ಷಣಿಕ ಸಹಾಯಕ',
  'RAG Research & Uploads': 'ಆರ್‌ಎಜಿ ಸಂಶೋಧನೆ ಮತ್ತು ದಾಖಲೆಗಳು',
  'Career Pathway & Recommendations': 'ವೃತ್ತಿ ಮಾರ್ಗ ಮತ್ತು ಶಿಫಾರಸುಗಳು',
  'Academic Alerts & Notifications': 'ಶೈಕ್ಷಣಿಕ ಎಚ್ಚರಿಕೆಗಳು ಮತ್ತು ಅಧಿಸೂಚನೆಗಳು',
  'User Profile': 'ಬಳಕೆದಾರರ ಪ್ರೊಫೈಲ್',
  'System Preferences': 'ವ್ಯವಸ್ಥೆಯ ಸೆಟ್ಟಿಂಗ್‌ಗಳು',
  'Teacher Intelligence Dashboard': 'ಶಿಕ್ಷಕರ ಗುಪ್ತಚರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್',
  'Institution Administration': 'ಸಂಸ್ಥೆಯ ಆಡಳಿತ',
  'Access Restricted': 'ಪ್ರವೇಶ ನಿರ್ಬಂಧಿಸಲಾಗಿದೆ',
  'Page Not Found': 'ಪುಟ ಕಂಡುಬಂದಿಲ್ಲ',
}

/**
 * Updates document.title safely without exposing confidential data.
 * Supports localized Kannada titles when active language is 'kn'.
 */
export function updateDocumentTitle(title?: string): void {
  if (typeof document === 'undefined') return
  const isKn = document.documentElement?.lang === 'kn' ||
    (typeof localStorage !== 'undefined' && localStorage.getItem('edu_vision_language') === 'kn')

  if (title) {
    const localized = isKn && TITLE_MAP_KN[title] ? TITLE_MAP_KN[title] : title
    document.title = `EDU-VISION — ${localized}`
  } else {
    const defaultTitle = isKn ? 'ಬುದ್ಧಿವಂತ ಶೈಕ್ಷಣಿಕ ವೇದಿಕೆ' : 'Intelligent Academic Platform'
    document.title = `EDU-VISION — ${defaultTitle}`
  }
}
