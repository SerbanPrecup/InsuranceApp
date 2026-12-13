import { Alert, Button, Group, Modal, NumberInput, Select, SimpleGrid, Stack, TextInput } from '@mantine/core'
import { useForm } from '@mantine/form'
import { IconMapPin } from '@tabler/icons-react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { buildingsApi } from '../../api'
import { GeoSelect } from '../../components/GeoSelect'
import { emptyGeo, type GeoValue } from '../../lib/geo'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import { BUILDING_TYPES, RISK_INDICATORS, type Building, type BuildingType } from '../../types'

interface Values {
  geo: GeoValue
  city_id: string
  street: string
  number: string
  building_type: BuildingType
  construction_year: number | ''
  floors: number | ''
  surface_area: number | ''
  insured_value: number | ''
  risk_indicator: string
}

const CURRENT_YEAR = new Date().getFullYear()

const nullable = (v: number | '') => (v === '' ? null : v)

/** Create a building for a client, or edit an existing one (its city cannot change). */
export function BuildingFormModal({
  opened,
  onClose,
  clientId,
  building,
  onSaved,
}: {
  opened: boolean
  onClose: () => void
  clientId: number
  building?: Building
  onSaved?: (b: Building) => void
}) {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const handleError = useApiErrorHandler()
  const isEdit = !!building

  const form = useForm<Values>({
    initialValues: {
      geo: emptyGeo,
      city_id: '',
      street: building?.street ?? '',
      number: building?.number ?? '',
      building_type: building?.building_type ?? 'residential',
      construction_year: building?.construction_year ?? '',
      floors: building?.floors ?? '',
      surface_area: building?.surface_area ? Number(building.surface_area) : '',
      insured_value: building ? Number(building.insured_value) : '',
      risk_indicator: building?.risk_indicator ?? 'none',
    },
    validate: {
      city_id: (_, v) => (isEdit || v.geo.cityId ? null : t('errors.required')),
      street: (v) => (v.trim() ? null : t('errors.required')),
      number: (v) => (v.trim() ? null : t('errors.required')),
      insured_value: (v) => (v === '' ? t('errors.required') : v <= 0 ? t('errors.positive') : null),
    },
  })

  const mutation = useMutation({
    mutationFn: (v: Values) => {
      const body = {
        street: v.street,
        number: v.number,
        building_type: v.building_type,
        construction_year: nullable(v.construction_year),
        floors: nullable(v.floors),
        surface_area: v.surface_area === '' ? null : String(v.surface_area),
        insured_value: String(v.insured_value),
        risk_indicator: v.risk_indicator === 'none' ? null : v.risk_indicator,
      }
      return isEdit
        ? buildingsApi.update(building.id, body)
        : buildingsApi.create(clientId, { ...body, city_id: Number(v.geo.cityId) })
    },
    onSuccess: (saved) => {
      qc.invalidateQueries({ queryKey: ['client', clientId] })
      qc.invalidateQueries({ queryKey: ['buildings', clientId] })
      notifySuccess(isEdit ? t('common.saved') : t('common.created'))
      form.reset()
      onSaved?.(saved)
      onClose()
    },
    onError: (err) => handleError(err, form),
  })

  return (
    <Modal opened={opened} onClose={onClose} title={isEdit ? t('buildings.edit') : t('buildings.new')} size="xl">
      <form onSubmit={form.onSubmit((v) => mutation.mutate(v))}>
        <Stack>
          {isEdit ? (
            <Alert icon={<IconMapPin />} color="gray" variant="light">
              {t('buildings.locationLocked')}
            </Alert>
          ) : (
            <GeoSelect
              value={form.values.geo}
              onChange={(geo) => {
                form.setFieldValue('geo', geo)
                form.clearFieldError('city_id')
              }}
              error={form.errors.city_id as string | undefined}
              required
            />
          )}
          <Group grow align="flex-start">
            <TextInput label={t('buildings.street')} required style={{ flex: 3 }} {...form.getInputProps('street')} />
            <TextInput label={t('buildings.number')} required style={{ flex: 1 }} {...form.getInputProps('number')} />
          </Group>
          <SimpleGrid cols={{ base: 1, sm: 2 }}>
            <Select
              label={t('buildings.type')}
              required
              allowDeselect={false}
              data={BUILDING_TYPES.map((b) => ({ value: b, label: t(`buildingType.${b}`) }))}
              {...form.getInputProps('building_type')}
            />
            <Select
              label={t('buildings.risk')}
              allowDeselect={false}
              data={[
                { value: 'none', label: t('riskIndicator.none') },
                ...RISK_INDICATORS.map((r) => ({ value: r, label: t(`riskIndicator.${r}`) })),
              ]}
              {...form.getInputProps('risk_indicator')}
            />
          </SimpleGrid>
          <SimpleGrid cols={{ base: 2, sm: 4 }}>
            <NumberInput
              label={t('buildings.insuredValue')}
              required
              min={0}
              decimalScale={2}
              thousandSeparator=" "
              {...form.getInputProps('insured_value')}
            />
            <NumberInput
              label={t('buildings.constructionYear')}
              min={1800}
              max={CURRENT_YEAR}
              allowDecimal={false}
              {...form.getInputProps('construction_year')}
            />
            <NumberInput label={t('buildings.floors')} min={0} allowDecimal={false} {...form.getInputProps('floors')} />
            <NumberInput
              label={t('buildings.surfaceArea')}
              min={0}
              decimalScale={2}
              {...form.getInputProps('surface_area')}
            />
          </SimpleGrid>
          <Group justify="flex-end" mt="sm">
            <Button variant="default" onClick={onClose}>
              {t('common.cancel')}
            </Button>
            <Button type="submit" loading={mutation.isPending}>
              {t('common.save')}
            </Button>
          </Group>
        </Stack>
      </form>
    </Modal>
  )
}
