import { AppShell, Burger, Group, NavLink, SegmentedControl, Text, ThemeIcon } from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import {
  IconBuildingBank,
  IconCalculator,
  IconChartBar,
  IconCoin,
  IconFileText,
  IconFilePlus,
  IconShieldCheck,
  IconUsers,
  IconUserStar,
  IconAlertTriangle,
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

export function AppLayout() {
  const { t } = useTranslation()
  const [opened, { toggle, close }] = useDisclosure()
  const { pathname } = useLocation()
  const navigate = useNavigate()

  const role: Role = pathname.startsWith('/admin') ? 'admin' : 'broker'
  const menu = MENUS[role]
  // The most specific menu entry that matches the current URL is the active one.
  const activeTo = menu
    .filter((m) => pathname === m.to || pathname.startsWith(`${m.to}/`))
    .sort((a, b) => b.to.length - a.to.length)[0]?.to

  return (
    <AppShell
      header={{ height: 64 }}
      navbar={{ width: 240, breakpoint: 'sm', collapsed: { mobile: !opened } }}
      padding="lg"
    >
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
          <Group gap="sm" wrap="nowrap">
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" />
            <ThemeIcon size={36} radius="md" variant="filled">
              <IconShieldCheck size={22} />
            </ThemeIcon>
            <div>
              <Text fw={700} lh={1.1}>
                {t('app.name')}
              </Text>
              <Text size="xs" c="dimmed" visibleFrom="xs">
                {t('app.tagline')}
              </Text>
            </div>
          </Group>

          <Group gap="md" wrap="nowrap">
            <SegmentedControl
              aria-label={t('role.label')}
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
            <ThemeToggle />
            <LanguageSwitcher />
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="sm">
        <Text size="xs" c="dimmed" fw={700} tt="uppercase" px="sm" mb="xs">
          {t(`role.${role}`)}
        </Text>
        {menu.map((item) => (
          <NavLink
            key={item.to}
            component={Link}
            to={item.to}
            label={t(item.label)}
            leftSection={<item.icon size={20} stroke={1.6} />}
            active={item.to === activeTo}
            onClick={close}
            variant="filled"
            style={{ borderRadius: 8 }}
          />
        ))}
        <Group mt="auto" px="sm" gap={6} c="dimmed">
          <IconBuildingBank size={14} />
          <Text size="xs">API v1</Text>
        </Group>
      </AppShell.Navbar>

      <AppShell.Main className={classes.main}>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  )
}
