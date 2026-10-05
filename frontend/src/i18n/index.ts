/**
 * src/i18n/index.ts
 * -----------------
 * Phase 54 — Centralized Internationalization & Localization Engine.
 *
 * Configures i18next with react-i18next:
 * - English ('en') as canonical source of truth & fallback
 * - Kannada ('kn') as full first-class localized language
 * - Bundled namespaces: common, navigation, auth, student, teacher, admin, notifications, errors
 * - Reactive locale switching without full-page reloads
 * - DOM document language and direction synchronization
 */

import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

// Configuration & Formatters
import {
  SUPPORTED_LOCALES,
  DEFAULT_LOCALE,
  FALLBACK_LOCALE,
  LANGUAGE_STORAGE_KEY,
  resolveInitialLocale,
  getDirection,
  type SupportedLocale,
} from './config.ts'
import {
  formatDate,
  formatTime,
  formatNumber,
  formatPercentage,
} from './formatters.ts'

// English Catalogs
import enCommon from './locales/en/common.json' with { type: 'json' }
import enNavigation from './locales/en/navigation.json' with { type: 'json' }
import enAuth from './locales/en/auth.json' with { type: 'json' }
import enStudent from './locales/en/student.json' with { type: 'json' }
import enTeacher from './locales/en/teacher.json' with { type: 'json' }
import enAdmin from './locales/en/admin.json' with { type: 'json' }
import enNotifications from './locales/en/notifications.json' with { type: 'json' }
import enErrors from './locales/en/errors.json' with { type: 'json' }

// Kannada Catalogs
import knCommon from './locales/kn/common.json' with { type: 'json' }
import knNavigation from './locales/kn/navigation.json' with { type: 'json' }
import knAuth from './locales/kn/auth.json' with { type: 'json' }
import knStudent from './locales/kn/student.json' with { type: 'json' }
import knTeacher from './locales/kn/teacher.json' with { type: 'json' }
import knAdmin from './locales/kn/admin.json' with { type: 'json' }
import knNotifications from './locales/kn/notifications.json' with { type: 'json' }
import knErrors from './locales/kn/errors.json' with { type: 'json' }

export const resources = {
  en: {
    common: enCommon,
    navigation: enNavigation,
    auth: enAuth,
    student: enStudent,
    teacher: enTeacher,
    admin: enAdmin,
    notifications: enNotifications,
    errors: enErrors,
  },
  kn: {
    common: knCommon,
    navigation: knNavigation,
    auth: knAuth,
    student: knStudent,
    teacher: knTeacher,
    admin: knAdmin,
    notifications: knNotifications,
    errors: knErrors,
  },
} as const

const initialLocale = resolveInitialLocale()

// Synchronize DOM attributes on load
if (typeof document !== 'undefined') {
  document.documentElement.lang = initialLocale
  document.documentElement.dir = getDirection(initialLocale)
}

if (!i18n.isInitialized) {
  i18n.use(initReactI18next).init({
    resources,
    lng: initialLocale,
    fallbackLng: FALLBACK_LOCALE,
    defaultNS: 'common',
    ns: [
      'common',
      'navigation',
      'auth',
      'student',
      'teacher',
      'admin',
      'notifications',
      'errors',
    ],
    interpolation: {
      escapeValue: false, // React already escapes values safely
    },
    react: {
      useSuspense: false, // Avoid loading flicker during transitions
    },
  })
}

/**
 * Changes active application language reactively and synchronizes persistence.
 */
export async function changeLanguage(lang: SupportedLocale): Promise<void> {
  const target = lang in SUPPORTED_LOCALES ? lang : DEFAULT_LOCALE
  await i18n.changeLanguage(target)

  if (typeof window !== 'undefined') {
    try {
      localStorage.setItem(LANGUAGE_STORAGE_KEY, target)

      // Also synchronize settings store if present
      const settingsRaw = localStorage.getItem('edu_vision_user_settings')
      if (settingsRaw) {
        const parsed = JSON.parse(settingsRaw)
        localStorage.setItem(
          'edu_vision_user_settings',
          JSON.stringify({ ...parsed, language: target })
        )
      }
    } catch {}

    if (typeof document !== 'undefined') {
      document.documentElement.lang = target
      document.documentElement.dir = getDirection(target)
      window.dispatchEvent(new CustomEvent('languagechange', { detail: { language: target } }))
    }
  }
}

/**
 * Returns currently active language code ('en' | 'kn').
 */
export function getCurrentLanguage(): SupportedLocale {
  return (i18n.language as SupportedLocale) || DEFAULT_LOCALE
}

export {
  i18n,
  SUPPORTED_LOCALES,
  DEFAULT_LOCALE,
  FALLBACK_LOCALE,
  LANGUAGE_STORAGE_KEY,
  getDirection,
  formatDate,
  formatTime,
  formatNumber,
  formatPercentage,
  type SupportedLocale,
}

export default i18n
