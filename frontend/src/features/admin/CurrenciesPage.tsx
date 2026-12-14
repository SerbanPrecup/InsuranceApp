import { NumberInput, Stack, TextInput } from '@mantine/core'
import { useForm } from '@mantine/form'
import { useMutation } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { currenciesApi } from '../../api'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import type { Currency } from '../../types'
import { FormActions } from '../../components/common'
import { CrudPage } from './CrudPage'

export function CurrenciesPage() {
  const { t } = useTranslation()
  return (
    <CrudPage<Currency>
      ns="currencies"
      queryKey="currencies"
      api={currenciesApi}
      isActive={(c) => c.is_active}
      columns={[
        { header: t('currencies.code'), render: (c) => <b>{c.code}</b> },
        { header: t('currencies.name'), render: (c) => c.name },
        { header: t('currencies.rate'), render: (c) => c.exchange_rate_to_base, align: 'right' },
      ]}
      renderForm={(row, done) => <CurrencyForm currency={row} done={done} />}
    />
  )
}

function CurrencyForm({ currency, done }: { currency: Currency | null; done: () => void }) {
  const { t } = useTranslation()
  const handleError = useApiErrorHandler()
  const form = useForm({
    initialValues: {
      code: currency?.code ?? '',
      name: currency?.name ?? '',
      exchange_rate_to_base: currency ? Number(currency.exchange_rate_to_base) : ('' as number | ''),
    },
    validate: {
      code: (v) => (v.trim() ? null : t('errors.required')),
      name: (v) => (v.trim() ? null : t('errors.required')),
      exchange_rate_to_base: (v) => (v === '' ? t('errors.required') : v <= 0 ? t('errors.positive') : null),
    },
  })

  const save = useMutation({
    mutationFn: (v: typeof form.values) => {
      const body = { code: v.code.toUpperCase(), name: v.name, exchange_rate_to_base: String(v.exchange_rate_to_base) }
      return currency ? currenciesApi.update(currency.id, body) : currenciesApi.create(body)
    },
    onSuccess: () => {
      notifySuccess(currency ? t('common.saved') : t('common.created'))
      done()
    },
    onError: (e) => handleError(e, form),
  })

  return (
    <form onSubmit={form.onSubmit((v) => save.mutate(v))}>
      <Stack>
        <TextInput label={t('currencies.code')} required maxLength={10} placeholder="EUR" data-autofocus {...form.getInputProps('code')} />
        <TextInput label={t('currencies.name')} required placeholder="Euro" {...form.getInputProps('name')} />
        <NumberInput
          label={t('currencies.rate')}
          description={t('currencies.rateHelp')}
          required
          min={0}
          decimalScale={6}
          {...form.getInputProps('exchange_rate_to_base')}
        />
        <FormActions loading={save.isPending} onCancel={done} />
      </Stack>
    </form>
  )
}
