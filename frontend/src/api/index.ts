import { del, get, getPage, post, put } from './client'
import type {
  Broker,
  Building,
  City,
  Client,
  ClientDetail,
  Country,
  County,
  Currency,
  FeeConfiguration,
  Policy,
  PolicyCreate,
  PolicyDetail,
  PolicyPreview,
  ReportRow,
  RiskFactor,
} from '../types'

const B = '/api/brokers'
const A = '/api/admin'

// Note: the API uses `page_size` everywhere except the policy list (`pageSize`).

export const geographyApi = {
  countries: () => getPage<Country>(`${B}/countries`, { page_size: 100 }),
  counties: (countryId: number) => getPage<County>(`${B}/countries/${countryId}/counties`, { page_size: 100 }),
  cities: (countyId: number) => getPage<City>(`${B}/counties/${countyId}/cities`, { page_size: 200 }),
  county: (id: number) => get<County & { country: Country }>(`${B}/counties/${id}`),
  city: (id: number) => get<City & { county: County & { country: Country } }>(`${B}/cities/${id}`),
}

export const clientsApi = {
  list: (q: { search?: string; page: number; pageSize: number }) => {
    const s = q.search?.trim()
    // Romanian CNP / CUI are numeric (CUI may start with "RO"): search them by identifier.
    const isIdentifier = !!s && /^(ro)?\d+$/i.test(s)
    return getPage<Client>(`${B}/clients`, {
      name: isIdentifier ? undefined : s,
      identifier: isIdentifier ? s : undefined,
      page: q.page,
      page_size: q.pageSize,
    })
  },
  get: (id: number) => get<ClientDetail>(`${B}/clients/${id}`),
  create: (body: Partial<Client>) => post<Client>(`${B}/clients`, body),
  update: (id: number, body: Partial<Client>) => put<Client>(`${B}/clients/${id}`, body),
  /** Also deletes the client's buildings; refused (409) once the client has policies. */
  remove: (id: number) => del(`${B}/clients/${id}`),
}

export const buildingsApi = {
  create: (clientId: number, body: Record<string, unknown>) =>
    post<Building>(`${B}/clients/${clientId}/buildings`, body),
  update: (id: number, body: Record<string, unknown>) => put<Building>(`${B}/buildings/${id}`, body),
  /** Refused (409) once the building has policies. */
  remove: (id: number) => del(`${B}/buildings/${id}`),
}

export const policiesApi = {
  list: (q: {
    clientId?: number
    status?: string
    startDate?: string
    endDate?: string
    page: number
    pageSize: number
  }) => getPage<Policy>(`${B}/policies`, q),
  get: (id: number) => get<PolicyDetail>(`${B}/policies/${id}`),
  preview: (body: PolicyCreate) => post<PolicyPreview>(`${B}/policies/preview`, body),
  create: (body: PolicyCreate) => post<Policy>(`${B}/policies`, body),
  activate: (id: number) => post<PolicyDetail>(`${B}/policies/${id}/activate`),
  cancel: (id: number, reason: string) => post<PolicyDetail>(`${B}/policies/${id}/cancel`, { reason }),
}

/** Admin metadata resources all share the same shape: list / create / update / activate / deactivate. */
function adminResource<T>(path: string) {
  return {
    list: (q: { page: number; pageSize: number }) =>
      getPage<T>(`${A}/${path}`, { page: q.page, page_size: q.pageSize }),
    create: (body: Record<string, unknown>) => post<T>(`${A}/${path}`, body),
    update: (id: number, body: Record<string, unknown>) => put<T>(`${A}/${path}/${id}`, body),
    activate: (id: number) => post<T>(`${A}/${path}/${id}/activate`),
    deactivate: (id: number) => post<T>(`${A}/${path}/${id}/deactivate`),
  }
}

export const brokersApi = adminResource<Broker>('brokers')
export const currenciesApi = {
  ...adminResource<Currency>('currencies'),
  active: () => get<Currency[]>(`${A}/currencies/active`),
}
export const feesApi = adminResource<FeeConfiguration>('fees')
export const riskFactorsApi = adminResource<RiskFactor>('risk-factors')

export type ReportGroup = 'country' | 'county' | 'city' | 'broker'

export const reportsApi = {
  policies: (
    group: ReportGroup,
    q: { from: string; to: string; status?: string; currency?: string; buildingType?: string },
  ) => get<ReportRow[]>(`${A}/reports/policies/by-${group}`, q),
}

export type AdminResource<T> = ReturnType<typeof adminResource<T>>
