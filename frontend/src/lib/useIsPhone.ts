import { useMediaQuery } from '@mantine/hooks'

/** True below Mantine's `sm` breakpoint (48em), read synchronously so the first render is right. */
export const useIsPhone = () => useMediaQuery('(max-width: 48em)', false, { getInitialValueInEffect: false })
