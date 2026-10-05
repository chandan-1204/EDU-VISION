/**
 * src/i18n/formatters.ts
 * ----------------------
 * Phase 54 — Locale-Aware Date, Time, Number & Percentage Formatting Utilities.
 *
 * Implements Intl API wrappers adhering strictly to academic accuracy:
 * - Dates and times formatted for the active locale ('en-IN' or 'kn-IN')
 * - Numerical and percentage values formatted without mutating underlying data
 */

import { SUPPORTED_LOCALES, DEFAULT_LOCALE, type SupportedLocale } from './config.ts'

function getIntlCode(locale?: string): string {
  if (locale && locale in SUPPORTED_LOCALES) {
    return SUPPORTED_LOCALES[locale as SupportedLocale].intlCode
  }
  return SUPPORTED_LOCALES[DEFAULT_LOCALE].intlCode
}

/**
 * Formats a Date object or ISO timestamp string into a localized date string.
 */
export function formatDate(
  date: Date | string | number,
  locale: string = DEFAULT_LOCALE,
  options: Intl.DateTimeFormatOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  }
): string {
  try {
    const d = typeof date === 'string' || typeof date === 'number' ? new Date(date) : date
    if (isNaN(d.getTime())) return '—'
    return new Intl.DateTimeFormat(getIntlCode(locale), options).format(d)
  } catch {
    return '—'
  }
}

/**
 * Formats a Date object or timestamp into a localized time string.
 */
export function formatTime(
  date: Date | string | number,
  locale: string = DEFAULT_LOCALE,
  options: Intl.DateTimeFormatOptions = {
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  }
): string {
  try {
    const d = typeof date === 'string' || typeof date === 'number' ? new Date(date) : date
    if (isNaN(d.getTime())) return '—'
    return new Intl.DateTimeFormat(getIntlCode(locale), options).format(d)
  } catch {
    return '—'
  }
}

/**
 * Formats a numerical value using localized grouping and decimals.
 */
export function formatNumber(
  value: number,
  locale: string = DEFAULT_LOCALE,
  options?: Intl.NumberFormatOptions
): string {
  if (typeof value !== 'number' || isNaN(value)) return '0'
  try {
    return new Intl.NumberFormat(getIntlCode(locale), options).format(value)
  } catch {
    return String(value)
  }
}

/**
 * Formats a percentage value. Academic precision is preserved:
 * e.g., 78.5% remains numerically 78.5% regardless of locale.
 */
export function formatPercentage(
  percentage: number,
  locale: string = DEFAULT_LOCALE,
  decimals: number = 1
): string {
  if (typeof percentage !== 'number' || isNaN(percentage)) return '0%'
  const fixed = percentage.toFixed(decimals).replace(/\.0+$/, '')
  return `${fixed}%`
}
