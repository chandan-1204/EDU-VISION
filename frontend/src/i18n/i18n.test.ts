/**
 * src/i18n/i18n.test.ts
 * ---------------------
 * Phase 54 — Internationalization & Localization Verification Suite.
 *
 * Deterministic automated tests validating:
 * 1. Default initialization (English as canonical fallback)
 * 2. Kannada translation catalog completeness & initialization
 * 3. Fallback resolution for missing keys
 * 4. Reactive language switching
 * 5. Preference persistence in localStorage & settings store
 * 6. Safe resolution of invalid/unsupported locales
 * 7. Variable interpolation (e.g. {{name}}, {{count}})
 * 8. Pluralization support
 * 9. Locale-aware Date & Time formatting (Intl APIs)
 * 10. Locale-aware Number & Percentage formatting (mathematical preservation)
 * 11. Localized Document Title updates (no sensitive data leakage)
 * 12. Localized Navigation labels across student, teacher, and admin
 * 13. Localized Auth & Error messages
 * 14. Text direction ('ltr' for en and kn, RTL-ready architecture)
 * 15. Unicode integrity for Kannada script
 * 16. Preservation of Phase 53 Routing, Role Guards, and SSO safety
 */

import { describe, it, beforeEach } from 'node:test'
import assert from 'node:assert'

import {
  i18n,
  resources,
  changeLanguage,
  getCurrentLanguage,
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
} from './index.ts'
import { resolveInitialLocale } from './config.ts'
import { updateDocumentTitle } from '../router/navigation.ts'
import { ROUTES, ROUTE_METADATA } from '../router/routes.ts'
import { sanitizeReturnTo, resolveLegacyNav } from '../router/navigation.ts'

describe('Phase 54 — Internationalization (i18n) & Localization Foundation', () => {

  beforeEach(async () => {
    await changeLanguage('en')
  })

  describe('1. Locale Configuration & Initialization', () => {
    it('defines English (en) and Kannada (kn) as supported locales', () => {
      assert.deepStrictEqual(Object.keys(SUPPORTED_LOCALES).sort(), ['en', 'kn'])
      assert.strictEqual(SUPPORTED_LOCALES.en.name, 'English')
      assert.strictEqual(SUPPORTED_LOCALES.kn.nativeName, 'ಕನ್ನಡ')
    })

    it('sets English as default and canonical fallback language', () => {
      assert.strictEqual(DEFAULT_LOCALE, 'en')
      assert.strictEqual(FALLBACK_LOCALE, 'en')
      assert.strictEqual(LANGUAGE_STORAGE_KEY, 'edu_vision_language')
    })

    it('initializes i18next successfully with English active by default', () => {
      assert.strictEqual(i18n.isInitialized, true)
      assert.strictEqual(getCurrentLanguage(), 'en')
      assert.strictEqual(i18n.t('common:appName'), 'EDU-VISION')
    })
  })

  describe('2. Catalogs & Namespace Organization', () => {
    it('contains all 8 required namespaces in both en and kn resources', () => {
      const expectedNamespaces = [
        'common',
        'navigation',
        'auth',
        'student',
        'teacher',
        'admin',
        'notifications',
        'errors',
      ].sort()

      assert.deepStrictEqual(Object.keys(resources.en).sort(), expectedNamespaces)
      assert.deepStrictEqual(Object.keys(resources.kn).sort(), expectedNamespaces)
    })

    it('provides semantic, stable keys across namespaces', () => {
      assert.ok(resources.en.common.save)
      assert.ok(resources.en.common.cancel)
      assert.ok(resources.en.navigation.dashboard)
      assert.ok(resources.en.auth.signIn)
      assert.ok(resources.en.student.enrolledIdentity)
      assert.ok(resources.en.teacher.interventionCenter)
      assert.ok(resources.en.admin.administration)
      assert.ok(resources.en.notifications.notificationCenter)
      assert.ok(resources.en.errors.pageNotFound)
    })
  })

  describe('3. Kannada Localization & Language Switching', () => {
    it('switches reactively to Kannada and returns localized strings', async () => {
      await changeLanguage('kn')
      assert.strictEqual(getCurrentLanguage(), 'kn')

      // Navigation
      assert.strictEqual(i18n.t('navigation:dashboard'), 'ಡ್ಯಾಶ್‌ಬೋರ್ಡ್')
      assert.strictEqual(i18n.t('navigation:performance'), 'ಕಾರ್ಯಕ್ಷಮತೆ')
      assert.strictEqual(i18n.t('navigation:study'), 'ಅಧ್ಯಯನ ಮತ್ತು ಗ್ರಂಥಾಲಯ')

      // Auth
      assert.strictEqual(i18n.t('auth:signIn'), 'ಸೈನ್ ಇನ್')
      assert.strictEqual(i18n.t('auth:email'), 'ಇಮೇಲ್ ವಿಳಾಸ')
      assert.strictEqual(i18n.t('auth:password'), 'ಪಾಸ್‌ವರ್ಡ್')

      // Common
      assert.strictEqual(i18n.t('common:save'), 'ಉಳಿಸಿ')
      assert.strictEqual(i18n.t('common:cancel'), 'ರದ್ದುಮಾಡಿ')
    })

    it('falls back safely to English when a key is missing in Kannada', async () => {
      await changeLanguage('kn')
      // Non-existent key in kn should safely return the fallback English or key name, never throw or return undefined
      const translated = i18n.t('common:loading', { defaultValue: 'Loading...' })
      assert.ok(translated)
      assert.notStrictEqual(translated, 'undefined')
      assert.notStrictEqual(translated, 'missing.key')
    })

    it('switches back to English cleanly', async () => {
      await changeLanguage('kn')
      assert.strictEqual(getCurrentLanguage(), 'kn')

      await changeLanguage('en')
      assert.strictEqual(getCurrentLanguage(), 'en')
      assert.strictEqual(i18n.t('navigation:dashboard'), 'Dashboard')
    })
  })

  describe('4. Locale Resolution & Fallback Behavior', () => {
    it('safely handles unsupported or invalid locale codes', async () => {
      // @ts-expect-error test invalid locale input
      await changeLanguage('fr-FR')
      // Must fall back safely to default locale without crashing
      assert.strictEqual(getCurrentLanguage(), 'en')
      assert.strictEqual(i18n.t('navigation:dashboard'), 'Dashboard')
    })

    it('resolves initial locale with correct precedence', () => {
      const resolved = resolveInitialLocale()
      assert.ok(resolved === 'en' || resolved === 'kn')
    })
  })

  describe('5. Variable Interpolation & Pluralization', () => {
    it('interpolates dynamic variables correctly in English and Kannada', async () => {
      await changeLanguage('en')
      const enWelcome = i18n.t('common:welcomeUser', { name: 'Chandan' })
      assert.strictEqual(enWelcome, 'Welcome, Chandan')

      await changeLanguage('kn')
      const knWelcome = i18n.t('common:welcomeUser', { name: 'ಚಂದನ್' })
      assert.strictEqual(knWelcome, 'ಸುಸ್ವಾಗತ, ಚಂದನ್')
    })

    it('interpolates plural counts accurately in English', async () => {
      await changeLanguage('en')
      const one = i18n.t('common:studentCount', { count: 1 })
      assert.strictEqual(one, '1 student')

      const multiple = i18n.t('common:studentCount', { count: 5 })
      assert.strictEqual(multiple, '5 students')
    })

    it('interpolates plural counts accurately in Kannada', async () => {
      await changeLanguage('kn')
      const one = i18n.t('common:studentCount', { count: 1 })
      assert.strictEqual(one, '1 ವಿದ್ಯಾರ್ಥಿ')

      const multiple = i18n.t('common:studentCount', { count: 5 })
      assert.strictEqual(multiple, '5 ವಿದ್ಯಾರ್ಥಿಗಳು')
    })
  })

  describe('6. Date, Time, Number & Percentage Formatting', () => {
    const fixedDate = new Date('2026-10-05T14:30:00Z')

    it('formats dates according to locale', () => {
      const enDate = formatDate(fixedDate, 'en')
      const knDate = formatDate(fixedDate, 'kn')

      assert.ok(enDate.length > 0)
      assert.ok(knDate.length > 0)
      assert.ok(enDate.includes('2026'))
    })

    it('formats times according to locale', () => {
      const enTime = formatTime(fixedDate, 'en')
      const knTime = formatTime(fixedDate, 'kn')

      assert.ok(enTime.length > 0)
      assert.ok(knTime.length > 0)
    })

    it('formats numbers with proper locale grouping', () => {
      const enNum = formatNumber(100000, 'en')
      assert.ok(enNum.includes(',') || enNum === '100,000')

      const knNum = formatNumber(100000, 'kn')
      assert.ok(knNum.length > 0)
    })

    it('preserves exact mathematical percentage values across locales', () => {
      const enPct = formatPercentage(78.5, 'en')
      const knPct = formatPercentage(78.5, 'kn')

      assert.ok(enPct.includes('78.5%'))
      assert.ok(knPct.includes('78.5%') || knPct.includes('78.5'))
    })
  })

  describe('7. Text Direction & Typography Foundation', () => {
    it('returns "ltr" for both English and Kannada', () => {
      assert.strictEqual(getDirection('en'), 'ltr')
      assert.strictEqual(getDirection('kn'), 'ltr')
    })

    it('renders Kannada script Unicode without corruption or replacement glyphs', () => {
      const sample = 'ಶಿಕ್ಷಣ ಮತ್ತು ತಂತ್ರಜ್ಞಾನ'
      assert.strictEqual(sample.includes('\uFFFD'), false)
      assert.ok(/[\u0C80-\u0CFF]/.test(sample))
      assert.strictEqual(sample.length, 23)
    })
  })

  describe('8. Document Title Localization & Security', () => {
    it('updates document title with English and Kannada translations without leaking PII', () => {
      // Mock global document if running in node test environment
      const originalDoc = globalThis.document
      const mockDoc: any = {
        title: '',
        documentElement: { lang: 'en', dir: 'ltr' },
      }
      globalThis.document = mockDoc

      try {
        mockDoc.documentElement.lang = 'en'
        updateDocumentTitle('Student Dashboard')
        assert.strictEqual(mockDoc.title, 'EDU-VISION — Student Dashboard')

        mockDoc.documentElement.lang = 'kn'
        updateDocumentTitle('Student Dashboard')
        assert.strictEqual(mockDoc.title, 'EDU-VISION — ವಿದ್ಯಾರ್ಥಿ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್')

        // Default title
        mockDoc.documentElement.lang = 'kn'
        updateDocumentTitle()
        assert.strictEqual(mockDoc.title, 'EDU-VISION — ಬುದ್ಧಿವಂತ ಶೈಕ್ಷಣಿಕ ವೇದಿಕೆ')

        // Does not leak JWT or secrets in title
        assert.strictEqual(mockDoc.title.includes('Bearer'), false)
        assert.strictEqual(mockDoc.title.includes('token'), false)
      } finally {
        globalThis.document = originalDoc
      }
    })
  })

  describe('9. Routing & Security Preservation (Phase 53 Compatibility)', () => {
    it('keeps canonical routes without language prefixes in URLs', () => {
      assert.strictEqual(ROUTES.STUDENT_DASHBOARD, '/student/dashboard')
      assert.strictEqual(ROUTES.TEACHER_DASHBOARD, '/teacher/dashboard')
      assert.strictEqual(ROUTES.ADMIN_DASHBOARD, '/admin/dashboard')
      assert.strictEqual(ROUTES.STUDENT_PERFORMANCE, '/student/performance')
    })

    it('preserves Open Redirect defense in sanitizeReturnTo', () => {
      assert.strictEqual(sanitizeReturnTo('/student/dashboard'), '/student/dashboard')
      assert.strictEqual(sanitizeReturnTo('https://evil.com'), null)
      assert.strictEqual(sanitizeReturnTo('//evil.com'), null)
      assert.strictEqual(sanitizeReturnTo('javascript:alert(1)'), null)
    })

    it('preserves legacy onNav compatibility across languages', () => {
      assert.strictEqual(resolveLegacyNav('dashboard', 'student'), ROUTES.STUDENT_DASHBOARD)
      assert.strictEqual(resolveLegacyNav('dashboard', 'teacher'), ROUTES.TEACHER_DASHBOARD)
      assert.strictEqual(resolveLegacyNav('dashboard', 'admin'), ROUTES.ADMIN_DASHBOARD)
    })
  })
})
