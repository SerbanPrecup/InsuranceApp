// Mirrors of the Marshmallow schemas in app/schemas/*.py.
// Decimal fields come over the wire as strings.

export type ClientType = 'individual' | 'company'
export type BuildingType = 'residential' | 'office' | 'industrial'
export type RiskIndicator = 'flood_zone' | 'earthquake'
export type PolicyStatus = 'draft' | 'active' | 'expired' | 'cancelled'
export type BrokerStatus = 'active' | 'inactive'
export type FeeType = 'broker_commission' | 'risk_adjustment' | 'admin_fee'
export type RiskFactorLevel = 'country' | 'county' | 'city' | 'building_type'

export const BUILDING_TYPES: BuildingType[] = ['residential', 'office', 'industrial']
export const RISK_INDICATORS: RiskIndicator[] = ['flood_zone', 'earthquake']
export const POLICY_STATUSES: PolicyStatus[] = ['draft', 'active', 'expired', 'cancelled']
export const FEE_TYPES: FeeType[] = ['admin_fee', 'risk_adjustment', 'broker_commission']
export const RISK_LEVELS: RiskFactorLevel[] = ['country', 'county', 'city', 'building_type']

export interface Country {
  id: number
  name: string
}
export interface County {
  id: number
  name: string
  country_id: number
}
export interface City {
  id: number
  name: string
  county_id: number
}

export interface Client {
  id: number
  client_type: ClientType
  name: string
  identifier: string
  email: string | null
  phone: string | null
  address: string | null
}

export interface ClientDetail extends Client {
  buildings: Building[]
  policies: Policy[]
}

export interface Building {
  id: number
  owner_id: number
  city_id: number
  street: string
  number: string
  construction_year: number | null
  building_type: BuildingType
  floors: number | null
  surface_area: string | null
  insured_value: string | number
  risk_indicator: RiskIndicator | null
}

export interface BuildingDetail extends Building {
  owner: Client
  city: City
}

export interface Broker {
  id: number
  broker_code: string
  name: string
  email: string | null
  phone: string | null
  status: BrokerStatus
  commission_percentage: string
}

export interface Currency {
  id: number
  code: string
  name: string
  exchange_rate_to_base: string
  is_active: boolean
}

export interface FeeConfiguration {
  id: number
  name: string
  fee_type: FeeType
  percentage: string
  effective_from: string | null
  effective_to: string | null
  is_active: boolean
}

export interface RiskFactor {
  id: number
  level: RiskFactorLevel
  reference_id: string
  adjustment_percentage: string
  is_active: boolean
}

export interface Policy {
  id: number
  policy_number: string
  status: PolicyStatus
  start_date: string
  end_date: string
  base_premium: string
  final_premium: string
  activated_at: string | null
  cancelled_at: string | null
  cancellation_reason: string | null
  created_at: string
  updated_at: string
}

export interface PolicyDetail extends Policy {
  client: Client
  building: Building
  broker: Broker
  currency: Currency
}

export interface PolicyCreate {
  client_id: number
  building_id: number
  broker_id: number
  currency_id: number
  base_premium: string
  start_date: string
  end_date: string
}

export interface PolicyPreview {
  base_premium: string
  fee_percentage: string
  risk_percentage: string
  broker_percentage: string
  total_percentage: string
  final_premium: string
}

export interface ReportRow {
  group_key: number
  group_name: string
  currency: string
  policy_count: number
  total_final_premium: string
  total_final_premium_in_base_currency: string
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
}
