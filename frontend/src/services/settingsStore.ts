/**
 * src/services/settingsStore.ts
 * ------------------------------
 * Type-safe persistent store for EDU-VISION application preferences,
 * theme configuration, AI options, and accessibility settings.
 */

export interface AppSettings {
  // Appearance
  theme: 'light' | 'dark' | 'system'
  compactMode: boolean

  // AI Preferences
  aiResponseStyle: 'concise' | 'balanced' | 'detailed'
  aiDifficulty: 'beginner' | 'intermediate' | 'advanced'
  personalizedRecommendations: boolean
  aiPerformanceAnalysis: boolean
  aiStudySuggestions: boolean
  preferredLearningMethods: string[]

  // Notifications
  academicAlerts: boolean
  assessmentResults: boolean
  assignmentReminders: boolean
  aiRecommendations: boolean
  careerUpdates: boolean
  learningStreak: boolean
  notificationPreference: 'all' | 'important' | 'minimal'

  // Privacy & Data
  personalizedAiAnalysis: boolean
  useAcademicData: boolean
  showProfilePublicly: boolean
  showAchievementsPublicly: boolean

  // Accessibility
  fontSize: 'sm' | 'base' | 'lg'
  highContrast: boolean
  reduceAnimations: boolean

  // Localization
  language: 'en' | 'kn'
}

export const DEFAULT_SETTINGS: AppSettings = {
  theme: 'system',
  compactMode: false,
  language: 'en',

  aiResponseStyle: 'balanced',
  aiDifficulty: 'intermediate',
  personalizedRecommendations: true,
  aiPerformanceAnalysis: true,
  aiStudySuggestions: true,
  preferredLearningMethods: ['examples', 'practice_questions', 'step_by_step'],

  academicAlerts: true,
  assessmentResults: true,
  assignmentReminders: true,
  aiRecommendations: true,
  careerUpdates: true,
  learningStreak: true,
  notificationPreference: 'important',

  personalizedAiAnalysis: true,
  useAcademicData: true,
  showProfilePublicly: false,
  showAchievementsPublicly: true,

  fontSize: 'base',
  highContrast: false,
  reduceAnimations: false,
}

const SETTINGS_KEY = 'edu_vision_user_settings'

/**
 * Load settings from persistent storage with fallback to safe defaults.
 */
export function getSettings(): AppSettings {
  if (typeof window === 'undefined') return DEFAULT_SETTINGS
  try {
    const raw = localStorage.getItem(SETTINGS_KEY)
    if (!raw) return DEFAULT_SETTINGS
    const parsed = JSON.parse(raw)
    return { ...DEFAULT_SETTINGS, ...parsed }
  } catch {
    return DEFAULT_SETTINGS
  }
}

/**
 * Persist partial settings updates and immediately apply global effects to DOM.
 */
export function saveSettings(partial: Partial<AppSettings>): AppSettings {
  const current = getSettings()
  const updated = { ...current, ...partial }
  if (typeof window !== 'undefined') {
    try {
      localStorage.setItem(SETTINGS_KEY, JSON.stringify(updated))
    } catch {}
    applyGlobalPreferences(updated)
  }
  return updated
}

/**
 * Apply settings to the DOM (data-theme, root font size, motion classes).
 */
export function applyGlobalPreferences(settings: AppSettings): void {
  if (typeof document === 'undefined') return

  const doc = document.documentElement

  // Theme resolution
  let resolvedTheme = settings.theme
  if (resolvedTheme === 'system') {
    const prefersDark = window.matchMedia?.('(prefers-color-scheme: dark)').matches
    resolvedTheme = prefersDark ? 'dark' : 'light'
  }
  doc.setAttribute('data-theme', resolvedTheme)

  // Root font scale
  if (settings.fontSize === 'sm') {
    doc.style.fontSize = '14.5px'
  } else if (settings.fontSize === 'lg') {
    doc.style.fontSize = '17.5px'
  } else {
    doc.style.fontSize = '16px'
  }

  // Accessibility classes
  doc.classList.toggle('reduce-motion', !!settings.reduceAnimations)
  doc.classList.toggle('high-contrast', !!settings.highContrast)

  // Language & Direction
  const lang = settings.language || 'en'
  doc.setAttribute('lang', lang)
  doc.setAttribute('dir', 'ltr')
}

// System color scheme change watcher
if (typeof window !== 'undefined') {
  try {
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
      const current = getSettings()
      if (current.theme === 'system') {
        applyGlobalPreferences(current)
      }
    })
  } catch {}
}
