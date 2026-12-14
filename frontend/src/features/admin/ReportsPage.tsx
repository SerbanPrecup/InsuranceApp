import { Box, Button, Card, Group, Select, SimpleGrid, Table, Tabs, Text } from '@mantine/core'
import { useDebouncedValue, useMediaQuery } from '@mantine/hooks'
import { IconDownload, IconInfoCircle } from '@tabler/icons-react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import type { TFunction } from 'i18next'
import { useTranslation } from 'react-i18next'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { currenciesApi, reportsApi, type ReportGroup } from '../../api'
import { EmptyState, PageHeader, QueryState } from '../../components/common'
import { DateField } from '../../components/DateField'
import classes from './ReportsPage.module.css'
import { addDaysIso, todayIso, useFormat } from '../../lib/format'
import { BUILDING_TYPES, POLICY_STATUSES, type ReportRow } from '../../types'

const GROUPS: { value: ReportGroup; label: string; column: string }[] = [
  { value: 'country', label: 'reports.byCountry', column: 'reports.colCountry' },
  { value: 'county', label: 'reports.byCounty', column: 'reports.colCounty' },
  { value: 'city', label: 'reports.byCity', column: 'reports.colCity' },
  { value: 'broker', label: 'reports.byBroker', column: 'reports.colBroker' },
]

interface Filters {
  from: string
  to: string
  status: string | null
  currency: string | null
  building_type: string | null
}

export function ReportsPage() {
  const { t, i18n } = useTranslation()
  const fmt = useFormat()
  const [group, setGroup] = useState<ReportGroup>('country')
  const [filters, setFilters] = useState<Filters>({
    from: addDaysIso(todayIso(), -365),
    to: addDaysIso(todayIso(), 365),
    status: null,
    currency: null,
    building_type: null,
  })
  const narrow = useMediaQuery('(max-width: 48em)')

  const currencies = useQuery({ queryKey: ['currencies', 'all-for-reports'], queryFn: () => currenciesApi.list({ page: 1, pageSize: 100 }) })
  // The base currency is the one with rate 1 (RON in this app).
  const base = currencies.data?.items.find((c) => Number(c.exchange_rate_to_base) === 1)?.code ?? 'RON'

  // Filters apply as they change (like the Policies page); the debounce avoids a request per click.
  const validPeriod = !!filters.from && !!filters.to && filters.from <= filters.to
  const [applied] = useDebouncedValue(filters, 250)
  const report = useQuery({
    queryKey: ['report', group, applied],
    queryFn: () =>
      reportsApi.policies(group, {
        from: applied.from,
        to: applied.to,
        status: applied.status ?? undefined,
        currency: applied.currency ?? undefined,
        buildingType: applied.building_type ?? undefined,
      }),
    enabled: !!applied.from && !!applied.to && applied.from <= applied.to,
    placeholderData: keepPreviousData,
  })
  const groupColumn = t(GROUPS.find((g) => g.value === group)!.column)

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

  const set = (k: keyof Filters) => (v: string | null) => setFilters((d) => ({ ...d, [k]: v }))

  return (
    <>
      <PageHeader title={t('reports.title')} subtitle={t('reports.subtitle')} />

      <Card withBorder mb="lg">
        <SimpleGrid cols={{ base: 1, sm: 2, lg: 5 }}>
          <DateField
            label={t('common.from')}
            required
            value={filters.from || null}
            onChange={(v) => set('from')(v ?? '')}
            error={!filters.from ? t('errors.required') : null}
          />
          <DateField
            label={t('common.to')}
            required
            value={filters.to || null}
            onChange={(v) => set('to')(v ?? '')}
            error={!filters.to ? t('errors.required') : filters.to < filters.from ? t('errors.endAfterStart') : null}
          />
          <Select
            label={t('common.status')}
            placeholder={t('common.all')}
            clearable
            data={POLICY_STATUSES.map((s) => ({ value: s, label: t(`status.${s}`) }))}
            value={filters.status}
            onChange={set('status')}
          />
          <Select
            label={t('reports.currency')}
            placeholder={t('common.all')}
            clearable
            data={(currencies.data?.items ?? []).map((c) => ({ value: c.code, label: c.code }))}
            value={filters.currency}
            onChange={set('currency')}
          />
          <Select
            label={t('reports.buildingType')}
            placeholder={t('common.all')}
            clearable
            data={BUILDING_TYPES.map((b) => ({ value: b, label: t(`buildingType.${b}`) }))}
            value={filters.building_type}
            onChange={set('building_type')}
          />
        </SimpleGrid>
        <Group gap={6} mt="md" wrap="nowrap" align="flex-start" c="dimmed">
          <IconInfoCircle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
          <Text size="sm">{t('reports.rules', { base })}</Text>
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

      {!validPeriod ? (
        <Card withBorder>
          <EmptyState message={t('reports.pickPeriod')} />
        </Card>
      ) : (
        <QueryState isLoading={report.isLoading} error={report.error} onRetry={report.refetch}>
          <Box
            aria-busy={report.isFetching}
            style={{ opacity: report.isPlaceholderData ? 0.6 : 1, transition: 'opacity 150ms ease-out' }}
          >
            {rows.length === 0 ? (
              <Card withBorder>
                <EmptyState message={t('reports.empty')} />
              </Card>
            ) : (
              <>
                <Card mb="lg" p={0} className={classes.band}>
                  <div className={classes.bay} data-lead>
                    <span>{t('reports.summaryTotal', { base })}</span>
                    <strong>{fmt.money(totalBase, base)}</strong>
                  </div>
                  <div className={classes.bay}>
                    <span>{t('reports.summaryPolicies')}</span>
                    <strong>{totalPolicies}</strong>
                  </div>
                  <div className={classes.bay}>
                    <span>{t('reports.summaryAverage', { base })}</span>
                    <strong>{fmt.money(totalPolicies ? totalBase / totalPolicies : 0, base)}</strong>
                  </div>
                </Card>

                <Card withBorder mb="lg">
                  <Text fw={600} mb="md">
                    {t('reports.chartTitle', { base })}
                  </Text>
                  <div style={{ width: '100%', height: Math.max(220, chartData.length * 36) }}>
                    <ResponsiveContainer>
                      <BarChart data={chartData} layout="vertical" margin={{ left: narrow ? 0 : 24, right: narrow ? 8 : 24 }}>
                        <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="var(--mantine-color-default-border)" />
                        <XAxis
                          type="number"
                          stroke="var(--mantine-color-dimmed)"
                          tickFormatter={(v: number) => fmt.compact(v)}
                        />
                        <YAxis type="category" stroke="var(--mantine-color-dimmed)" dataKey="name" width={narrow ? 96 : 180} />
                        <Tooltip
                          formatter={(v) => fmt.money(Number(v), base)}
                          contentStyle={{
                            background: 'var(--mantine-color-body)',
                            borderColor: 'var(--mantine-color-default-border)',
                            color: 'var(--mantine-color-text)',
                          }}
                          cursor={{ fill: 'var(--mantine-color-default-hover)' }}
                        />
                        <Bar dataKey="total" name={t('reports.totalBase', { base })} fill="var(--mantine-primary-color-filled)" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <Card withBorder>
                  <Group justify="flex-end" mb="sm">
                    <Button variant="light" leftSection={<IconDownload size={16} />} onClick={() => exportCsv(rows, { group, groupColumn, base, from: applied.from, to: applied.to, lang: i18n.language }, t)}>
                      {t('reports.export')}
                    </Button>
                  </Group>
                  <Table.ScrollContainer minWidth={640}>
                    <Table striped verticalSpacing="sm" style={{ fontVariantNumeric: 'tabular-nums' }}>
                      <Table.Thead>
                        <Table.Tr>
                          <Table.Th>{groupColumn}</Table.Th>
                          <Table.Th>{t('reports.currency')}</Table.Th>
                          <Table.Th ta="right">{t('reports.count')}</Table.Th>
                          <Table.Th ta="right">{t('reports.total')}</Table.Th>
                          <Table.Th ta="right">{t('reports.totalBase', { base })}</Table.Th>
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
                              {fmt.money(r.total_final_premium_in_base_currency, base)}
                            </Table.Td>
                          </Table.Tr>
                        ))}
                      </Table.Tbody>
                    </Table>
                  </Table.ScrollContainer>
                </Card>
              </>
            )}
          </Box>
        </QueryState>
      )}
    </>
  )
}


interface CsvMeta {
  group: ReportGroup
  groupColumn: string
  base: string
  from: string
  to: string
  lang: string
}

function exportCsv(rows: ReportRow[], meta: CsvMeta, t: TFunction) {
  // Romanian Excel expects ";" between columns and "," as the decimal mark.
  const ro = meta.lang === 'ro'
  const sep = ro ? ';' : ','
  const num = (v: string | number) => {
    const fixed = Number(v).toFixed(2)
    return ro ? fixed.replace('.', ',') : fixed
  }
  const esc = (v: string | number) => `"${String(v).replace(/"/g, '""')}"`
  const header = [meta.groupColumn, t('reports.currency'), t('reports.count'), t('reports.total'), t('reports.totalBase', { base: meta.base })]
  const lines = [
    header.map(esc).join(sep),
    ...rows.map((r) =>
      [esc(r.group_name), esc(r.currency), r.policy_count, num(r.total_final_premium), num(r.total_final_premium_in_base_currency)].join(sep),
    ),
  ]
  // BOM so Excel opens Romanian diacritics correctly.
  const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${t('reports.fileName')}-${meta.group}-${meta.from}_${meta.to}.csv`
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 0)
}
