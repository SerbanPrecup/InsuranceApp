import { Alert, Badge, Button, Center, Group, Loader, Modal, Pagination, Stack, Table, Text, ThemeIcon, Title } from '@mantine/core'
import { IconAlertTriangle, IconInbox } from '@tabler/icons-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { errorMessage } from '../lib/errors'
import { STATUS_COLORS } from '../lib/status'
import type { PolicyStatus } from '../types'

export function PageHeader({
  title,
  subtitle,
  action,
  badge,
}: {
  title: string
  subtitle?: ReactNode
  action?: ReactNode
  /** Shown next to the title, e.g. a status. */
  badge?: ReactNode
}) {
  return (
    <Group justify="space-between" align="flex-end" mb={28} gap="md" wrap="wrap">
      <div style={{ minWidth: 0 }}>
        <Group gap="sm" wrap="wrap" align="center">
          <Title order={1} fz={{ base: 28, sm: 36 }}>
            {title}
          </Title>
          {badge}
        </Group>
        {subtitle && (
          <Text c="dimmed" mt={6}>
            {subtitle}
          </Text>
        )}
      </div>
      {action}
    </Group>
  )
}

export function StatusBadge({ status }: { status: PolicyStatus }) {
  const { t } = useTranslation()
  return (
    <Badge color={STATUS_COLORS[status]} variant="light" size="md" leftSection={<StatusDot status={status} />}>
      {t(`status.${status}`)}
    </Badge>
  )
}


function StatusDot({ status }: { status: PolicyStatus }) {
  return (
    <span
      aria-hidden
      style={{
        display: 'block',
        width: 7,
        height: 7,
        borderRadius: 7,
        background: status === 'draft' ? 'transparent' : 'currentColor',
        border: '1.5px solid currentColor',
      }}
    />
  )
}

export function EmptyState({ message, action }: { message: string; action?: ReactNode }) {
  return (
    <Center py={48}>
      <Stack align="center" gap="sm">
        <ThemeIcon size={52} radius="xl" variant="light" color="petrol">
          <IconInbox size={26} stroke={1.6} />
        </ThemeIcon>
        <Text c="dimmed" ta="center" maw={420} style={{ textWrap: 'balance' }}>
          {message}
        </Text>
        {action}
      </Stack>
    </Center>
  )
}

/** A red alert for a failed request, with an optional retry button. */
export function ErrorAlert({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { t } = useTranslation()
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
  if (isLoading)
    return (
      <Center py={48}>
        <Loader />
      </Center>
    )
  if (error) return <ErrorAlert error={error} onRetry={onRetry} />
  return <>{children}</>
}

/** Label / value pair for read-only detail views. */
export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <Text size="xs" c="dimmed" tt="uppercase" fw={600} ff="var(--app-headings)" style={{ letterSpacing: '0.08em' }}>
        {label}
      </Text>
      <Text mt={4}>
        {children || '—'}
      </Text>
    </div>
  )
}

/** Rows shown per page in the paginated lists. */
export const PAGE_SIZE = 15

/** Results count + page selector under a paginated table. */
export function PaginationFooter({
  total,
  page,
  onChange,
}: {
  total: number
  page: number
  onChange: (page: number) => void
}) {
  const { t } = useTranslation()
  return (
    <Group justify="space-between" mt="md">
      <Text size="sm" c="dimmed">
        {t('common.results', { count: total })}
      </Text>
      <Pagination total={Math.max(1, Math.ceil(total / PAGE_SIZE))} value={page} onChange={onChange} />
    </Group>
  )
}

/** Cancel / Save buttons at the bottom of a form. */
export function FormActions({ loading, onCancel }: { loading: boolean; onCancel: () => void }) {
  const { t } = useTranslation()
  return (
    <Group justify="flex-end" mt="md">
      <Button variant="default" onClick={onCancel}>
        {t('common.cancel')}
      </Button>
      <Button type="submit" loading={loading}>
        {t('common.save')}
      </Button>
    </Group>
  )
}

/** A table row that opens `to` on click or Enter. */
export function LinkRow({ to, children }: { to: string; children: ReactNode }) {
  const navigate = useNavigate()
  return (
    <Table.Tr
      style={{ cursor: 'pointer' }}
      tabIndex={0}
      onClick={() => navigate(to)}
      onKeyDown={(e) => e.key === 'Enter' && navigate(to)}
    >
      {children}
    </Table.Tr>
  )
}

/** Asks before a destructive action; the confirm button is red. */
export function ConfirmDeleteModal({
  opened,
  onClose,
  title,
  message,
  loading,
  onConfirm,
}: {
  opened: boolean
  onClose: () => void
  title: string
  message: string
  loading: boolean
  onConfirm: () => void
}) {
  const { t } = useTranslation()
  return (
    <Modal opened={opened} onClose={onClose} title={title}>
      <Text size="sm">{message}</Text>
      <Group justify="flex-end" mt="lg">
        <Button variant="default" onClick={onClose}>
          {t('common.cancel')}
        </Button>
        <Button color="red" loading={loading} onClick={onConfirm} data-autofocus>
          {t('common.delete')}
        </Button>
      </Group>
    </Modal>
  )
}
