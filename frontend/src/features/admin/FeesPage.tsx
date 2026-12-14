import { NumberInput, Select, SimpleGrid, Stack, TextInput } from '@mantine/core'
import { useForm } from '@mantine/form'
import { useMutation } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { feesApi } from '../../api'
import { fromPercentInput, toPercentInput, useFormat } from '../../lib/format'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import { FEE_TYPES, type FeeConfiguration, type FeeType } from '../../types'
import { FormActions } from '../../components/common'
import { DateField } from '../../components/DateField'
import { CrudPage } from './CrudPage'

export function FeesPage() {
  const { t } = useTranslation()
  const fmt = useFormat()
  return (
    <CrudPage<FeeConfiguration>
      ns="fees"
      queryKey="fees"
      api={feesApi}
      isActive={(f) => f.is_active}
      columns={[
        { header: t('fees.name'), render: (f) => f.name },
        { header: t('fees.type'), render: (f) => t(`feeType.${f.fee_type}`) },
        { header: t('fees.percentage'), render: (f) => fmt.percent(f.percentage, true), align: 'right' },
        {
          header: t('fees.validity'),
          render: (f) =>
            !f.effective_from && !f.effective_to
              ? t('fees.always')
              : `${f.effective_from ? fmt.date(f.effective_from) : '…'} – ${f.effective_to ? fmt.date(f.effective_to) : '…'}`,
        },
      ]}
      renderForm={(row, done) => <FeeForm fee={row} done={done} />}
    />
  )
}

function FeeForm({ fee, done }: { fee: FeeConfiguration | null; done: () => void }) {
  const { t } = useTranslation()
  const handleError = useApiErrorHandler()
  const form = useForm({
    initialValues: {
      name: fee?.name ?? '',
      fee_type: (fee?.fee_type ?? 'admin_fee') as FeeType,
      percentage: toPercentInput(fee?.percentage),
      effective_from: fee?.effective_from ?? '',
      effective_to: fee?.effective_to ?? '',
    },
    validate: {
      name: (v) => (v.trim() ? null : t('errors.required')),
      percentage: (v) => (v === '' ? t('errors.required') : v < -100 || v > 100 ? t('errors.percentRange') : null),
      effective_to: (v, values) =>
        v && values.effective_from && v < values.effective_from ? t('errors.endAfterStart') : null,
    },
  })

  const save = useMutation({
    mutationFn: (v: typeof form.values) => {
      const body: Record<string, unknown> = {
        name: v.name,
        fee_type: v.fee_type,
        percentage: fromPercentInput(v.percentage),
      }
      if (v.effective_from) body.effective_from = v.effective_from
      if (v.effective_to) body.effective_to = v.effective_to
      return fee ? feesApi.update(fee.id, body) : feesApi.create(body)
    },
    onSuccess: () => {
      notifySuccess(fee ? t('common.saved') : t('common.created'))
      done()
    },
    onError: (e) => handleError(e, form),
  })

  return (
    <form onSubmit={form.onSubmit((v) => save.mutate(v))}>
      <Stack>
        <TextInput label={t('fees.name')} required data-autofocus {...form.getInputProps('name')} />
        <Select
          label={t('fees.type')}
          required
          allowDeselect={false}
          data={FEE_TYPES.map((f) => ({ value: f, label: t(`feeType.${f}`) }))}
          {...form.getInputProps('fee_type')}
        />
        <NumberInput
          label={t('fees.percentage')}
          description={t('common.percentHint')}
          required
          min={-100}
          max={100}
          decimalScale={2}
          suffix=" %"
          {...form.getInputProps('percentage')}
        />
        <SimpleGrid cols={2}>
          <DateField
            label={t('fees.effectiveFrom')}
            clearable
            value={form.values.effective_from || null}
            onChange={(v) => form.setFieldValue('effective_from', v ?? '')}
            error={form.errors.effective_from}
          />
          <DateField
            label={t('fees.effectiveTo')}
            clearable
            value={form.values.effective_to || null}
            onChange={(v) => form.setFieldValue('effective_to', v ?? '')}
            error={form.errors.effective_to}
          />
        </SimpleGrid>
        <FormActions loading={save.isPending} onCancel={done} />
      </Stack>
    </form>
  )
}
