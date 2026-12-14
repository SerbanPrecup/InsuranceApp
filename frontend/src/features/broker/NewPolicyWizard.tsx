import {
  Alert,
  Badge,
  Button,
  Card,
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
import { useDebouncedValue, useDisclosure, useMediaQuery } from '@mantine/hooks'
import {
  IconAlertTriangle,
  IconBuildingSkyscraper,
  IconCheck,
  IconInfoCircle,
  IconPlus,
  IconSearch,
  IconUser,
} from '@tabler/icons-react'
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { brokersApi, clientsApi, currenciesApi, policiesApi } from '../../api'
import { PageHeader, QueryState } from '../../components/common'
import { PremiumFacade } from '../../components/PremiumFacade'
import { DateField } from '../../components/DateField'
import { errorMessage } from '../../lib/errors'
import { addDaysIso, todayIso, useFormat } from '../../lib/format'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import type { Building, Client, PolicyCreate } from '../../types'
import { BuildingFormModal } from './BuildingFormModal'
import { ClientFormModal } from './ClientFormModal'
import classes from './NewPolicyWizard.module.css'

/** A big clickable card used to pick a client or a building. */
function ChoiceCard({ selected, onClick, children }: { selected: boolean; onClick: () => void; children: ReactNode }) {
  const { t } = useTranslation()
  return (
    // A flat bordered tile, not a Card: these sit inside the wizard card.
    <UnstyledButton
      onClick={onClick}
      aria-pressed={selected}
      p="md"
      className={classes.choice}
      data-selected={selected || undefined}
    >
      <div>
        <Group justify="space-between" wrap="nowrap" align="flex-start">
          <div style={{ minWidth: 0 }}>{children}</div>
          {selected && (
            <Badge leftSection={<IconCheck size={12} />} variant="filled">
              {t('wizard.selected')}
            </Badge>
          )}
        </Group>
      </div>
    </UnstyledButton>
  )
}

export function NewPolicyWizard() {
  const { t, i18n } = useTranslation()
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
  // Moving the start date keeps the chosen duration, so the period never turns invalid by accident.
  const changeStart = (v: string | null) => {
    const next = v ?? ''
    if (next && startDate && endDate) {
      const days = Math.round((Date.parse(endDate) - Date.parse(startDate)) / 86_400_000)
      setEndDate(addDaysIso(next, days))
    }
    setStartDate(next)
  }

  // ---- Step 1: client
  const [search, setSearch] = useState('')
  const [debounced] = useDebouncedValue(search, 300)
  const [clientModalOpen, clientModal] = useDisclosure()
  const clients = useQuery({
    queryKey: ['clients', debounced, 1, 'wizard'],
    queryFn: () => clientsApi.list({ search: debounced, page: 1, pageSize: 8 }),
    placeholderData: keepPreviousData,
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

  // On phones the four labelled steps don't fit on one row: show only the step circles,
  // plus one line naming the current step.
  const narrow = useMediaQuery('(max-width: 48em)')
  const STEP_KEYS = ['Client', 'Building', 'Details', 'Summary'] as const
  const stepText = (k: (typeof STEP_KEYS)[number]) =>
    narrow ? {} : { label: t(`wizard.step${k}`), description: t(`wizard.step${k}Desc`) }

  return (
    <>
      <PageHeader title={t('wizard.title')} subtitle={t('wizard.subtitle')} />

      <Card withBorder p={{ base: 'md', sm: 'xl' }}>
        {narrow && (
          <Text size="sm" c="dimmed" mb="xs" aria-live="polite">
            {t('wizard.stepOf', { n: step + 1, total: 4 })} ·{' '}
            <Text span fw={600} c="var(--mantine-color-text)">
              {t(`wizard.step${STEP_KEYS[step]}`)}
            </Text>
          </Text>
        )}
        <Stepper
          active={step}
          onStepClick={(s) => reachable(s) && setStep(s)}
          allowNextStepsSelect={false}
          size={narrow ? 'sm' : 'md'}
        >
          {/* STEP 1 — CLIENT */}
          <Stepper.Step {...stepText('Client')} icon={<IconUser size={18} />}>
            <Stack mt="lg">
              <Group justify="space-between" align="flex-end" gap="sm">
                <TextInput
                  style={{ flex: 1, minWidth: 220 }}
                  size="md"
                  leftSection={<IconSearch size={16} />}
                  placeholder={t('clients.searchPlaceholder')}
                  label={t('wizard.pickClient')}
                  value={search}
                  onChange={(e) => setSearch(e.currentTarget.value)}
                  data-autofocus
                />
                <Button variant="light" size="md" leftSection={<IconPlus size={16} />} onClick={clientModal.open}>
                  {t('wizard.newClient')}
                </Button>
              </Group>
              <QueryState isLoading={clients.isLoading} error={clients.error} onRetry={clients.refetch}>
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
              </QueryState>
              {showErrors && !clientId && <Text c="red" size="sm">{t('errors.required')}</Text>}
            </Stack>
          </Stepper.Step>

          {/* STEP 2 — BUILDING */}
          <Stepper.Step
            {...stepText('Building')}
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
              {selectedClient.error && (
                <QueryState isLoading={false} error={selectedClient.error} onRetry={selectedClient.refetch}>
                  {null}
                </QueryState>
              )}
              {selectedClient.isLoading && <Loader size="sm" />}
              {selectedClient.data && buildings.length === 0 && (
                <Alert color="petrol" icon={<IconInfoCircle />}>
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
          <Stepper.Step {...stepText('Details')}>
            <Stack mt="lg" maw={720}>
              {[brokers, currencies]
                .filter((q) => q.error)
                .map((q, i) => (
                  <QueryState key={i} isLoading={false} error={q.error} onRetry={q.refetch}>
                    {null}
                  </QueryState>
                ))}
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
                decimalSeparator={i18n.language === 'ro' ? ',' : '.'}
                thousandSeparator={i18n.language === 'ro' ? '.' : ','}
                rightSection={<Text size="sm" c="dimmed" pr="sm">{currency?.code}</Text>}
                rightSectionWidth={60}
                value={basePremium}
                onChange={(v) => setBasePremium(v === '' ? '' : Number(v))}
                error={err(detailErrors.premium)}
              />
              <SimpleGrid cols={{ base: 1, sm: 2 }}>
                <DateField
                  label={t('policies.startDate')}
                  required
                  minDate={todayIso()}
                  value={startDate || null}
                  onChange={changeStart}
                  error={err(detailErrors.start)}
                />
                <DateField
                  label={t('policies.endDate')}
                  required
                  minDate={startDate || todayIso()}
                  value={endDate || null}
                  onChange={(v) => setEndDate(v ?? '')}
                  error={err(detailErrors.end)}
                />
              </SimpleGrid>
            </Stack>
          </Stepper.Step>

          {/* STEP 4 — SUMMARY */}
          <Stepper.Step {...stepText('Summary')}>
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

              <Card withBorder>
                <Title order={2} fz={18} mb="md">
                  {t('wizard.calculation')}
                </Title>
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
                    <Stack gap="sm">
                      <PremiumFacade
                        base={Number(preview.data.base_premium)}
                        final={Number(preview.data.final_premium)}
                        currency={currency?.code ?? ''}
                        rateToBase={currency ? Number(currency.exchange_rate_to_base) : undefined}
                        floors={[
                          { label: t('wizard.fees'), fraction: Number(preview.data.fee_percentage) },
                          { label: t('wizard.risks'), fraction: Number(preview.data.risk_percentage) },
                          { label: t('wizard.commission'), fraction: Number(preview.data.broker_percentage) },
                        ]}
                      />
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
          {step === 0 ? (
            <Button variant="default" onClick={() => navigate('/broker/policies')}>
              {t('common.cancel')}
            </Button>
          ) : (
            <Button variant="default" onClick={() => setStep((s) => s - 1)}>
              {t('common.back')}
            </Button>
          )}
          {step < 3 ? (
            <Button onClick={next}>{t('common.next')}</Button>
          ) : (
            <Group>
              <Button
                variant="default"
                disabled={!preview.data || (create.isPending && create.variables !== false)}
                loading={create.isPending && create.variables === false}
                onClick={() => create.mutate(false)}
              >
                {t('wizard.saveDraft')}
              </Button>
              <Button
                disabled={!preview.data || (create.isPending && create.variables !== true)}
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
