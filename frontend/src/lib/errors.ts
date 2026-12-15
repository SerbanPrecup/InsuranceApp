import { ApiError } from '../api/client'

export function errorMessage(err: unknown, t: (k: string) => string): string {
  if (err instanceof ApiError) {
    if (err.status === 0) return t('errors.network')
    if (err.status === 404) return t('errors.notFound')
    if (err.status === 409 && 'policies' in err.fieldErrors) return t('errors.hasPolicies')
    return err.message
  }
  return String(err)
}
