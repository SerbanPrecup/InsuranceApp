import { useTranslation } from 'react-i18next'

const LOCALES: Record<string, string> = { ro: 'ro-RO', en: 'en-GB' }

/** Locale-aware formatters that follow the language chosen with the flag buttons. */
export function useFormat() {
  const { i18n } = useTranslation()
  const locale = LOCALES[i18n.language] ?? 'ro-RO'

  const money = (value: string | number | null | undefined, currency?: string) => {
    if (value === null || value === undefined || value === '') return '—'
    const n = Number(value)
    const formatted = new Intl.NumberFormat(locale, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(n)
    return currency ? `${formatted} ${currency}` : formatted
  }

  /** Short form for chart axes: 1.2 mil., 319 K. */
  const compact = (value: number) => new Intl.NumberFormat(locale, { notation: 'compact', maximumFractionDigits: 1 }).format(value)

  /** API percentages are fractions (0.1 = 10%). */
  const percent = (fraction: string | number | null | undefined, signed = false) => {
    if (fraction === null || fraction === undefined || fraction === '') return '—'
    return new Intl.NumberFormat(locale, {
      style: 'percent',
      maximumFractionDigits: 2,
      signDisplay: signed ? 'exceptZero' : 'auto',
    }).format(Number(fraction))
  }

  const date = (iso: string | null | undefined) => {
    if (!iso) return '—'
    // Plain dates ("2026-01-31") must not be shifted by the time zone.
    const d = iso.length === 10 ? new Date(`${iso}T00:00:00`) : new Date(iso)
    return new Intl.DateTimeFormat(locale, { day: '2-digit', month: 'short', year: 'numeric' }).format(d)
  }

  const dateTime = (iso: string | null | undefined) => {
    if (!iso) return '—'
    return new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso))
  }

  return { money, compact, percent, date, dateTime }
}

/** Fraction from the API → percent number for an input (0.1 → 10). */
export const toPercentInput = (fraction: string | number | null | undefined): number | '' =>
  fraction === null || fraction === undefined || fraction === '' ? '' : Math.round(Number(fraction) * 10000) / 100

/** Percent number from an input → fraction string for the API (10 → "0.1"). */
export const fromPercentInput = (percent: number | string): string => String(Number(percent) / 100)

/** Local date as YYYY-MM-DD. */
const toIso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

export const todayIso = () => toIso(new Date())

export const addDaysIso = (iso: string, days: number) => {
  const d = new Date(`${iso}T00:00:00`)
  d.setDate(d.getDate() + days)
  return toIso(d)
}
