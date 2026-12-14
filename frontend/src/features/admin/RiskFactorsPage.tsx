import { Badge, Group, NumberInput, Select, Stack, Text } from '@mantine/core'
import { useForm } from '@mantine/form'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { geographyApi, riskFactorsApi } from '../../api'
import { GeoSelect } from '../../components/GeoSelect'
import { emptyGeo, type GeoValue } from '../../lib/geo'
import { fromPercentInput, toPercentInput, useFormat } from '../../lib/format'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import { BUILDING_TYPES, RISK_LEVELS, type RiskFactor, type RiskFactorLevel } from '../../types'
import { FormActions } from '../../components/common'
import { CrudPage } from './CrudPage'

/** Shows a human-readable name for a risk factor's reference_id (a geo id or a building type). */
function RiskReference({ level, reference }: { level: RiskFactorLevel; reference: string }) {
  const { t } = useTranslation()
  const id = Number(reference)
  const countries = useQuery({
    queryKey: ['countries'],
    queryFn: geographyApi.countries,
    staleTime: Infinity,
    enabled: level === 'country',
  })
  const county = useQuery({
    queryKey: ['county', id],
    queryFn: () => geographyApi.county(id),
    staleTime: Infinity,
    enabled: level === 'county' && !!id,
  })
  const city = useQuery({
    queryKey: ['city', id],
    queryFn: () => geographyApi.city(id),
    staleTime: Infinity,
    enabled: level === 'city' && !!id,
  })

  if (level === 'building_type') return <>{t(`buildingType.${reference}`, { defaultValue: reference })}</>
  if (level === 'country') return <>{countries.data?.items.find((c) => c.id === id)?.name ?? `#${reference}`}</>
  if (level === 'county')
    return (
      <>
        {county.data ? (
          <>
            {county.data.name}{' '}
            <Text span c="dimmed" size="sm">
              ({county.data.country.name})
            </Text>
          </>
        ) : (
          `#${reference}`
        )}
      </>
    )
  return (
    <>
      {city.data ? (
        <>
          {city.data.name}{' '}
          <Text span c="dimmed" size="sm">
            ({city.data.county.name})
          </Text>
        </>
      ) : (
        `#${reference}`
      )}
    </>
  )
}

export function RiskFactorsPage() {
  const { t } = useTranslation()
  const fmt = useFormat()
  return (
    <CrudPage<RiskFactor>
      ns="riskFactors"
      queryKey="risk-factors"
      api={riskFactorsApi}
      isActive={(r) => r.is_active}
      columns={[
        {
          header: t('riskFactors.level'),
          render: (r) => (
            <Badge variant="light" color="grape">
              {t(`riskLevel.${r.level}`)}
            </Badge>
          ),
        },
        { header: t('riskFactors.reference'), render: (r) => <RiskReference level={r.level} reference={r.reference_id} /> },
        {
          header: t('riskFactors.adjustment'),
          align: 'right',
          render: (r) => (
            <Text span c={Number(r.adjustment_percentage) > 0 ? 'red' : 'petrol'} fw={600}>
              {fmt.percent(r.adjustment_percentage, true)}
            </Text>
          ),
        },
      ]}
      renderForm={(row, done) => <RiskFactorForm factor={row} done={done} />}
    />
  )
}

function RiskFactorForm({ factor, done }: { factor: RiskFactor | null; done: () => void }) {
  const { t } = useTranslation()
  const handleError = useApiErrorHandler()
  const isEdit = !!factor

  const form = useForm({
    initialValues: {
      level: (factor?.level ?? 'city') as RiskFactorLevel,
      geo: emptyGeo as GeoValue,
      building_type: factor?.level === 'building_type' ? factor.reference_id : 'residential',
      reference_id: '',
      adjustment_percentage: toPercentInput(factor?.adjustment_percentage),
    },
    validate: {
      reference_id: (_, v) => {
        if (isEdit || v.level === 'building_type') return null
        const ref = v.level === 'country' ? v.geo.countryId : v.level === 'county' ? v.geo.countyId : v.geo.cityId
        return ref ? null : t('errors.required')
      },
      adjustment_percentage: (v) =>
        v === '' ? t('errors.required') : v < -100 || v > 100 ? t('errors.percentRange') : null,
    },
  })

  const save = useMutation({
    mutationFn: (v: typeof form.values) => {
      const adjustment_percentage = fromPercentInput(v.adjustment_percentage)
      if (isEdit) return riskFactorsApi.update(factor.id, { adjustment_percentage })
      const reference_id =
        v.level === 'building_type'
          ? v.building_type
          : v.level === 'country'
            ? v.geo.countryId
            : v.level === 'county'
              ? v.geo.countyId
              : v.geo.cityId
      return riskFactorsApi.create({ level: v.level, reference_id, adjustment_percentage })
    },
    onSuccess: () => {
      notifySuccess(isEdit ? t('common.saved') : t('common.created'))
      done()
    },
    onError: (e) => handleError(e, form),
  })

  const level = form.values.level

  return (
    <form onSubmit={form.onSubmit((v) => save.mutate(v))}>
      <Stack>
        {isEdit ? (
          <Group gap="xs">
            <Badge variant="light" color="grape">
              {t(`riskLevel.${factor.level}`)}
            </Badge>
            <Text fw={500}>
              <RiskReference level={factor.level} reference={factor.reference_id} />
            </Text>
          </Group>
        ) : (
          <>
            <Select
              label={t('riskFactors.level')}
              required
              allowDeselect={false}
              data={RISK_LEVELS.map((l) => ({ value: l, label: t(`riskLevel.${l}`) }))}
              value={level}
              onChange={(v) => {
                form.setFieldValue('level', v as RiskFactorLevel)
                form.setFieldValue('geo', emptyGeo)
                form.clearFieldError('reference_id')
              }}
            />
            {level === 'building_type' ? (
              <Select
                label={t('riskLevel.building_type')}
                required
                allowDeselect={false}
                data={BUILDING_TYPES.map((b) => ({ value: b, label: t(`buildingType.${b}`) }))}
                {...form.getInputProps('building_type')}
              />
            ) : (
              <GeoSelect
                value={form.values.geo}
                onChange={(geo) => {
                  form.setFieldValue('geo', geo)
                  form.clearFieldError('reference_id')
                }}
                depth={level}
                error={form.errors.reference_id as string | undefined}
                required
              />
            )}
          </>
        )}
        <NumberInput
          label={t('riskFactors.adjustment')}
          description={t('common.percentHint')}
          required
          min={-100}
          max={100}
          decimalScale={2}
          suffix=" %"
          data-autofocus
          {...form.getInputProps('adjustment_percentage')}
        />
        <FormActions loading={save.isPending} onCancel={done} />
      </Stack>
    </form>
  )
}
