import { Button, Card, Group, Paper, Select, SimpleGrid, Table, Tabs, Text, TextInput } from '@mantine/core'
import { IconDownload, IconPlayerPlay } from '@tabler/icons-react'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { currenciesApi, reportsApi, type ReportGroup } from '../../api'
import { EmptyState, PageHeader, QueryState } from '../../components/common'
import { addDaysIso, todayIso, useFormat } from '../../lib/format'
import { BUILDING_TYPES, POLICY_STATUSES, type ReportRow } from '../../types'

const GROUPS: { value: ReportGroup; label: string }[] = [
  { value: 'country', label: 'reports.byCountry' },
  { value: 'county', label: 'reports.byCounty' },
  { value: 'city', label: 'reports.byCity' },
  { value: 'broker', label: 'reports.byBroker' },
]

interface Filters {
  from: string
  to: string
  status: string | null
  currency: string | null
  building_type: string | null
}

export function ReportsPage() {
  const { t } = useTranslation()
  const fmt = useFormat()
  const [group, setGroup] = useState<ReportGroup>('country')
  const [draft, setDraft] = useState<Filters>({
    from: addDaysIso(todayIso(), -365),
    to: addDaysIso(todayIso(), 365),
    status: null,
    currency: null,
    building_type: null,
  })
  // Filters only apply when the user presses "Generate".
  const [applied, setApplied] = useState<Filters | null>(null)

  const currencies = useQuery({ queryKey: ['currencies', 'all-for-reports'], queryFn: () => currenciesApi.list({ page: 1, pageSize: 100 }) })

  const report = useQuery({
    queryKey: ['report', group, applied],
    queryFn: () =>
      reportsApi.policies(group, {
        from: applied!.from,
        to: applied!.to,
        status: applied!.status ?? undefined,
        currency: applied!.currency ?? undefined,
        building_type: applied!.building_type ?? undefined,
      }),
    enabled: !!applied,
  })

  const rows = report.data ?? []
  const totalPolicies = rows.reduce((s, r) => s + r.policy_count, 0)
  const totalBase = rows.reduce((s, r) => s + Number(r.total_final_premium_in_base_currency), 0)

  // One bar per group: sum all currencies, in base currency.
  const chartData = Object.values(
    rows.reduce<Record<string, { name: string; total: number }>>((acc, r) => {
      const key = `${r.group_key}`
      acc[key] ??= { name: r.group_name, total: 0 }
      acc[key].total += Number(r.total_final_premium_in_base_currency)
      return acc
    }, {}),
  ).sort((a, b) => b.total - a.total)

  const set = (k: keyof Filters) => (v: string | null) => setDraft((d) => ({ ...d, [k]: v }))
  const validPeriod = !!draft.from && !!draft.to && draft.from <= draft.to

  return (
    <>
      <PageHeader title={t('reports.title')} subtitle={t('reports.subtitle')} />

      <Card withBorder mb="lg">
        <SimpleGrid cols={{ base: 1, sm: 2, lg: 5 }}>
          <TextInput type="date" label={t('common.from')} required value={draft.from} onChange={(e) => set('from')(e.currentTarget.value)} />
          <TextInput
            type="date"
            label={t('common.to')}
            required
            value={draft.to}
            onChange={(e) => set('to')(e.currentTarget.value)}
            error={draft.from && draft.to && draft.to < draft.from ? t('errors.endAfterStart') : null}
          />
          <Select
            label={t('common.status')}
            placeholder={t('common.all')}
            clearable
            data={POLICY_STATUSES.map((s) => ({ value: s, label: t(`status.${s}`) }))}
            value={draft.status}
            onChange={set('status')}
          />
          <Select
            label={t('reports.currency')}
            placeholder={t('common.all')}
            clearable
            data={(currencies.data?.items ?? []).map((c) => ({ value: c.code, label: c.code }))}
            value={draft.currency}
            onChange={set('currency')}
          />
          <Select
            label={t('reports.buildingType')}
            placeholder={t('common.all')}
            clearable
            data={BUILDING_TYPES.map((b) => ({ value: b, label: t(`buildingType.${b}`) }))}
            value={draft.building_type}
            onChange={set('building_type')}
          />
        </SimpleGrid>
        <Group justify="flex-end" mt="md">
          <Button leftSection={<IconPlayerPlay size={16} />} disabled={!validPeriod} onClick={() => setApplied({ ...draft })}>
            {t('reports.run')}
          </Button>
        </Group>
      </Card>

      <Tabs value={group} onChange={(v) => v && setGroup(v as ReportGroup)} mb="md">
        <Tabs.List>
          {GROUPS.map((g) => (
            <Tabs.Tab key={g.value} value={g.value}>
              {t(g.label)}
            </Tabs.Tab>
          ))}
        </Tabs.List>
      </Tabs>

      {!applied ? (
        <Card withBorder>
          <EmptyState message={t('reports.pickPeriod')} />
        </Card>
      ) : (
        <QueryState isLoading={report.isLoading} error={report.error} onRetry={report.refetch}>
          {rows.length === 0 ? (
            <Card withBorder>
              <EmptyState message={t('reports.empty')} />
            </Card>
          ) : (
            <>
              <SimpleGrid cols={{ base: 1, sm: 3 }} mb="lg">
                <Stat label={t('reports.summaryPolicies')} value={String(totalPolicies)} />
                <Stat label={t('reports.summaryTotal')} value={fmt.money(totalBase)} />
                <Stat label={t('reports.summaryGroups')} value={String(chartData.length)} />
              </SimpleGrid>

              <Card withBorder mb="lg">
                <Text fw={600} mb="md">
                  {t('reports.chartTitle')}
                </Text>
                <div style={{ width: '100%', height: Math.max(220, chartData.length * 36) }}>
                  <ResponsiveContainer>
                    <BarChart data={chartData} layout="vertical" margin={{ left: 24, right: 24 }}>
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" stroke="var(--mantine-color-dimmed)" tickFormatter={(v: number) => fmt.money(v)} />
                      <YAxis type="category" stroke="var(--mantine-color-dimmed)" dataKey="name" width={140} />
                      <Tooltip
                        formatter={(v) => fmt.money(Number(v))}
                        contentStyle={{
                          background: 'var(--mantine-color-body)',
                          borderColor: 'var(--mantine-color-default-border)',
                          color: 'var(--mantine-color-text)',
                        }}
                        cursor={{ fill: 'var(--mantine-color-default-hover)' }}
                      />
                      <Bar dataKey="total" name={t('reports.totalBase')} fill="var(--mantine-color-blue-6)" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card withBorder>
                <Group justify="flex-end" mb="sm">
                  <Button variant="light" leftSection={<IconDownload size={16} />} onClick={() => exportCsv(rows, group, t)}>
                    {t('reports.export')}
                  </Button>
                </Group>
                <Table.ScrollContainer minWidth={640}>
                  <Table striped verticalSpacing="sm">
                    <Table.Thead>
                      <Table.Tr>
                        <Table.Th>{t('reports.group')}</Table.Th>
                        <Table.Th>{t('reports.currency')}</Table.Th>
                        <Table.Th ta="right">{t('reports.count')}</Table.Th>
                        <Table.Th ta="right">{t('reports.total')}</Table.Th>
                        <Table.Th ta="right">{t('reports.totalBase')}</Table.Th>
                      </Table.Tr>
                    </Table.Thead>
                    <Table.Tbody>
                      {rows.map((r) => (
                        <Table.Tr key={`${r.group_key}-${r.currency}`}>
                          <Table.Td fw={500}>{r.group_name}</Table.Td>
                          <Table.Td>{r.currency}</Table.Td>
                          <Table.Td ta="right">{r.policy_count}</Table.Td>
                          <Table.Td ta="right">{fmt.money(r.total_final_premium, r.currency)}</Table.Td>
                          <Table.Td ta="right" fw={600}>
                            {fmt.money(r.total_final_premium_in_base_currency)}
                          </Table.Td>
                        </Table.Tr>
                      ))}
                    </Table.Tbody>
                  </Table>
                </Table.ScrollContainer>
              </Card>
            </>
          )}
        </QueryState>
      )}
    </>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <Paper withBorder p="md" radius="md">
      <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
        {label}
      </Text>
      <Text size="xl" fw={700} mt={4}>
        {value}
      </Text>
    </Paper>
  )
}

function exportCsv(rows: ReportRow[], group: ReportGroup, t: (k: string) => string) {
  const header = [t('reports.group'), t('reports.currency'), t('reports.count'), t('reports.total'), t('reports.totalBase')]
  const esc = (v: string | number) => `"${String(v).replace(/"/g, '""')}"`
  const lines = [
    header.map(esc).join(','),
    ...rows.map((r) =>
      [r.group_name, r.currency, r.policy_count, r.total_final_premium, r.total_final_premium_in_base_currency].map(esc).join(','),
    ),
  ]
  // BOM so Excel opens Romanian diacritics correctly.
  const blob = new Blob(['﻿' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `report-${group}-${todayIso()}.csv`
  a.click()
  URL.revokeObjectURL(url)
}
