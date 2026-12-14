import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'

const LOCALES: Record<string, string> = { ro: 'ro-RO', en: 'en-GB' }

/** Separators for NumberInput, matching the Intl output of each language. */
const SEPARATORS: Record<string, { decimalSeparator: string; thousandSeparator: string }> = {
  ro: { decimalSeparator: ',', thousandSeparator: '.' },
  en: { decimalSeparator: '.', thousandSeparator: ',' },
}

const isBlank = (v: unknown): v is null | undefined | '' => v === null || v === undefined || v === ''

/** Plain dates ("2026-01-31") must not be shifted by the time zone. */
const parseDate = (iso: string) => (iso.length === 10 ? new Date(`${iso}T00:00:00`) : new Date(iso))

function buildFormat(language: string) {
  const locale = LOCALES[language] ?? 'ro-RO'
  const moneyFmt = new Intl.NumberFormat(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  const compactFmt = new Intl.NumberFormat(locale, { notation: 'compact', maximumFractionDigits: 1 })
  const percentFmt = new Intl.NumberFormat(locale, { style: 'percent', maximumFractionDigits: 2 })
  const signedPercentFmt = new Intl.NumberFormat(locale, {
    style: 'percent',
    maximumFractionDigits: 2,
    signDisplay: 'exceptZero',
  })
  const dateFmt = new Intl.DateTimeFormat(locale, { day: '2-digit', month: 'short', year: 'numeric' })
  const dateTimeFmt = new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' })

  const money = (value: string | number | null | undefined, currency?: string) => {
    if (isBlank(value)) return '—'
    const formatted = moneyFmt.format(Number(value))
    return currency ? `${formatted} ${currency}` : formatted
  }

  /** Short form for chart axes: 1.2 mil., 319 K. */
  const compact = (value: number) => compactFmt.format(value)

  /** API percentages are fractions (0.1 = 10%). */
  const percent = (fraction: string | number | null | undefined, signed = false) =>
    isBlank(fraction) ? '—' : (signed ? signedPercentFmt : percentFmt).format(Number(fraction))

  const date = (iso: string | null | undefined) => (iso ? dateFmt.format(parseDate(iso)) : '—')

  /** "01 ian. 2026 – 31 dec. 2026"; an open end shows as "…". */
  const period = (from: string | null | undefined, to: string | null | undefined) =>
    `${from ? date(from) : '…'} – ${to ? date(to) : '…'}`

  const dateTime = (iso: string | null | undefined) => (iso ? dateTimeFmt.format(new Date(iso)) : '—')

  return { money, compact, percent, date, period, dateTime, separators: SEPARATORS[language] ?? SEPARATORS.ro }
}

/** Locale-aware formatters that follow the language chosen with the flag buttons. */
export function useFormat() {
  const { i18n } = useTranslation()
  return useMemo(() => buildFormat(i18n.language), [i18n.language])
}

/** Fraction from the API → percent number for an input (0.1 → 10). */
export const toPercentInput = (fraction: string | number | null | undefined): number | '' =>
  isBlank(fraction) ? '' : Math.round(Number(fraction) * 10000) / 100

/** Percent number from an input → fraction string for the API (10 → "0.1"). */
export const fromPercentInput = (percent: number | string): string => String(Number(percent) / 100)

/** Local date as YYYY-MM-DD. */
const toIso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

export const todayIso = () => toIso(new Date())

export const addDaysIso = (iso: string, days: number) => {
  const d = parseDate(iso)
  d.setDate(d.getDate() + days)
  return toIso(d)
}
