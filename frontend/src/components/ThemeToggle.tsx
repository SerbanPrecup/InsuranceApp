import { Switch, Tooltip, useComputedColorScheme, useMantineColorScheme } from '@mantine/core'
import { IconMoonStars, IconSun } from '@tabler/icons-react'
import { useTranslation } from 'react-i18next'

/** Day / night switch. Mantine stores the choice in localStorage (`mantine-color-scheme-value`). */
export function ThemeToggle() {
  const { t } = useTranslation()
  const { setColorScheme } = useMantineColorScheme()
  const computed = useComputedColorScheme('light')
  const dark = computed === 'dark'

  return (
    <Tooltip label={dark ? t('theme.light') : t('theme.dark')} withArrow>
      <Switch
        size="md"
        color="petrol.6"
        checked={dark}
        onChange={(e) => setColorScheme(e.currentTarget.checked ? 'dark' : 'light')}
        aria-label={t('theme.toggle')}
        onLabel={<IconMoonStars size={14} stroke={2} color="var(--mantine-color-yellow-4)" />}
        offLabel={<IconSun size={14} stroke={2} color="var(--mantine-color-orange-6)" />}
      />
    </Tooltip>
  )
}
