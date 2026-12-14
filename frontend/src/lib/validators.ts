import type { TFunction } from 'i18next'

/** Empty is allowed; otherwise it must look like an e-mail address. */
export const isEmail = (v: string) => !v || /^\S+@\S+\.\S+$/.test(v)

/** Form rule for a PercentInput value. */
export const percentRule =
  (t: TFunction, min = -100, rangeError = 'errors.percentRange') =>
  (v: number | '') =>
    v === '' ? t('errors.required') : v < min || v > 100 ? t(rangeError) : null
