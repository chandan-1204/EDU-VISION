/**
 * src/i18n/config.ts
 * ------------------
 * Phase 54 — Internationalization & Localization Configuration.
 *
 * Defines:
 * - Supported locales: English ('en') and Kannada ('kn')
 * - Default & fallback locale ('en')
 * - Storage keys and language metadata
 * - Directionality mapping (LTR foundation with RTL readiness)
 */

export type SupportedLocale = 'en' | 'kn'

export interface LocaleInfo {
  code: SupportedLocale
  name: string
  nativeName: string
  dir: 'ltr' | 'rtl'
  intlCode: string
}

export const SUPPORTED_LOCALES: Record<SupportedLocale, LocaleInfo> = {
  en: {
    code: 'en',
    name: 'English',
    nativeName: 'English',
    dir: 'ltr',
    intlCode: 'en-IN',
  },
  kn: {
    code: 'kn',
    name: 'Kannada',
    nativeName: 'ಕನ್ನಡ',
    dir: 'ltr',
    intlCode: 'kn-IN',
  },
}

export const DEFAULT_LOCALE: SupportedLocale = 'en'
export const FALLBACK_LOCALE: SupportedLocale = 'en'
export const LANGUAGE_STORAGE_KEY = 'edu_vision_language'

/**
 * Returns text direction ('ltr' | 'rtl') for a given locale.
 */
export function getDirection(locale: string): 'ltr' | 'rtl' {
  if (locale in SUPPORTED_LOCALES) {
    return SUPPORTED_LOCALES[locale as SupportedLocale].dir
  }
  return 'ltr'
}

/**
 * Resolves the initial locale based on:
 * 1. Persisted client setting (localStorage)
 * 2. Browser language (navigator.language if supported)
 * 3. Default fallback ('en')
 */
export function resolveInitialLocale(): SupportedLocale {
  if (typeof window === 'undefined') return DEFAULT_LOCALE

  try {
    // 1. Check direct language storage key
    const stored = localStorage.getItem(LANGUAGE_STORAGE_KEY)
    if (stored === 'en' || stored === 'kn') {
      return stored
    }

    // 2. Check settings store JSON if present
    const settingsRaw = localStorage.getItem('edu_vision_user_settings')
    if (settingsRaw) {
      const parsed = JSON.parse(settingsRaw)
      if (parsed?.language === 'en' || parsed?.language === 'kn') {
        return parsed.language
      }
    }

    // 3. Check browser language
    const browserLang = navigator.language?.toLowerCase() || ''
    if (browserLang.startsWith('kn')) {
      return 'kn'
    }
    if (browserLang.startsWith('en')) {
      return 'en'
    }
  } catch {
    // Fall back safely if localStorage is restricted
  }

  return DEFAULT_LOCALE
}
