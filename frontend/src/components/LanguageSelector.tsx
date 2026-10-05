/**
 * src/components/LanguageSelector.tsx
 * -----------------------------------
 * Phase 54 — Accessible, Reactive Language Selector Component.
 *
 * Provides:
 * - 'compact' variant for top navigation bar (clean pill toggle)
 * - 'card' variant for Settings & Profile pages
 * - Seamless instantaneous language switching without full page reloads
 * - Full keyboard accessibility (aria-label, focus states, semantic buttons)
 */

import React from 'react'
import { useTranslation } from 'react-i18next'
import {
  changeLanguage,
  SUPPORTED_LOCALES,
  type SupportedLocale,
} from '../i18n/index.ts'

interface LanguageSelectorProps {
  variant?: 'compact' | 'card' | 'dropdown'
  style?: React.CSSProperties
}

export function LanguageSelector({ variant = 'compact', style: customStyle }: LanguageSelectorProps) {
  const { i18n, t } = useTranslation('common')
  const currentLang = (i18n.language as SupportedLocale) || 'en'

  const handleSelect = async (lang: SupportedLocale) => {
    if (lang !== currentLang) {
      await changeLanguage(lang)
    }
  }

  // ── Compact Pill Variant (Ideal for Topbar / Header) ────────────────────────
  if (variant === 'compact') {
    return (
      <div
        role="group"
        aria-label={t('selectLanguage', 'Select Language')}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          background: 'rgba(241, 245, 249, 0.9)',
          borderRadius: 10,
          border: '1.5px solid #e2e8f0',
          padding: '2px 3px',
          fontFamily: 'Inter, "Noto Sans Kannada", sans-serif',
          ...customStyle,
        }}
      >
        {(['en', 'kn'] as SupportedLocale[]).map((code) => {
          const isSelected = currentLang === code
          const locale = SUPPORTED_LOCALES[code]
          return (
            <button
              key={code}
              type="button"
              onClick={() => handleSelect(code)}
              aria-pressed={isSelected}
              aria-label={`Switch language to ${locale.name}`}
              style={{
                padding: '4px 10px',
                borderRadius: 8,
                border: 'none',
                cursor: 'pointer',
                fontSize: 12,
                fontWeight: isSelected ? 700 : 500,
                color: isSelected ? '#ffffff' : '#64748b',
                background: isSelected
                  ? 'linear-gradient(135deg, #06b6d4, #6366f1)'
                  : 'transparent',
                boxShadow: isSelected ? '0 2px 6px rgba(99, 102, 241, 0.28)' : 'none',
                transition: 'all 0.18s ease',
              }}
            >
              {code === 'en' ? 'EN' : 'ಕನ್ನಡ'}
            </button>
          )
        })}
      </div>
    )
  }

  // ── Card / Settings Variant (Ideal for Settings & Preferences) ─────────────
  return (
    <div
      role="group"
      aria-label={t('selectLanguage', 'Select Language')}
      style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: 12,
        width: '100%',
        ...customStyle,
      }}
    >
      {(['en', 'kn'] as SupportedLocale[]).map((code) => {
        const isSelected = currentLang === code
        const locale = SUPPORTED_LOCALES[code]
        return (
          <button
            key={code}
            type="button"
            onClick={() => handleSelect(code)}
            aria-pressed={isSelected}
            style={{
              padding: '16px 20px',
              borderRadius: 16,
              border: isSelected ? '2px solid #6366f1' : '1.5px solid #e2e8f0',
              background: isSelected
                ? 'linear-gradient(135deg, rgba(6, 182, 212, 0.08), rgba(99, 102, 241, 0.08))'
                : '#ffffff',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              fontFamily: 'Inter, "Noto Sans Kannada", sans-serif',
              textAlign: 'left',
              transition: 'all 0.2s ease',
              boxShadow: isSelected ? '0 4px 14px rgba(99, 102, 241, 0.15)' : 'none',
            }}
          >
            <div>
              <div
                style={{
                  fontSize: 15,
                  fontWeight: 700,
                  color: isSelected ? '#4338ca' : '#0f172a',
                }}
              >
                {locale.nativeName}
              </div>
              <div style={{ fontSize: 12.5, color: '#64748b', marginTop: 2 }}>
                {locale.name} ({code.toUpperCase()})
              </div>
            </div>
            {isSelected && (
              <div
                style={{
                  width: 24,
                  height: 24,
                  borderRadius: '50%',
                  background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                  color: '#ffffff',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: 13,
                  fontWeight: 700,
                }}
              >
                ✓
              </div>
            )}
          </button>
        )
      })}
    </div>
  )
}

export default LanguageSelector
