import { Alert, Badge, Button, Center, Group, Loader, Stack, Text, ThemeIcon, Title } from '@mantine/core'
import { IconAlertTriangle, IconInbox } from '@tabler/icons-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { errorMessage } from '../lib/errors'
import type { PolicyStatus } from '../types'

export function PageHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return (
    <Group justify="space-between" align="flex-end" mb="lg" wrap="wrap">
      <div>
        <Title order={2}>{title}</Title>
        {subtitle && (
          <Text c="dimmed" size="sm" mt={4}>
            {subtitle}
          </Text>
        )}
      </div>
      {action}
    </Group>
  )
}

const STATUS_COLORS: Record<PolicyStatus, string> = {
  draft: 'gray',
  active: 'green',
  cancelled: 'red',
  expired: 'orange',
}

export function StatusBadge({ status }: { status: PolicyStatus }) {
  const { t } = useTranslation()
  return (
    <Badge color={STATUS_COLORS[status]} variant="light" size="md">
      {t(`status.${status}`)}
    </Badge>
  )
}

export function ActiveBadge({ active }: { active: boolean }) {
  const { t } = useTranslation()
  return (
    <Badge color={active ? 'green' : 'gray'} variant="light">
      {active ? t('common.active') : t('common.inactive')}
    </Badge>
  )
}

export function EmptyState({ message, action }: { message: string; action?: ReactNode }) {
  return (
    <Center py={48}>
      <Stack align="center" gap="sm">
        <ThemeIcon size={56} radius="xl" variant="light" color="gray">
          <IconInbox size={30} />
        </ThemeIcon>
        <Text c="dimmed">{message}</Text>
        {action}
      </Stack>
    </Center>
  )
}

/** Renders loading / error states for a query, then the children. */
export function QueryState({
  isLoading,
  error,
  onRetry,
  children,
}: {
  isLoading: boolean
  error: unknown
  onRetry?: () => void
  children: ReactNode
}) {
  const { t } = useTranslation()
  if (isLoading)
    return (
      <Center py={48}>
        <Loader />
      </Center>
    )
  if (error)
    return (
      <Alert color="red" icon={<IconAlertTriangle />} title={t('errors.title')}>
        <Stack gap="xs" align="flex-start">
          <Text size="sm">{errorMessage(error, t)}</Text>
          {onRetry && (
            <Button size="xs" variant="light" color="red" onClick={onRetry}>
              {t('common.retry')}
            </Button>
          )}
        </Stack>
      </Alert>
    )
  return <>{children}</>
}

/** Label / value pair for read-only detail views. */
export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
        {label}
      </Text>
      <Text size="sm" mt={2}>
        {children || '—'}
      </Text>
    </div>
  )
}
