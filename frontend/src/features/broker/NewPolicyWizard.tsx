import {
  Alert,
  Badge,
  Button,
  Card,
  Divider,
  Group,
  Loader,
  NumberInput,
  Select,
  SimpleGrid,
  Stack,
  Stepper,
  Text,
  TextInput,
  Title,
  UnstyledButton,
} from '@mantine/core'
import { useDebouncedValue, useDisclosure } from '@mantine/hooks'
import {
  IconAlertTriangle,
  IconBuildingSkyscraper,
  IconCheck,
  IconInfoCircle,
  IconPlus,
  IconSearch,
  IconUser,
} from '@tabler/icons-react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { brokersApi, clientsApi, currenciesApi, policiesApi } from '../../api'
import { PageHeader } from '../../components/common'
import { errorMessage } from '../../lib/errors'
import { addDaysIso, todayIso, useFormat } from '../../lib/format'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import type { Building, Client, PolicyCreate } from '../../types'
import { BuildingFormModal } from './BuildingFormModal'
import { ClientFormModal } from './ClientFormModal'

/** A big clickable card used to pick a client or a building. */
function ChoiceCard({ selected, onClick, children }: { selected: boolean; onClick: () => void; children: ReactNode }) {
  const { t } = useTranslation()
  return (
    <UnstyledButton onClick={onClick} aria-pressed={selected} style={{ display: 'block', width: '100%' }}>
      <Card
        withBorder
        padding="md"
        style={{
          borderColor: selected ? 'var(--mantine-color-blue-6)' : undefined,
          borderWidth: selected ? 2 : 1,
          background: selected ? 'var(--mantine-color-blue-light)' : undefined,
        }}
      >
        <Group justify="space-between" wrap="nowrap" align="flex-start">
          <div style={{ minWidth: 0 }}>{children}</div>
          {selected && (
            <Badge leftSection={<IconCheck size={12} />} variant="filled">
              {t('wizard.selected')}
            </Badge>
          )}
        </Group>
      </Card>
    </UnstyledButton>
  )
}

export function NewPolicyWizard() {
  const { t } = useTranslation()
  const fmt = useFormat()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const handleError = useApiErrorHandler()
  const [params] = useSearchParams()

  const initialClient = params.get('clientId') ? Number(params.get('clientId')) : null
  const initialBuilding = params.get('buildingId') ? Number(params.get('buildingId')) : null

  const [step, setStep] = useState(initialBuilding ? 2 : initialClient ? 1 : 0)
  const [clientId, setClientId] = useState<number | null>(initialClient)
  const [buildingId, setBuildingId] = useState<number | null>(initialBuilding)
  const [brokerId, setBrokerId] = useState<string | null>(null)
  const [currencyId, setCurrencyId] = useState<string | null>(null)
  const [basePremium, setBasePremium] = useState<number | ''>('')
  const tomorrow = addDaysIso(todayIso(), 1)
  const [startDate, setStartDate] = useState(tomorrow)
  const [endDate, setEndDate] = useState(addDaysIso(tomorrow, 364))
  const [showErrors, setShowErrors] = useState(false)

  // ---- Step 1: client
  const [search, setSearch] = useState('')
  const [debounced] = useDebouncedValue(search, 300)
  const [clientModalOpen, clientModal] = useDisclosure()
  const clients = useQuery({
    queryKey: ['clients', debounced, 1, 'wizard'],
    queryFn: () => clientsApi.list({ search: debounced, page: 1, pageSize: 8 }),
  })
  const selectedClient = useQuery({
    queryKey: ['client', clientId],
    queryFn: () => clientsApi.get(clientId!),
    enabled: !!clientId,
  })

  // ---- Step 2: building
  const [buildingModalOpen, buildingModal] = useDisclosure()
  const buildings = selectedClient.data?.buildings ?? []
  const building = buildings.find((b) => b.id === buildingId)

  // ---- Step 3: details
  const brokers = useQuery({ queryKey: ['brokers', 'all'], queryFn: () => brokersApi.list({ page: 1, pageSize: 100 }) })
  const currencies = useQuery({ queryKey: ['currencies', 'active'], queryFn: currenciesApi.active })
  const activeBrokers = (brokers.data?.items ?? []).filter((b) => b.status === 'active')
  const currency = currencies.data?.find((c) => String(c.id) === currencyId)

  const detailErrors = {
    broker: !brokerId ? t('errors.required') : null,
    currency: !currencyId ? t('errors.required') : null,
    premium: basePremium === '' ? t('errors.required') : basePremium <= 0 ? t('errors.positive') : null,
    start: !startDate ? t('errors.required') : startDate < todayIso() ? t('errors.notInPast') : null,
    end: !endDate ? t('errors.required') : endDate <= startDate ? t('errors.endAfterStart') : null,
  }
  const detailsValid = Object.values(detailErrors).every((e) => !e)

  const payload: PolicyCreate | null =
    clientId && buildingId && detailsValid
      ? {
          client_id: clientId,
          building_id: buildingId,
          broker_id: Number(brokerId),
          currency_id: Number(currencyId),
          base_premium: String(basePremium),
          start_date: startDate,
          end_date: endDate,
        }
      : null

  // ---- Step 4: live premium preview
  const preview = useQuery({
    queryKey: ['policy-preview', payload],
    queryFn: () => policiesApi.preview(payload!),
    enabled: step === 3 && !!payload,
    retry: false,
  })

  const create = useMutation({
    mutationFn: async (andActivate: boolean) => {
      const created = await policiesApi.create(payload!)
      if (!andActivate) return { policy: created, activated: false, activateError: null as unknown }
      try {
        await policiesApi.activate(created.id)
        return { policy: created, activated: true, activateError: null as unknown }
      } catch (e) {
        return { policy: created, activated: false, activateError: e }
      }
    },
    onSuccess: ({ policy, activated, activateError }) => {
      qc.invalidateQueries({ queryKey: ['policies'] })
      qc.invalidateQueries({ queryKey: ['client', clientId] })
      if (activateError) handleError(activateError)
      notifySuccess(t(activated ? 'wizard.createdActive' : 'wizard.createdDraft', { number: policy.policy_number }))
      navigate(`/broker/policies/${policy.id}`)
    },
    onError: (e) => handleError(e),
  })

  const canGoNext = [!!clientId, !!buildingId, detailsValid, true][step]
  const next = () => {
    if (!canGoNext) {
      setShowErrors(true)
      return
    }
    setShowErrors(false)
    setStep((s) => Math.min(3, s + 1))
  }
  // A step can be opened from the stepper header only if all previous steps are complete.
  const reachable = (s: number) => s <= step || (s === 1 && !!clientId) || (s === 2 && !!buildingId) || (s === 3 && !!payload)

  const err = (e: string | null) => (showErrors ? e : null)

  return (
    <>
      <PageHeader title={t('wizard.title')} subtitle={t('wizard.subtitle')} />

      <Card withBorder padding="xl">
        <Stepper active={step} onStepClick={(s) => reachable(s) && setStep(s)} allowNextStepsSelect={false}>
          {/* STEP 1 — CLIENT */}
          <Stepper.Step label={t('wizard.stepClient')} description={t('wizard.stepClientDesc')} icon={<IconUser size={18} />}>
            <Stack mt="lg">
              <Group justify="space-between" wrap="nowrap">
                <TextInput
                  style={{ flex: 1 }}
                  size="md"
                  leftSection={<IconSearch size={16} />}
                  placeholder={t('clients.searchPlaceholder')}
                  label={t('wizard.pickClient')}
                  value={search}
                  onChange={(e) => setSearch(e.currentTarget.value)}
                  data-autofocus
                />
                <Button variant="light" leftSection={<IconPlus size={16} />} onClick={clientModal.open} mt={24}>
                  {t('wizard.newClient')}
                </Button>
              </Group>
              {clients.isLoading && <Loader size="sm" />}
              {clients.data?.items.length === 0 && <Text c="dimmed">{t('wizard.noClients')}</Text>}
              <SimpleGrid cols={{ base: 1, sm: 2 }}>
                {clients.data?.items.map((c: Client) => (
                  <ChoiceCard
                    key={c.id}
                    selected={c.id === clientId}
                    onClick={() => {
                      if (c.id !== clientId) setBuildingId(null)
                      setClientId(c.id)
                    }}
                  >
                    <Text fw={600} truncate>
                      {c.name}
                    </Text>
                    <Text size="sm" c="dimmed">
                      {t(`clientType.${c.client_type}`)} · {c.identifier}
                    </Text>
                  </ChoiceCard>
                ))}
              </SimpleGrid>
              {showErrors && !clientId && <Text c="red" size="sm">{t('errors.required')}</Text>}
            </Stack>
          </Stepper.Step>

          {/* STEP 2 — BUILDING */}
          <Stepper.Step
            label={t('wizard.stepBuilding')}
            description={t('wizard.stepBuildingDesc')}
            icon={<IconBuildingSkyscraper size={18} />}
          >
            <Stack mt="lg">
              <Group justify="space-between">
                <div>
                  <Text fw={600}>{t('wizard.pickBuilding')}</Text>
                  <Text size="sm" c="dimmed">
                    {selectedClient.data?.name}
                  </Text>
                </div>
                <Button variant="light" leftSection={<IconPlus size={16} />} onClick={buildingModal.open}>
                  {t('wizard.newBuilding')}
                </Button>
              </Group>
              {selectedClient.isLoading && <Loader size="sm" />}
              {selectedClient.data && buildings.length === 0 && (
                <Alert color="blue" icon={<IconInfoCircle />}>
                  {t('wizard.noBuildings')}
                </Alert>
              )}
              <SimpleGrid cols={{ base: 1, sm: 2 }}>
                {buildings.map((b: Building) => (
                  <ChoiceCard key={b.id} selected={b.id === buildingId} onClick={() => setBuildingId(b.id)}>
                    <Text fw={600}>
                      {b.street} {b.number}
                    </Text>
                    <Text size="sm" c="dimmed">
                      {t(`buildingType.${b.building_type}`)} · {t('buildings.insuredValue')}: {fmt.money(b.insured_value)}
                    </Text>
                    {b.risk_indicator && (
                      <Badge color="orange" variant="light" mt={6}>
                        {t(`riskIndicator.${b.risk_indicator}`)}
                      </Badge>
                    )}
                  </ChoiceCard>
                ))}
              </SimpleGrid>
              {showErrors && !buildingId && <Text c="red" size="sm">{t('errors.required')}</Text>}
            </Stack>
          </Stepper.Step>

          {/* STEP 3 — DETAILS */}
          <Stepper.Step label={t('wizard.stepDetails')} description={t('wizard.stepDetailsDesc')}>
            <Stack mt="lg" maw={720}>
              {brokers.data && activeBrokers.length === 0 && (
                <Alert color="orange" icon={<IconAlertTriangle />}>
                  {t('wizard.noActiveBrokers')}
                </Alert>
              )}
              {currencies.data && currencies.data.length === 0 && (
                <Alert color="orange" icon={<IconAlertTriangle />}>
                  {t('wizard.noActiveCurrencies')}
                </Alert>
              )}
              <SimpleGrid cols={{ base: 1, sm: 2 }}>
                <Select
                  label={t('policies.broker')}
                  placeholder={t('wizard.pickBroker')}
                  required
                  searchable
                  data={activeBrokers.map((b) => ({
                    value: String(b.id),
                    label: `${b.name} (${b.broker_code}) · ${fmt.percent(b.commission_percentage)}`,
                  }))}
                  value={brokerId}
                  onChange={setBrokerId}
                  error={err(detailErrors.broker)}
                />
                <Select
                  label={t('policies.currency')}
                  placeholder={t('wizard.pickCurrency')}
                  required
                  data={(currencies.data ?? []).map((c) => ({ value: String(c.id), label: `${c.code} · ${c.name}` }))}
                  value={currencyId}
                  onChange={setCurrencyId}
                  error={err(detailErrors.currency)}
                />
              </SimpleGrid>
              <NumberInput
                label={t('policies.basePremium')}
                description={t('wizard.basePremiumHelp')}
                required
                min={0}
                decimalScale={2}
                thousandSeparator=" "
                rightSection={<Text size="sm" c="dimmed" pr="sm">{currency?.code}</Text>}
                rightSectionWidth={60}
                value={basePremium}
                onChange={(v) => setBasePremium(v === '' ? '' : Number(v))}
                error={err(detailErrors.premium)}
              />
              <SimpleGrid cols={{ base: 1, sm: 2 }}>
                <TextInput
                  type="date"
                  label={t('policies.startDate')}
                  required
                  min={todayIso()}
                  value={startDate}
                  onChange={(e) => setStartDate(e.currentTarget.value)}
                  error={err(detailErrors.start)}
                />
                <TextInput
                  type="date"
                  label={t('policies.endDate')}
                  required
                  min={startDate}
                  value={endDate}
                  onChange={(e) => setEndDate(e.currentTarget.value)}
                  error={err(detailErrors.end)}
                />
              </SimpleGrid>
            </Stack>
          </Stepper.Step>

          {/* STEP 4 — SUMMARY */}
          <Stepper.Step label={t('wizard.stepSummary')} description={t('wizard.stepSummaryDesc')}>
            <SimpleGrid cols={{ base: 1, md: 2 }} mt="lg" spacing="lg">
              <Card withBorder>
                <Stack gap="sm">
                  <SummaryRow label={t('policies.client')} value={selectedClient.data?.name} />
                  <SummaryRow
                    label={t('policies.building')}
                    value={building ? `${building.street} ${building.number} · ${t(`buildingType.${building.building_type}`)}` : ''}
                  />
                  <SummaryRow
                    label={t('policies.broker')}
                    value={activeBrokers.find((b) => String(b.id) === brokerId)?.name}
                  />
                  <SummaryRow label={t('policies.currency')} value={currency ? `${currency.code} · ${currency.name}` : ''} />
                  <SummaryRow label={t('policies.period')} value={`${fmt.date(startDate)} – ${fmt.date(endDate)}`} />
                </Stack>
              </Card>

              <Card withBorder bg="var(--mantine-color-blue-light)">
                <Text fw={600} mb="sm">
                  {t('wizard.calculation')}
                </Text>
                {preview.isFetching && !preview.data ? (
                  <Group gap="xs">
                    <Loader size="xs" />
                    <Text size="sm">{t('wizard.calculating')}</Text>
                  </Group>
                ) : preview.error ? (
                  <Alert color="red" icon={<IconAlertTriangle />}>
                    {errorMessage(preview.error, t)}
                  </Alert>
                ) : (
                  preview.data && (
                    <Stack gap={6}>
                      <SummaryRow label={t('policies.basePremium')} value={fmt.money(preview.data.base_premium, currency?.code)} />
                      <SummaryRow label={t('wizard.fees')} value={fmt.percent(preview.data.fee_percentage, true)} />
                      <SummaryRow label={t('wizard.risks')} value={fmt.percent(preview.data.risk_percentage, true)} />
                      <SummaryRow label={t('wizard.commission')} value={fmt.percent(preview.data.broker_percentage, true)} />
                      <Divider my={4} />
                      <SummaryRow label={t('wizard.total')} value={fmt.percent(preview.data.total_percentage, true)} />
                      <Group justify="space-between" mt="sm">
                        <Text fw={600}>{t('policies.finalPremium')}</Text>
                        <Title order={2} c="var(--mantine-color-blue-light-color)">
                          {fmt.money(preview.data.final_premium, currency?.code)}
                        </Title>
                      </Group>
                      <Text size="xs" c="dimmed">
                        {t('wizard.calcNote')}
                      </Text>
                    </Stack>
                  )
                )}
              </Card>
            </SimpleGrid>
          </Stepper.Step>
        </Stepper>

        <Group justify="space-between" mt="xl">
          <Button variant="default" onClick={() => setStep((s) => s - 1)} disabled={step === 0}>
            {t('common.back')}
          </Button>
          {step < 3 ? (
            <Button onClick={next}>{t('common.next')}</Button>
          ) : (
            <Group>
              <Button
                variant="default"
                disabled={!preview.data}
                loading={create.isPending && create.variables === false}
                onClick={() => create.mutate(false)}
              >
                {t('wizard.saveDraft')}
              </Button>
              <Button
                color="green"
                disabled={!preview.data}
                loading={create.isPending && create.variables === true}
                onClick={() => create.mutate(true)}
              >
                {t('wizard.saveActivate')}
              </Button>
            </Group>
          )}
        </Group>
      </Card>

      <ClientFormModal
        opened={clientModalOpen}
        onClose={clientModal.close}
        onSaved={(c) => {
          setClientId(c.id)
          setBuildingId(null)
          setStep(1)
        }}
      />
      {clientId && (
        <BuildingFormModal
          key={`wizard-building-${clientId}-${buildingModalOpen}`}
          opened={buildingModalOpen}
          onClose={buildingModal.close}
          clientId={clientId}
          onSaved={(b) => setBuildingId(b.id)}
        />
      )}
    </>
  )
}

function SummaryRow({ label, value }: { label: string; value?: string | null }) {
  return (
    <Group justify="space-between" wrap="nowrap" gap="md">
      <Text size="sm" c="dimmed">
        {label}
      </Text>
      <Text size="sm" fw={500} ta="right">
        {value || '—'}
      </Text>
    </Group>
  )
}
