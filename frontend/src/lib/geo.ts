export interface GeoValue {
  countryId: string | null
  countyId: string | null
  cityId: string | null
}

export const emptyGeo: GeoValue = { countryId: null, countyId: null, cityId: null }
