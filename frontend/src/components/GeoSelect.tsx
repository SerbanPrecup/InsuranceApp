import { Select, SimpleGrid } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { geographyApi } from '../api'
import type { GeoValue } from '../lib/geo'

/**
 * Cascading country → county → city selects.
 * `depth` limits how far down the cascade goes (used by risk factors at country/county level).
 */
export function GeoSelect({
  value,
  onChange,
  depth = 'city',
  error,
  required,
}: {
  value: GeoValue
  onChange: (v: GeoValue) => void
  depth?: 'country' | 'county' | 'city'
  error?: string
  required?: boolean
}) {
  const { t } = useTranslation()

  const countries = useQuery({ queryKey: ['countries'], queryFn: geographyApi.countries, staleTime: Infinity })
  const counties = useQuery({
    queryKey: ['counties', value.countryId],
    queryFn: () => geographyApi.counties(Number(value.countryId)),
    enabled: !!value.countryId && depth !== 'country',
    staleTime: Infinity,
  })
  const cities = useQuery({
    queryKey: ['cities', value.countyId],
    queryFn: () => geographyApi.cities(Number(value.countyId)),
    enabled: !!value.countyId && depth === 'city',
    staleTime: Infinity,
  })

  const toData = (items?: { id: number; name: string }[]) =>
    (items ?? []).map((i) => ({ value: String(i.id), label: i.name }))

  const cols = depth === 'country' ? 1 : depth === 'county' ? 2 : 3

  return (
    <SimpleGrid cols={{ base: 1, sm: cols }}>
      <Select
        label={t('geo.country')}
        placeholder={t('geo.pickCountry')}
        data={toData(countries.data?.items)}
        value={value.countryId}
        onChange={(v) => onChange({ countryId: v, countyId: null, cityId: null })}
        searchable
        required={required}
        error={depth === 'country' ? error : undefined}
        nothingFoundMessage="—"
      />
      {depth !== 'country' && (
        <Select
          label={t('geo.county')}
          placeholder={t('geo.pickCounty')}
          data={toData(counties.data?.items)}
          value={value.countyId}
          onChange={(v) => onChange({ ...value, countyId: v, cityId: null })}
          disabled={!value.countryId}
          searchable
          required={required}
          error={depth === 'county' ? error : undefined}
          nothingFoundMessage="—"
        />
      )}
      {depth === 'city' && (
        <Select
          label={t('geo.city')}
          placeholder={t('geo.pickCity')}
          data={toData(cities.data?.items)}
          value={value.cityId}
          onChange={(v) => onChange({ ...value, cityId: v })}
          disabled={!value.countyId}
          searchable
          required={required}
          error={error}
          nothingFoundMessage="—"
        />
      )}
    </SimpleGrid>
  )
}
