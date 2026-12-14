import { NumberInput, Stack, TextInput } from '@mantine/core'
import { useForm } from '@mantine/form'
import { useMutation } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { brokersApi } from '../../api'
import { fromPercentInput, toPercentInput, useFormat } from '../../lib/format'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import type { Broker } from '../../types'
import { FormActions } from '../../components/common'
import { CrudPage } from './CrudPage'

export function BrokersPage() {
  const { t } = useTranslation()
  const fmt = useFormat()
  return (
    <CrudPage<Broker>
      ns="brokers"
      queryKey="brokers"
      api={brokersApi}
      isActive={(b) => b.status === 'active'}
      columns={[
        { header: t('brokers.code'), render: (b) => <span style={{ fontFamily: 'monospace' }}>{b.broker_code}</span> },
        { header: t('brokers.name'), render: (b) => b.name },
        { header: t('brokers.email'), render: (b) => b.email ?? '—' },
        { header: t('brokers.phone'), render: (b) => b.phone ?? '—' },
        { header: t('brokers.commission'), render: (b) => fmt.percent(b.commission_percentage), align: 'right' },
      ]}
      renderForm={(row, done) => <BrokerForm broker={row} done={done} />}
    />
  )
}

function BrokerForm({ broker, done }: { broker: Broker | null; done: () => void }) {
  const { t } = useTranslation()
  const handleError = useApiErrorHandler()
  const form = useForm({
    initialValues: {
      broker_code: broker?.broker_code ?? '',
      name: broker?.name ?? '',
      email: broker?.email ?? '',
      phone: broker?.phone ?? '',
      commission_percentage: toPercentInput(broker?.commission_percentage ?? 0),
    },
    validate: {
      broker_code: (v) => (broker || v.trim() ? null : t('errors.required')),
      name: (v) => (v.trim() ? null : t('errors.required')),
      email: (v) => (!v || /^\S+@\S+\.\S+$/.test(v) ? null : t('errors.email')),
      commission_percentage: (v) =>
        v === '' ? t('errors.required') : v < 0 || v > 100 ? t('errors.commissionRange') : null,
    },
  })

  const save = useMutation({
    mutationFn: (v: typeof form.values) => {
      const body = {
        name: v.name,
        email: v.email || null,
        phone: v.phone || null,
        commission_percentage: fromPercentInput(v.commission_percentage),
      }
      return broker ? brokersApi.update(broker.id, body) : brokersApi.create({ ...body, broker_code: v.broker_code })
    },
    onSuccess: () => {
      notifySuccess(broker ? t('common.saved') : t('common.created'))
      done()
    },
    onError: (e) => handleError(e, form),
  })

  return (
    <form onSubmit={form.onSubmit((v) => save.mutate(v))}>
      <Stack>
        <TextInput label={t('brokers.code')} required disabled={!!broker} {...form.getInputProps('broker_code')} />
        <TextInput label={t('brokers.name')} required data-autofocus {...form.getInputProps('name')} />
        <TextInput label={t('brokers.email')} type="email" {...form.getInputProps('email')} />
        <TextInput label={t('brokers.phone')} {...form.getInputProps('phone')} />
        <NumberInput
          label={t('brokers.commission')}
          description={t('common.percentHint')}
          required
          min={0}
          max={100}
          decimalScale={2}
          suffix=" %"
          {...form.getInputProps('commission_percentage')}
        />
        <FormActions loading={save.isPending} onCancel={done} />
      </Stack>
    </form>
  )
}
