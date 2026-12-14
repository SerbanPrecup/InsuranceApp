import type { TFunction } from 'i18next'

/** Select options for an enum, labelled with the `<prefix>.<value>` translations. */
export const enumOptions = (values: readonly string[], prefix: string, t: TFunction) =>
  values.map((value) => ({ value, label: t(`${prefix}.${value}`) }))

/** "Str. Lipscani 12". */
export const buildingAddress = (b: { street: string; number: string }) => `${b.street} ${b.number}`
