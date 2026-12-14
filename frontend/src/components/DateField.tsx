import { DatePickerInput, type DatePickerInputProps } from '@mantine/dates'
import '@mantine/dates/styles.css'
import { IconCalendar } from '@tabler/icons-react'
import 'dayjs/locale/ro'
import { useTranslation } from 'react-i18next'

const FORMATS: Record<string, string> = { ro: 'DD.MM.YYYY', en: 'DD MMM YYYY' }

type Props = Omit<DatePickerInputProps<'default'>, 'type' | 'onChange'> & {
  /** ISO date (YYYY-MM-DD), or null when cleared. */
  onChange?: (value: string | null) => void
}

/**
 * Date input that follows the app language (not the browser's), unlike a native
 * `<input type="date">`. Values stay ISO strings, as the API expects.
 */
export function DateField({ onChange, ...props }: Props) {
  const { i18n } = useTranslation()
  return (
    <DatePickerInput
      locale={i18n.language}
      valueFormat={FORMATS[i18n.language] ?? FORMATS.ro}
      leftSection={<IconCalendar size={16} stroke={1.6} />}
      leftSectionPointerEvents="none"
      onChange={(v) => onChange?.(v)}
      {...props}
    />
  )
}
