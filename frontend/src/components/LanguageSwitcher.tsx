import { Group, Tooltip, UnstyledButton } from '@mantine/core'
import { useTranslation } from 'react-i18next'
import { LANGS, type Lang } from '../i18n'
import classes from './LanguageSwitcher.module.css'

// Flags are inline SVG: Windows does not render flag emoji.
function FlagRO() {
  return (
    <svg viewBox="0 0 3 2" width="28" height="19" aria-hidden>
      <rect width="1" height="2" x="0" fill="#002B7F" />
      <rect width="1" height="2" x="1" fill="#FCD116" />
      <rect width="1" height="2" x="2" fill="#CE1126" />
    </svg>
  )
}

function FlagGB() {
  return (
    <svg viewBox="0 0 60 30" width="28" height="19" aria-hidden>
      <clipPath id="gb-t">
        <path d="M30,15 h30 v15 z v15 h-30 z h-30 v-15 z v-15 h30 z" />
      </clipPath>
      <path d="M0,0 v30 h60 v-30 z" fill="#012169" />
      <path d="M0,0 L60,30 M60,0 L0,30" stroke="#fff" strokeWidth="6" />
      <path d="M0,0 L60,30 M60,0 L0,30" clipPath="url(#gb-t)" stroke="#C8102E" strokeWidth="4" />
      <path d="M30,0 v30 M0,15 h60" stroke="#fff" strokeWidth="10" />
      <path d="M30,0 v30 M0,15 h60" stroke="#C8102E" strokeWidth="6" />
    </svg>
  )
}

const FLAGS: Record<Lang, () => React.JSX.Element> = { ro: FlagRO, en: FlagGB }

export function LanguageSwitcher() {
  const { t, i18n } = useTranslation()

  return (
    <Group gap={6} role="group" aria-label="Language">
      {LANGS.map((lang) => {
        const Flag = FLAGS[lang]
        const active = i18n.language === lang
        return (
          <Tooltip key={lang} label={t(`lang.${lang}`)} withArrow>
            <UnstyledButton
              className={classes.flag}
              data-active={active || undefined}
              aria-pressed={active}
              aria-label={t(`lang.${lang}`)}
              onClick={() => i18n.changeLanguage(lang)}
            >
              <Flag />
            </UnstyledButton>
          </Tooltip>
        )
      })}
    </Group>
  )
}
