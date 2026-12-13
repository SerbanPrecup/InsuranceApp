import {
  Alert,
  Anchor,
  Breadcrumbs,
  Button,
  Card,
  Divider,
  Grid,
  Group,
  Modal,
  SimpleGrid,
  Stack,
  Text,
  Textarea,
  Timeline,
  Title,
} from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import {
  IconBan,
  IconCheck,
  IconClockHour4,
  IconFileText,
  IconInfoCircle,
  IconPlayerPlay,
  IconX,
} from '@tabler/icons-react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useParams } from 'react-router-dom'
import { policiesApi } from '../../api'
import { Field, PageHeader, QueryState, StatusBadge } from '../../components/common'
import { useFormat } from '../../lib/format'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import type { PolicyDetail, PolicyStatus } from '../../types'

const HINT_COLOR: Record<PolicyStatus, string> = { draft: 'gray', active: 'green', expired: 'orange', cancelled: 'red' }

export function PolicyDetailPage() {
  const { t } = useTranslation()
  const fmt = useFormat()
  const qc = useQueryClient()
  const handleError = useApiErrorHandler()
  const id = Number(useParams().id)

  const [activateOpen, activateModal] = useDisclosure()
  const [cancelOpen, cancelModal] = useDisclosure()
  const [reason, setReason] = useState('')

  const query = useQuery({ queryKey: ['policy', id], queryFn: () => policiesApi.get(id) })
  const policy = query.data

  const onChanged = (p: PolicyDetail) => {
    qc.setQueryData(['policy', id], p)
    qc.invalidateQueries({ queryKey: ['policies'] })
    qc.invalidateQueries({ queryKey: ['client', p.client.id] })
  }

  const activate = useMutation({
    mutationFn: () => policiesApi.activate(id),
    onSuccess: (p) => {
      onChanged(p)
      activateModal.close()
      notifySuccess(t('policies.activated'))
    },
    onError: (e) => {
      activateModal.close()
      handleError(e)
    },
  })

  const cancel = useMutation({
    mutationFn: () => policiesApi.cancel(id, reason.trim()),
    onSuccess: (p) => {
      onChanged(p)
      cancelModal.close()
      setReason('')
      notifySuccess(t('policies.cancelled'))
    },
    onError: (e) => handleError(e),
  })

  return (
    <>
      <Breadcrumbs mb="sm">
        <Anchor component={Link} to="/broker/policies" size="sm">
          {t('nav.policies')}
        </Anchor>
        <Text size="sm">{policy?.policy_number ?? '…'}</Text>
      </Breadcrumbs>

      <QueryState isLoading={query.isLoading} error={query.error} onRetry={query.refetch}>
        {policy && (
          <>
            <PageHeader
              title={policy.policy_number}
              subtitle={policy.client.name}
              action={
                <Group>
                  {policy.status === 'draft' && (
                    <Button color="green" leftSection={<IconPlayerPlay size={18} />} onClick={activateModal.open}>
                      {t('policies.activate')}
                    </Button>
                  )}
                  {policy.status === 'active' && (
                    <Button color="red" variant="light" leftSection={<IconBan size={18} />} onClick={cancelModal.open}>
                      {t('policies.cancel')}
                    </Button>
                  )}
                </Group>
              }
            />

            <Alert
              color={HINT_COLOR[policy.status]}
              icon={<IconInfoCircle />}
              mb="lg"
              title={<StatusBadge status={policy.status} />}
            >
              {t(`policies.hint${policy.status[0].toUpperCase()}${policy.status.slice(1)}`)}
            </Alert>

            <Grid gap="lg">
              <Grid.Col span={{ base: 12, md: 8 }}>
                <Stack>
                  <Card withBorder>
                    <Group justify="space-between" align="flex-start">
                      <div>
                        <Text size="sm" c="dimmed">
                          {t('policies.finalPremium')}
                        </Text>
                        <Title order={2}>{fmt.money(policy.final_premium, policy.currency.code)}</Title>
                      </div>
                      <div style={{ textAlign: 'right' }}>
                        <Text size="sm" c="dimmed">
                          {t('policies.basePremium')}
                        </Text>
                        <Text fw={500}>{fmt.money(policy.base_premium, policy.currency.code)}</Text>
                      </div>
                    </Group>
                    <Divider my="md" />
                    <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="lg">
                      <Field label={t('policies.period')}>
                        {fmt.date(policy.start_date)} – {fmt.date(policy.end_date)}
                      </Field>
                      <Field label={t('policies.currency')}>
                        {policy.currency.code} · {policy.currency.name}
                      </Field>
                      <Field label={t('policies.client')}>
                        <Anchor component={Link} to={`/broker/clients/${policy.client.id}`}>
                          {policy.client.name}
                        </Anchor>
                      </Field>
                      <Field label={t('policies.building')}>
                        {policy.building.street} {policy.building.number} ·{' '}
                        {t(`buildingType.${policy.building.building_type}`)}
                      </Field>
                      <Field label={t('policies.broker')}>
                        {policy.broker.name} ({policy.broker.broker_code})
                      </Field>
                      {policy.cancellation_reason && (
                        <Field label={t('policies.cancellationReason')}>{policy.cancellation_reason}</Field>
                      )}
                    </SimpleGrid>
                  </Card>
                </Stack>
              </Grid.Col>

              <Grid.Col span={{ base: 12, md: 4 }}>
                <Card withBorder>
                  <Text fw={600} mb="md">
                    {t('policies.timeline')}
                  </Text>
                  <PolicyTimeline policy={policy} />
                </Card>
              </Grid.Col>
            </Grid>

            <Modal opened={activateOpen} onClose={activateModal.close} title={t('policies.activate')}>
              <Text size="sm">{t('policies.activateConfirm')}</Text>
              <Group justify="flex-end" mt="lg">
                <Button variant="default" onClick={activateModal.close}>
                  {t('common.cancel')}
                </Button>
                <Button color="green" loading={activate.isPending} onClick={() => activate.mutate()}>
                  {t('common.confirm')}
                </Button>
              </Group>
            </Modal>

            <Modal opened={cancelOpen} onClose={cancelModal.close} title={t('policies.cancelTitle')}>
              <Stack>
                <Alert color="red" variant="light" icon={<IconInfoCircle />}>
                  {t('policies.cancelWarning')}
                </Alert>
                <Textarea
                  label={t('policies.cancelReason')}
                  placeholder={t('policies.cancelReasonPlaceholder')}
                  required
                  autosize
                  minRows={3}
                  maxLength={500}
                  value={reason}
                  onChange={(e) => setReason(e.currentTarget.value)}
                  data-autofocus
                />
                <Group justify="flex-end">
                  <Button variant="default" onClick={cancelModal.close}>
                    {t('common.close')}
                  </Button>
                  <Button
                    color="red"
                    disabled={!reason.trim()}
                    loading={cancel.isPending}
                    onClick={() => cancel.mutate()}
                  >
                    {t('policies.cancel')}
                  </Button>
                </Group>
              </Stack>
            </Modal>
          </>
        )}
      </QueryState>
    </>
  )
}

function PolicyTimeline({ policy }: { policy: PolicyDetail }) {
  const { t } = useTranslation()
  const fmt = useFormat()

  const items = [
    { icon: IconFileText, title: t('policies.timelineCreated'), when: fmt.dateTime(policy.created_at), done: true },
  ]
  if (policy.activated_at)
    items.push({
      icon: IconCheck,
      title: t('policies.timelineActivated'),
      when: fmt.dateTime(policy.activated_at),
      done: true,
    })
  if (policy.status === 'cancelled')
    items.push({ icon: IconX, title: t('policies.timelineCancelled'), when: fmt.dateTime(policy.cancelled_at), done: true })
  else if (policy.status === 'expired')
    items.push({ icon: IconClockHour4, title: t('policies.timelineExpired'), when: fmt.date(policy.end_date), done: true })
  else
    items.push({
      icon: IconClockHour4,
      title: t('policies.timelineEnds', { date: fmt.date(policy.end_date) }),
      when: '',
      done: false,
    })

  const doneCount = items.filter((i) => i.done).length

  return (
    <Timeline active={doneCount - 1} bulletSize={26} lineWidth={2}>
      {items.map((item, i) => (
        <Timeline.Item key={i} bullet={<item.icon size={14} />} title={item.title} lineVariant={item.done ? 'solid' : 'dashed'}>
          {item.when && (
            <Text size="xs" c="dimmed">
              {item.when}
            </Text>
          )}
        </Timeline.Item>
      ))}
    </Timeline>
  )
}
