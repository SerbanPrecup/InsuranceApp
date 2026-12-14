import { Text } from '@mantine/core'
import { useTranslation } from 'react-i18next'
import { useFormat } from '../lib/format'
import classes from './PremiumFacade.module.css'

export interface FacadeFloor {
  label: string
  /** Fraction of the base premium (0.05 = +5 %). May be negative. */
  fraction: number
}

interface Props {
  base: number
  final: number
  currency: string
  floors: FacadeFloor[]
  /** Rate to the base currency; when given and not 1, the final premium is also shown in `baseCode`. */
  rateToBase?: number
  baseCode?: string
}

/**
 * The premium drawn as a building's elevation: the base premium is the ground floor,
 * each adjustment a storey (recessed when it lowers the premium), the final premium the roof line.
 * Bars share one scale, so the drawing is an exact chart, not decoration.
 */
export function PremiumFacade({ base, final, currency, floors, rateToBase, baseCode = 'RON' }: Props) {
  const { t } = useTranslation()
  const fmt = useFormat()
  const scale = Math.max(base, final, 1)
  const width = (amount: number) => `${Math.max(1.5, (Math.abs(amount) / scale) * 100)}%`
  const totalFraction = floors.reduce((s, f) => s + f.fraction, 0)

  // Top to bottom, as a façade reads: roof, storeys (last added on top), ground floor.
  const storeys = [...floors].reverse()

  return (
    <div className={classes.facade}>
      <ol className={classes.elevation} aria-label={t('facade.label')}>
        <li className={classes.row} data-kind="roof" style={{ ['--i' as string]: floors.length + 1 }}>
          <span className={classes.label}>{t('policies.finalPremium')}</span>
          <span className={classes.track}>
            <span className={classes.bar} style={{ width: width(final) }} />
          </span>
          <span className={classes.value}>{fmt.money(final)}</span>
        </li>
        {storeys.map((f, idx) => {
          const amount = base * f.fraction
          return (
            <li
              key={f.label}
              className={classes.row}
              data-kind={amount < 0 ? 'recess' : 'storey'}
              style={{ ['--i' as string]: storeys.length - idx }}
            >
              <span className={classes.label}>
                {f.label} <span className={classes.pct}>{fmt.percent(f.fraction, true)}</span>
              </span>
              <span className={classes.track}>
                <span className={classes.bar} style={{ width: width(amount) }} />
              </span>
              <span className={classes.value}>
                {amount >= 0 ? '+' : '−'}
                {fmt.money(Math.abs(amount))}
              </span>
            </li>
          )
        })}
        <li className={classes.row} data-kind="ground" style={{ ['--i' as string]: 0 }}>
          <span className={classes.label}>{t('policies.basePremium')}</span>
          <span className={classes.track}>
            <span className={classes.bar} style={{ width: width(base) }} />
          </span>
          <span className={classes.value}>{fmt.money(base)}</span>
        </li>
      </ol>

      <Text size="sm" c="dimmed" className={classes.formula}>
        {fmt.money(base)} × (1 {totalFraction < 0 ? '−' : '+'} {fmt.percent(Math.abs(totalFraction))}) ={' '}
        {fmt.money(final, currency)}
        {rateToBase && rateToBase !== 1 ? ` · ≈ ${fmt.money(final * rateToBase, baseCode)}` : ''}
      </Text>

      <div className={classes.total}>
        <span>{t('policies.finalPremium')}</span>
        <strong>{fmt.money(final, currency)}</strong>
      </div>
    </div>
  )
}
