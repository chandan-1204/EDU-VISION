/**
 * src/router/routes.ts
 * --------------------
 * Phase 53 — Centralized declarative route configurations and metadata.
 *
 * Defines canonical paths, permitted roles, document titles, and route keys.
 * Strictly adheres to EDU-VISION multi-college RBAC and security isolation.
 */

export type UserRole = 'student' | 'teacher' | 'admin' | 'super_admin'

export interface RouteMeta {
  path: string
  title: string
  allowedRoles?: UserRole[]
  isPublic?: boolean
  publicOnly?: boolean
  description?: string
}

export const ROUTES = {
  // Public Routes
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  VERIFY_OTP: '/verify-otp',
  FORGOT_PASSWORD: '/forgot-password',
  RESET_PASSWORD: '/reset-password',
  SSO_CALLBACK: '/sso/callback',
  UNAUTHORIZED: '/unauthorized',
  NOT_FOUND: '/404',

  // Student Section
  STUDENT_ROOT: '/student',
  STUDENT_DASHBOARD: '/student/dashboard',
  STUDENT_PERFORMANCE: '/student/performance',
  STUDENT_STUDY: '/student/study',
  STUDENT_MOCK_EXAM: '/student/mock-exam',
  STUDENT_MOCK_RESULTS: '/student/mock-exam/results',
  STUDENT_CHATBOT: '/student/chatbot',
  STUDENT_RAG: '/student/rag',
  STUDENT_CAREER: '/student/career',
  STUDENT_NOTIFICATIONS: '/student/notifications',
  STUDENT_PROFILE: '/student/profile',
  STUDENT_SETTINGS: '/student/settings',

  // Teacher Section
  TEACHER_ROOT: '/teacher',
  TEACHER_DASHBOARD: '/teacher/dashboard',
  TEACHER_STUDENTS: '/teacher/students',
  TEACHER_INTERVENTIONS: '/teacher/interventions',
  TEACHER_REPORTS: '/teacher/reports',
  TEACHER_NOTIFICATIONS: '/teacher/notifications',
  TEACHER_PROFILE: '/teacher/profile',
  TEACHER_SETTINGS: '/teacher/settings',

  // Admin Section
  ADMIN_ROOT: '/admin',
  ADMIN_DASHBOARD: '/admin/dashboard',
  ADMIN_ACADEMIC: '/admin/academic',
  ADMIN_ANALYTICS: '/admin/analytics',
  ADMIN_STUDENTS: '/admin/students',
  ADMIN_TEACHERS: '/admin/teachers',
  ADMIN_INSTITUTION: '/admin/institution',
  ADMIN_NOTIFICATIONS: '/admin/notifications',
  ADMIN_PROFILE: '/admin/profile',
  ADMIN_SETTINGS: '/admin/settings',

  // Deep-linking Resource Routes
  DOCUMENTS: '/documents',
  DOCUMENT_DETAIL: '/documents/:documentId',
  REPORTS: '/reports',
  REPORT_COHORT: '/reports/cohort/:offeringId',
  REPORT_STUDENT: '/reports/student/:studentId',

  // Legacy Aliases
  LEGACY_DASHBOARD: '/dashboard',
  LEGACY_PERFORMANCE: '/performance',
  LEGACY_LIBRARY: '/library',
  LEGACY_CHATBOT: '/chatbot',
  LEGACY_RAG: '/rag',
  LEGACY_TESTGEN: '/testgen',
  LEGACY_TESTRESULTS: '/testresults',
  LEGACY_CAREER: '/career',
  LEGACY_NOTIFICATIONS: '/notifications',
  LEGACY_PROFILE: '/profile',
  LEGACY_SETTINGS: '/settings',
  LEGACY_ADMIN_DASHBOARD: '/admin-dashboard',
} as const

export const ROUTE_METADATA: Record<string, RouteMeta> = {
  [ROUTES.HOME]: {
    path: ROUTES.HOME,
    title: 'Intelligent Academic Platform',
    isPublic: true,
  },
  [ROUTES.LOGIN]: {
    path: ROUTES.LOGIN,
    title: 'Sign In',
    isPublic: true,
    publicOnly: true,
  },
  [ROUTES.REGISTER]: {
    path: ROUTES.REGISTER,
    title: 'Account Registration',
    isPublic: true,
    publicOnly: true,
  },
  [ROUTES.VERIFY_OTP]: {
    path: ROUTES.VERIFY_OTP,
    title: 'Verify OTP',
    isPublic: true,
    publicOnly: true,
  },
  [ROUTES.FORGOT_PASSWORD]: {
    path: ROUTES.FORGOT_PASSWORD,
    title: 'Forgot Password',
    isPublic: true,
  },
  [ROUTES.RESET_PASSWORD]: {
    path: ROUTES.RESET_PASSWORD,
    title: 'Reset Password',
    isPublic: true,
  },
  [ROUTES.UNAUTHORIZED]: {
    path: ROUTES.UNAUTHORIZED,
    title: 'Access Restricted',
    isPublic: true,
  },
  [ROUTES.NOT_FOUND]: {
    path: ROUTES.NOT_FOUND,
    title: 'Page Not Found',
    isPublic: true,
  },

  // Student Meta
  [ROUTES.STUDENT_DASHBOARD]: {
    path: ROUTES.STUDENT_DASHBOARD,
    title: 'Student Dashboard',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_PERFORMANCE]: {
    path: ROUTES.STUDENT_PERFORMANCE,
    title: 'Academic Performance & Intelligence',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_STUDY]: {
    path: ROUTES.STUDENT_STUDY,
    title: 'Study Notes & Library',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_MOCK_EXAM]: {
    path: ROUTES.STUDENT_MOCK_EXAM,
    title: 'Mock Exam Generator',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_MOCK_RESULTS]: {
    path: ROUTES.STUDENT_MOCK_RESULTS,
    title: 'Mock Exam Results & Evaluation',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_CHATBOT]: {
    path: ROUTES.STUDENT_CHATBOT,
    title: 'AI Academic Companion',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_RAG]: {
    path: ROUTES.STUDENT_RAG,
    title: 'RAG Knowledge Assistant',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_CAREER]: {
    path: ROUTES.STUDENT_CAREER,
    title: 'Career & Industry Roadmap',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_NOTIFICATIONS]: {
    path: ROUTES.STUDENT_NOTIFICATIONS,
    title: 'Student Notification Center',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_PROFILE]: {
    path: ROUTES.STUDENT_PROFILE,
    title: 'Student Profile',
    allowedRoles: ['student'],
  },
  [ROUTES.STUDENT_SETTINGS]: {
    path: ROUTES.STUDENT_SETTINGS,
    title: 'Student Settings',
    allowedRoles: ['student'],
  },

  // Teacher Meta
  [ROUTES.TEACHER_DASHBOARD]: {
    path: ROUTES.TEACHER_DASHBOARD,
    title: 'Faculty Intelligence Dashboard',
    allowedRoles: ['teacher'],
  },
  [ROUTES.TEACHER_STUDENTS]: {
    path: ROUTES.TEACHER_STUDENTS,
    title: 'Assigned Student Cohorts',
    allowedRoles: ['teacher'],
  },
  [ROUTES.TEACHER_INTERVENTIONS]: {
    path: ROUTES.TEACHER_INTERVENTIONS,
    title: 'Academic Interventions & Outcomes',
    allowedRoles: ['teacher'],
  },
  [ROUTES.TEACHER_REPORTS]: {
    path: ROUTES.TEACHER_REPORTS,
    title: 'Academic Intelligence Reports',
    allowedRoles: ['teacher'],
  },
  [ROUTES.TEACHER_NOTIFICATIONS]: {
    path: ROUTES.TEACHER_NOTIFICATIONS,
    title: 'Faculty Notification Center',
    allowedRoles: ['teacher'],
  },
  [ROUTES.TEACHER_PROFILE]: {
    path: ROUTES.TEACHER_PROFILE,
    title: 'Faculty Profile',
    allowedRoles: ['teacher'],
  },
  [ROUTES.TEACHER_SETTINGS]: {
    path: ROUTES.TEACHER_SETTINGS,
    title: 'Faculty Settings',
    allowedRoles: ['teacher'],
  },

  // Admin Meta
  [ROUTES.ADMIN_DASHBOARD]: {
    path: ROUTES.ADMIN_DASHBOARD,
    title: 'Institution Administration',
    allowedRoles: ['admin', 'super_admin'],
  },
  [ROUTES.ADMIN_ACADEMIC]: {
    path: ROUTES.ADMIN_ACADEMIC,
    title: 'Academic Structure & Course Offerings',
    allowedRoles: ['admin', 'super_admin'],
  },
  [ROUTES.ADMIN_ANALYTICS]: {
    path: ROUTES.ADMIN_ANALYTICS,
    title: 'Institution Analytics & Evidence',
    allowedRoles: ['admin', 'super_admin'],
  },
  [ROUTES.ADMIN_STUDENTS]: {
    path: ROUTES.ADMIN_STUDENTS,
    title: 'Student Lifecycle Governance',
    allowedRoles: ['admin', 'super_admin'],
  },
  [ROUTES.ADMIN_TEACHERS]: {
    path: ROUTES.ADMIN_TEACHERS,
    title: 'Faculty Directory & Assignments',
    allowedRoles: ['admin', 'super_admin'],
  },
  [ROUTES.ADMIN_INSTITUTION]: {
    path: ROUTES.ADMIN_INSTITUTION,
    title: 'Institution Configuration & Profile',
    allowedRoles: ['admin', 'super_admin'],
  },
  [ROUTES.ADMIN_NOTIFICATIONS]: {
    path: ROUTES.ADMIN_NOTIFICATIONS,
    title: 'Administrative Notification Center',
    allowedRoles: ['admin', 'super_admin'],
  },
  [ROUTES.ADMIN_PROFILE]: {
    path: ROUTES.ADMIN_PROFILE,
    title: 'Administrator Profile',
    allowedRoles: ['admin', 'super_admin'],
  },
  [ROUTES.ADMIN_SETTINGS]: {
    path: ROUTES.ADMIN_SETTINGS,
    title: 'System Preferences & Settings',
    allowedRoles: ['admin', 'super_admin'],
  },
}
