import type { Page } from '../types'

/**
 * Error thrown for any non-2xx response.
 * The Flask API answers with either {"errors": {field: [msg]}} or {"message": "..."}.
 */
export class ApiError extends Error {
  status: number
  fieldErrors: Record<string, string>

  constructor(status: number, message: string, fieldErrors: Record<string, string>) {
    super(message)
    this.status = status
    this.fieldErrors = fieldErrors
  }
}

type Query = Record<string, string | number | boolean | null | undefined>

function buildUrl(path: string, query?: Query): string {
  const params = new URLSearchParams()
  for (const [k, v] of Object.entries(query ?? {})) {
    if (v !== undefined && v !== null && v !== '') params.set(k, String(v))
  }
  const qs = params.toString()
  return qs ? `${path}?${qs}` : path
}

function flattenErrors(errors: unknown, prefix = ''): Record<string, string> {
  const out: Record<string, string> = {}
  if (Array.isArray(errors)) {
    out[prefix || '_'] = errors.map(String).join(' ')
  } else if (errors && typeof errors === 'object') {
    for (const [k, v] of Object.entries(errors)) {
      // webargs nests body errors under "json" / "query"
      const key = k === 'json' || k === 'query' ? prefix : prefix ? `${prefix}.${k}` : k
      Object.assign(out, flattenErrors(v, key))
    }
  } else if (errors !== undefined) {
    out[prefix || '_'] = String(errors)
  }
  return out
}

async function request(method: string, path: string, body?: unknown, query?: Query): Promise<Response> {
  let res: Response
  try {
    res = await fetch(buildUrl(path, query), {
      method,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'network', {})
  }

  if (!res.ok) {
    let data: { errors?: unknown; message?: string; field?: string; error?: string } = {}
    try {
      data = await res.json()
    } catch {
      /* empty body */
    }
    const fieldErrors = flattenErrors(data.errors)
    if (data.field && data.message) fieldErrors[data.field] = data.message
    const message = data.message ?? Object.values(fieldErrors)[0] ?? data.error ?? `HTTP ${res.status}`
    throw new ApiError(res.status, message, fieldErrors)
  }
  return res
}

export async function get<T>(path: string, query?: Query): Promise<T> {
  return (await request('GET', path, undefined, query)).json()
}

export async function getPage<T>(path: string, query?: Query): Promise<Page<T>> {
  const res = await request('GET', path, undefined, query)
  const items = (await res.json()) as T[]
  return {
    items,
    total: Number(res.headers.get('X-Total-Count') ?? items.length),
    page: Number(res.headers.get('X-Page') ?? 1),
    pageSize: Number(res.headers.get('X-Page-Size') ?? items.length),
  }
}

export async function post<T>(path: string, body?: unknown): Promise<T> {
  return (await request('POST', path, body)).json()
}

export async function del(path: string): Promise<void> {
  await request('DELETE', path)
}

export async function put<T>(path: string, body: unknown): Promise<T> {
  return (await request('PUT', path, body)).json()
}
