import type { PolicyStatus } from '../types'

/** One colour per policy status, shared by badges and hints. */
export const STATUS_COLORS: Record<PolicyStatus, string> = {
  draft: 'gray',
  active: 'petrol',
  cancelled: 'red',
  expired: 'brass',
}
