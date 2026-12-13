import { Badge, Button, Card, Group, Pagination, Table, Text, TextInput } from '@mantine/core'
import { useDebouncedValue, useDisclosure } from '@mantine/hooks'
import { IconPlus, IconSearch } from '@tabler/icons-react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { clientsApi } from '../../api'
import { EmptyState, PageHeader, QueryState } from '../../components/common'
import { ClientFormModal } from './ClientFormModal'

const PAGE_SIZE = 15

export function ClientsPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [debounced] = useDebouncedValue(search, 300)
  const [page, setPage] = useState(1)
  const [modalOpen, modal] = useDisclosure()

  const query = useQuery({
    queryKey: ['clients', debounced, page],
    queryFn: () => clientsApi.list({ search: debounced, page, pageSize: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  })

  const data = query.data
  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1

  return (
    <>
      <PageHeader
        title={t('clients.title')}
        subtitle={t('clients.subtitle')}
        action={
          <Button leftSection={<IconPlus size={18} />} onClick={modal.open}>
            {t('clients.new')}
          </Button>
        }
      />

      <Card withBorder padding="md">
        <TextInput
          leftSection={<IconSearch size={16} />}
          placeholder={t('clients.searchPlaceholder')}
          value={search}
          onChange={(e) => {
            setSearch(e.currentTarget.value)
            setPage(1)
          }}
          mb="md"
          size="md"
          aria-label={t('common.search')}
        />

        <QueryState isLoading={query.isLoading} error={query.error} onRetry={query.refetch}>
          {data && data.items.length === 0 ? (
            <EmptyState
              message={debounced ? t('clients.emptySearch') : t('clients.empty')}
              action={
                !debounced && (
                  <Button variant="light" leftSection={<IconPlus size={16} />} onClick={modal.open}>
                    {t('clients.addFirst')}
                  </Button>
                )
              }
            />
          ) : (
            <>
              <Table.ScrollContainer minWidth={640}>
                <Table highlightOnHover verticalSpacing="sm">
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>{t('clients.name')}</Table.Th>
                      <Table.Th>{t('clients.type')}</Table.Th>
                      <Table.Th>
                        {t('clients.identifier')} / {t('clients.identifierCompany')}
                      </Table.Th>
                      <Table.Th>{t('clients.email')}</Table.Th>
                      <Table.Th>{t('clients.phone')}</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {data?.items.map((c) => (
                      <Table.Tr
                        key={c.id}
                        style={{ cursor: 'pointer' }}
                        onClick={() => navigate(`/broker/clients/${c.id}`)}
                        tabIndex={0}
                        onKeyDown={(e) => e.key === 'Enter' && navigate(`/broker/clients/${c.id}`)}
                      >
                        <Table.Td fw={500}>{c.name}</Table.Td>
                        <Table.Td>
                          <Badge variant="light" color={c.client_type === 'company' ? 'violet' : 'blue'}>
                            {t(`clientType.${c.client_type}`)}
                          </Badge>
                        </Table.Td>
                        <Table.Td ff="monospace">{c.identifier}</Table.Td>
                        <Table.Td>{c.email ?? '—'}</Table.Td>
                        <Table.Td>{c.phone ?? '—'}</Table.Td>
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

      <ClientFormModal
        opened={modalOpen}
        onClose={modal.close}
        onSaved={(c) => navigate(`/broker/clients/${c.id}`)}
      />
    </>
  )
}
