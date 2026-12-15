import { ActionIcon, Anchor, Badge, Breadcrumbs, Button, Card, Group, SimpleGrid, Table, Tabs, Text } from '@mantine/core'
import { IconBuildingSkyscraper, IconEdit, IconFilePlus, IconPlus, IconTrash } from '@tabler/icons-react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { buildingsApi, clientsApi } from '../../api'
import { ConfirmDeleteModal, EmptyState, Field, LinkRow, PageHeader, QueryState, StatusBadge } from '../../components/common'
import { useFormat } from '../../lib/format'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import type { Building } from '../../types'
import { BuildingFormModal } from './BuildingFormModal'
import { ClientFormModal } from './ClientFormModal'
import { buildingAddress } from '../../lib/options'

export function ClientDetailPage() {
  const { t } = useTranslation()
  const fmt = useFormat()
  const navigate = useNavigate()
  const id = Number(useParams().id)

  const [editClient, setEditClient] = useState(false)
  // undefined = closed, null = new building, Building = edit
  const [buildingModal, setBuildingModal] = useState<Building | null | undefined>(undefined)
  const [deleteClientOpen, setDeleteClientOpen] = useState(false)
  const [buildingToDelete, setBuildingToDelete] = useState<Building | null>(null)

  const query = useQuery({ queryKey: ['client', id], queryFn: () => clientsApi.get(id) })
  const client = query.data
  const company = client?.client_type === 'company'
  // Clients and buildings with policies are kept: the API refuses to delete them.
  const insuredBuildingIds = new Set(client?.policies.map((p) => p.building_id))

  const qc = useQueryClient()
  const handleError = useApiErrorHandler()
  const deleteClient = useMutation({
    mutationFn: () => clientsApi.remove(id),
    onSuccess: () => {
      qc.removeQueries({ queryKey: ['client', id] })
      qc.invalidateQueries({ queryKey: ['clients'] })
      notifySuccess(t('clients.deleted'))
      navigate('/broker/clients')
    },
    onError: (e) => handleError(e),
  })
  const deleteBuilding = useMutation({
    mutationFn: (buildingId: number) => buildingsApi.remove(buildingId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['client', id] })
      notifySuccess(t('buildings.deleted'))
      setBuildingToDelete(null)
    },
    onError: (e) => handleError(e),
  })

  const newPolicy = (buildingId?: number) =>
    navigate(`/broker/policies/new?clientId=${id}${buildingId ? `&buildingId=${buildingId}` : ''}`)

  return (
    <>
      <Breadcrumbs mb="sm">
        <Anchor component={Link} to="/broker/clients" size="sm">
          {t('nav.clients')}
        </Anchor>
        <Text size="sm">{client?.name ?? '…'}</Text>
      </Breadcrumbs>

      <QueryState isLoading={query.isLoading} error={query.error} onRetry={query.refetch}>
        {client && (
          <>
            <PageHeader
              title={client.name}
              subtitle={t(`clientType.${client.client_type}`)}
              action={
                <Group>
                  {client.policies.length === 0 && (
                    <Button
                      variant="subtle"
                      color="red"
                      leftSection={<IconTrash size={18} />}
                      onClick={() => setDeleteClientOpen(true)}
                    >
                      {t('clients.delete')}
                    </Button>
                  )}
                  <Button variant="default" leftSection={<IconEdit size={18} />} onClick={() => setEditClient(true)}>
                    {t('common.edit')}
                  </Button>
                  <Button leftSection={<IconFilePlus size={18} />} onClick={() => newPolicy()}>
                    {t('policies.new')}
                  </Button>
                </Group>
              }
            />

            <Tabs defaultValue="info" keepMounted={false}>
              <Tabs.List mb="md">
                <Tabs.Tab value="info">{t('clients.tabInfo')}</Tabs.Tab>
                <Tabs.Tab value="buildings">{t('clients.tabBuildings', { count: client.buildings.length })}</Tabs.Tab>
                <Tabs.Tab value="policies">{t('clients.tabPolicies', { count: client.policies.length })}</Tabs.Tab>
              </Tabs.List>

              <Tabs.Panel value="info">
                <Card>
                  <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }} spacing="lg">
                    <Field label={company ? t('clients.identifierCompany') : t('clients.identifier')}>
                      {client.identifier}
                    </Field>
                    <Field label={t('clients.email')}>{client.email}</Field>
                    <Field label={t('clients.phone')}>{client.phone}</Field>
                    <Field label={t('clients.address')}>{client.address}</Field>
                  </SimpleGrid>
                </Card>
              </Tabs.Panel>

              <Tabs.Panel value="buildings">
                <Card>
                  <Group justify="flex-end" mb="sm">
                    <Button
                      variant="light"
                      leftSection={<IconPlus size={16} />}
                      onClick={() => setBuildingModal(null)}
                    >
                      {t('buildings.new')}
                    </Button>
                  </Group>
                  {client.buildings.length === 0 ? (
                    <EmptyState message={t('buildings.empty')} />
                  ) : (
                    <Table.ScrollContainer minWidth={700}>
                      <Table verticalSpacing="sm">
                        <Table.Thead>
                          <Table.Tr>
                            <Table.Th>{t('buildings.address')}</Table.Th>
                            <Table.Th>{t('buildings.type')}</Table.Th>
                            <Table.Th>{t('buildings.risk')}</Table.Th>
                            <Table.Th ta="right">{t('buildings.insuredValue')}</Table.Th>
                            <Table.Th />
                          </Table.Tr>
                        </Table.Thead>
                        <Table.Tbody>
                          {client.buildings.map((b) => (
                            <Table.Tr key={b.id}>
                              <Table.Td>
                                <Group gap="xs" wrap="nowrap">
                                  <IconBuildingSkyscraper size={18} color="var(--mantine-color-dimmed)" />
                                  {buildingAddress(b)}
                                </Group>
                              </Table.Td>
                              <Table.Td>{t(`buildingType.${b.building_type}`)}</Table.Td>
                              <Table.Td>
                                {b.risk_indicator ? (
                                  <Badge color="orange" variant="light">
                                    {t(`riskIndicator.${b.risk_indicator}`)}
                                  </Badge>
                                ) : (
                                  '—'
                                )}
                              </Table.Td>
                              <Table.Td ta="right">{fmt.money(b.insured_value)}</Table.Td>
                              <Table.Td>
                                <Group gap="xs" justify="flex-end" wrap="nowrap">
                                  <Button size="xs" variant="subtle" onClick={() => setBuildingModal(b)}>
                                    {t('common.edit')}
                                  </Button>
                                  <Button size="xs" variant="light" onClick={() => newPolicy(b.id)}>
                                    {t('policies.new')}
                                  </Button>
                                  {!insuredBuildingIds.has(b.id) && (
                                    <ActionIcon
                                      variant="subtle"
                                      color="red"
                                      aria-label={t('buildings.delete')}
                                      title={t('buildings.delete')}
                                      onClick={() => setBuildingToDelete(b)}
                                    >
                                      <IconTrash size={16} />
                                    </ActionIcon>
                                  )}
                                </Group>
                              </Table.Td>
                            </Table.Tr>
                          ))}
                        </Table.Tbody>
                      </Table>
                    </Table.ScrollContainer>
                  )}
                </Card>
              </Tabs.Panel>

              <Tabs.Panel value="policies">
                <Card>
                  {client.policies.length === 0 ? (
                    <EmptyState message={t('policies.empty')} />
                  ) : (
                    <Table highlightOnHover verticalSpacing="sm">
                      <Table.Thead>
                        <Table.Tr>
                          <Table.Th>{t('policies.number')}</Table.Th>
                          <Table.Th>{t('common.status')}</Table.Th>
                          <Table.Th>{t('policies.period')}</Table.Th>
                          <Table.Th ta="right">{t('policies.finalPremium')}</Table.Th>
                        </Table.Tr>
                      </Table.Thead>
                      <Table.Tbody>
                        {client.policies.map((p) => (
                          <LinkRow key={p.id} to={`/broker/policies/${p.id}`}>
                            <Table.Td ff="monospace">{p.policy_number}</Table.Td>
                            <Table.Td>
                              <StatusBadge status={p.status} />
                            </Table.Td>
                            <Table.Td>
                              {fmt.period(p.start_date, p.end_date)}
                            </Table.Td>
                            <Table.Td ta="right">{fmt.money(p.final_premium)}</Table.Td>
                          </LinkRow>
                        ))}
                      </Table.Tbody>
                    </Table>
                  )}
                </Card>
              </Tabs.Panel>
            </Tabs>

            <ClientFormModal
              key={`client-${client.id}-${editClient}`}
              opened={editClient}
              onClose={() => setEditClient(false)}
              client={client}
            />
            <BuildingFormModal
              key={`building-${buildingModal?.id ?? 'new'}-${buildingModal !== undefined}`}
              opened={buildingModal !== undefined}
              onClose={() => setBuildingModal(undefined)}
              clientId={client.id}
              building={buildingModal ?? undefined}
            />
            <ConfirmDeleteModal
              opened={deleteClientOpen}
              onClose={() => setDeleteClientOpen(false)}
              title={t('clients.delete')}
              message={t('clients.deleteConfirm', { name: client.name })}
              loading={deleteClient.isPending}
              onConfirm={() => deleteClient.mutate()}
            />
            <ConfirmDeleteModal
              opened={buildingToDelete !== null}
              onClose={() => setBuildingToDelete(null)}
              title={t('buildings.delete')}
              message={t('buildings.deleteConfirm', { address: buildingToDelete ? buildingAddress(buildingToDelete) : '' })}
              loading={deleteBuilding.isPending}
              onConfirm={() => buildingToDelete && deleteBuilding.mutate(buildingToDelete.id)}
            />
          </>
        )}
      </QueryState>
    </>
  )
}
