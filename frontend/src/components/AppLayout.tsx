import { AppShell, Burger, Group, SegmentedControl, Text, UnstyledButton } from '@mantine/core'
import { useDisclosure, useMediaQuery } from '@mantine/hooks'
import {
  IconAlertTriangle,
  IconCalculator,
  IconChartBar,
  IconCoin,
  IconFilePlus,
  IconFileText,
  IconUsers,
  IconUserStar,
} from '@tabler/icons-react'
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import classes from './AppLayout.module.css'
import { LanguageSwitcher } from './LanguageSwitcher'
import { ThemeToggle } from './ThemeToggle'

type Role = 'broker' | 'admin'

const MENUS: Record<Role, { to: string; label: string; icon: typeof IconUsers }[]> = {
  broker: [
    { to: '/broker/clients', label: 'nav.clients', icon: IconUsers },
    { to: '/broker/policies', label: 'nav.policies', icon: IconFileText },
    { to: '/broker/policies/new', label: 'nav.newPolicy', icon: IconFilePlus },
  ],
  admin: [
    { to: '/admin/reports', label: 'nav.reports', icon: IconChartBar },
    { to: '/admin/brokers', label: 'nav.brokers', icon: IconUserStar },
    { to: '/admin/currencies', label: 'nav.currencies', icon: IconCoin },
    { to: '/admin/fees', label: 'nav.fees', icon: IconCalculator },
    { to: '/admin/risk-factors', label: 'nav.riskFactors', icon: IconAlertTriangle },
  ],
}

/** The mark: a block's rounded corner, drawn once and reused at every size. */
function Mark({ size = 26 }: { size?: number }) {
  return <span className={classes.mark} style={{ width: size, height: size }} aria-hidden />
}

export function AppLayout() {
  const { t } = useTranslation()
  const [opened, { toggle, close }] = useDisclosure()
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const phone = useMediaQuery('(max-width: 48em)', false, { getInitialValueInEffect: false })

  const role: Role = pathname.startsWith('/admin') ? 'admin' : 'broker'
  const menu = MENUS[role]
  // The most specific menu entry that matches the current URL is the active one.
  const activeTo = menu
    .filter((m) => pathname === m.to || pathname.startsWith(`${m.to}/`))
    .sort((a, b) => b.to.length - a.to.length)[0]?.to

  const brand = (
    <Group gap={10} wrap="nowrap">
      <Mark />
      <div>
        <Text className={classes.brandName}>{t('app.name')}</Text>
        <Text className={classes.brandTag}>{t('app.tagline')}</Text>
      </div>
    </Group>
  )

  return (
    <AppShell
      header={{ height: 60, collapsed: !phone }}
      navbar={{ width: 248, breakpoint: 'sm', collapsed: { mobile: !opened } }}
      padding={0}
      classNames={{ root: classes.root, header: classes.header, navbar: classes.rail, main: classes.main }}
    >
      <AppShell.Header>
        <Group h="100%" px="md" gap="sm" wrap="nowrap">
          <Burger
            opened={opened}
            onClick={toggle}
            size="sm"
            color="var(--app-rail-text)"
            aria-label={t('nav.menu')}
          />
          {brand}
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="md">
        <div className={classes.railBrand}>{brand}</div>

        <SegmentedControl
          aria-label={t('role.label')}
          fullWidth
          size="sm"
          classNames={{ root: classes.role, indicator: classes.roleIndicator, label: classes.roleLabel }}
          value={role}
          onChange={(r) => {
            navigate(r === 'admin' ? '/admin/reports' : '/broker/clients')
            close()
          }}
          data={[
            { value: 'broker', label: t('role.broker') },
            { value: 'admin', label: t('role.admin') },
          ]}
        />

        <nav className={classes.nav} aria-label={t(`role.${role}`)}>
          {menu.map((item) => (
            <UnstyledButton
              key={item.to}
              component={Link}
              to={item.to}
              onClick={close}
              className={classes.link}
              data-active={item.to === activeTo || undefined}
              aria-current={item.to === activeTo ? 'page' : undefined}
            >
              <item.icon size={19} stroke={1.6} />
              <span>{t(item.label)}</span>
            </UnstyledButton>
          ))}
        </nav>

        <Group className={classes.railFoot} justify="space-between" wrap="nowrap">
          <ThemeToggle />
          <LanguageSwitcher />
        </Group>
      </AppShell.Navbar>

      <AppShell.Main>
        <div className={classes.sheet}>
          <div className={classes.content}>
            <Outlet />
          </div>
        </div>
      </AppShell.Main>
    </AppShell>
  )
}
