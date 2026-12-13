import { Button, Card, Chip, Group, Pagination, Table, Text, TextInput } from '@mantine/core'
import { IconFilePlus } from '@tabler/icons-react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { policiesApi } from '../../api'
import { EmptyState, PageHeader, QueryState, StatusBadge } from '../../components/common'
import { useFormat } from '../../lib/format'
import { POLICY_STATUSES } from '../../types'

const PAGE_SIZE = 15

export function PoliciesPage() {
  const { t } = useTranslation()
  const fmt = useFormat()
  const navigate = useNavigate()
  // Filters live in the URL so they survive navigation back from a policy.
  const [params, setParams] = useSearchParams()
  const status = params.get('status') ?? ''
  const startDate = params.get('startDate') ?? ''
  const endDate = params.get('endDate') ?? ''
  const page = Number(params.get('page') ?? 1)

  const setFilter = (key: string, value: string) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setParams(next, { replace: true })
  }

  const query = useQuery({
    queryKey: ['policies', status, startDate, endDate, page],
    queryFn: () =>
      policiesApi.list({
        status: status || undefined,
        startDate: startDate || undefined,
        endDate: endDate || undefined,
        page,
        pageSize: PAGE_SIZE,
      }),
    placeholderData: keepPreviousData,
  })
  const data = query.data
  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1

  return (
    <>
      <PageHeader
        title={t('policies.title')}
        subtitle={t('policies.subtitle')}
        action={
          <Button leftSection={<IconFilePlus size={18} />} onClick={() => navigate('/broker/policies/new')}>
            {t('policies.new')}
          </Button>
        }
      />

      <Card withBorder padding="md">
        <Group justify="space-between" align="flex-end" mb="md" wrap="wrap" gap="md">
          <Chip.Group value={status} onChange={(v) => setFilter('status', v as string)}>
            <Group gap="xs" aria-label={t('policies.filterStatus')}>
              <Chip value="">{t('common.all')}</Chip>
              {POLICY_STATUSES.map((s) => (
                <Chip key={s} value={s}>
                  {t(`status.${s}`)}
                </Chip>
              ))}
            </Group>
          </Chip.Group>
          <Group gap="sm">
            <TextInput
              type="date"
              label={t('common.from')}
              value={startDate}
              onChange={(e) => setFilter('startDate', e.currentTarget.value)}
            />
            <TextInput
              type="date"
              label={t('common.to')}
              value={endDate}
              onChange={(e) => setFilter('endDate', e.currentTarget.value)}
            />
          </Group>
        </Group>

        <QueryState isLoading={query.isLoading} error={query.error} onRetry={query.refetch}>
          {data && data.items.length === 0 ? (
            <EmptyState message={t('policies.empty')} />
          ) : (
            <>
              <Table.ScrollContainer minWidth={640}>
                <Table highlightOnHover verticalSpacing="sm">
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>{t('policies.number')}</Table.Th>
                      <Table.Th>{t('common.status')}</Table.Th>
                      <Table.Th>{t('policies.period')}</Table.Th>
                      <Table.Th ta="right">{t('policies.basePremium')}</Table.Th>
                      <Table.Th ta="right">{t('policies.finalPremium')}</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {data?.items.map((p) => (
                      <Table.Tr
                        key={p.id}
                        style={{ cursor: 'pointer' }}
                        tabIndex={0}
                        onClick={() => navigate(`/broker/policies/${p.id}`)}
                        onKeyDown={(e) => e.key === 'Enter' && navigate(`/broker/policies/${p.id}`)}
                      >
                        <Table.Td ff="monospace">{p.policy_number}</Table.Td>
                        <Table.Td>
                          <StatusBadge status={p.status} />
                        </Table.Td>
                        <Table.Td>
                          {fmt.date(p.start_date)} – {fmt.date(p.end_date)}
                        </Table.Td>
                        <Table.Td ta="right" c="dimmed">
                          {fmt.money(p.base_premium)}
                        </Table.Td>
                        <Table.Td ta="right" fw={600}>
                          {fmt.money(p.final_premium)}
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
                <Pagination total={totalPages} value={page} onChange={(p) => setFilter('page', String(p))} />
              </Group>
            </>
          )}
        </QueryState>
      </Card>
    </>
  )
}
