import { NumberInput, type NumberInputProps } from '@mantine/core'
import { useTranslation } from 'react-i18next'

/** Percent field (10 means 10%), between -100 and 100 unless `min`/`max` say otherwise. */
export function PercentInput(props: NumberInputProps) {
  const { t } = useTranslation()
  return (
    <NumberInput
      description={t('common.percentHint')}
      required
      min={-100}
      max={100}
      decimalScale={2}
      suffix=" %"
      {...props}
    />
  )
}
