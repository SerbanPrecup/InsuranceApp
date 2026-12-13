import { Button, Card, Drawer, Group, Pagination, Switch, Table, Text, Tooltip } from '@mantine/core'
import { IconEdit, IconPlus } from '@tabler/icons-react'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import type { AdminResource } from '../../api'
import { EmptyState, PageHeader, QueryState } from '../../components/common'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'

const PAGE_SIZE = 15

export interface Column<T> {
  header: string
  render: (row: T) => ReactNode
  align?: 'left' | 'right'
}

/**
 * Shared layout for admin metadata (brokers, currencies, fees, risk factors):
 * a table with an Active switch per row, plus a side drawer with the create / edit form.
 */
export function CrudPage<T extends { id: number }>({
  ns,
  queryKey,
  api,
  columns,
  isActive,
  renderForm,
}: {
  /** i18n namespace: uses `${ns}.title`, `.subtitle`, `.new`, `.edit`, `.empty`. */
  ns: string
  queryKey: string
  api: AdminResource<T>
  columns: Column<T>[]
  isActive: (row: T) => boolean
  renderForm: (row: T | null, done: () => void) => ReactNode
}) {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const handleError = useApiErrorHandler()
  const [page, setPage] = useState(1)
  // undefined = drawer closed, null = create, row = edit
  const [editing, setEditing] = useState<T | null | undefined>(undefined)

  const query = useQuery({
    queryKey: [queryKey, page],
    queryFn: () => api.list({ page, pageSize: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })

  const toggle = useMutation({
    mutationFn: (row: T) => (isActive(row) ? api.deactivate(row.id) : api.activate(row.id)),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [queryKey] })
      notifySuccess(t('common.saved'))
    },
    onError: (e) => handleError(e),
  })

  const done = () => {
    qc.invalidateQueries({ queryKey: [queryKey] })
    setEditing(undefined)
  }

  const data = query.data
  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1

  return (
    <>
      <PageHeader
        title={t(`${ns}.title`)}
        subtitle={t(`${ns}.subtitle`)}
        action={
          <Button leftSection={<IconPlus size={18} />} onClick={() => setEditing(null)}>
            {t(`${ns}.new`)}
          </Button>
        }
      />
      <Card withBorder>
        <QueryState isLoading={query.isLoading} error={query.error} onRetry={query.refetch}>
          {data && data.items.length === 0 ? (
            <EmptyState
              message={t(`${ns}.empty`)}
              action={
                <Button variant="light" leftSection={<IconPlus size={16} />} onClick={() => setEditing(null)}>
                  {t(`${ns}.new`)}
                </Button>
              }
            />
          ) : (
            <>
              <Table.ScrollContainer minWidth={640}>
                <Table verticalSpacing="sm" highlightOnHover>
                  <Table.Thead>
                    <Table.Tr>
                      {columns.map((c) => (
                        <Table.Th key={c.header} ta={c.align}>
                          {c.header}
                        </Table.Th>
                      ))}
                      <Table.Th>{t('common.status')}</Table.Th>
                      <Table.Th />
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {data?.items.map((row) => (
                      <Table.Tr key={row.id} style={{ opacity: isActive(row) ? 1 : 0.6 }}>
                        {columns.map((c) => (
                          <Table.Td key={c.header} ta={c.align}>
                            {c.render(row)}
                          </Table.Td>
                        ))}
                        <Table.Td>
                          <Tooltip label={isActive(row) ? t('common.deactivate') : t('common.activate')} withArrow>
                            <Switch
                              checked={isActive(row)}
                              label={isActive(row) ? t('common.active') : t('common.inactive')}
                              disabled={toggle.isPending && toggle.variables?.id === row.id}
                              onChange={() => toggle.mutate(row)}
                              color="green"
                            />
                          </Tooltip>
                        </Table.Td>
                        <Table.Td ta="right">
                          <Button size="xs" variant="subtle" leftSection={<IconEdit size={14} />} onClick={() => setEditing(row)}>
                            {t('common.edit')}
                          </Button>
                        </Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </Table.ScrollContainer>
              <Group justify="space-between" mt="md">
                <Text size="sm" c="dimmed">
                  {t('common.results', { count: data?.total ?? 0 })}
                </Text>
                <Pagination total={totalPages} value={page} onChange={setPage} />
              </Group>
            </>
          )}
        </QueryState>
      </Card>

      <Drawer
        opened={editing !== undefined}
        onClose={() => setEditing(undefined)}
        position="right"
        size="md"
        title={<Text fw={600}>{editing ? t(`${ns}.edit`) : t(`${ns}.new`)}</Text>}
      >
        {editing !== undefined && <div key={editing?.id ?? 'new'}>{renderForm(editing, done)}</div>}
      </Drawer>
    </>
  )
}

/** Save / Cancel buttons at the bottom of a drawer form. */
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
