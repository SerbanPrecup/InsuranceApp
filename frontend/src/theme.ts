import { createTheme, type CSSVariablesResolver, type MantineColorsTuple } from '@mantine/core'

/**
 * Night-mode palette: slate-blue instead of Mantine's neutral grays.
 * Mantine uses these shades in dark mode as:
 *   0 text · 2 dimmed text · 4 borders · 5 hover · 6 inputs · 7 cards/header · 8 page background
 * Contrast on cards (shade 7): main text ≈ 13:1, dimmed text ≈ 6.2:1 (WCAG AA needs ≥ 4.5).
 */
const dark: MantineColorsTuple = [
  '#E4E8F1',
  '#C3CAD8',
  '#98A2B8',
  '#6C7690',
  '#3F4860',
  '#343C52',
  '#262D40',
  '#1B2232',
  '#131929',
  '#0C111D',
]

export const theme = createTheme({
  primaryColor: 'blue',
  // Filled buttons in night mode use blue-8: white text on it is 5:1 (blue-7 would be only 4.2:1).
  primaryShade: { light: 6, dark: 8 },
  colors: { dark },
  defaultRadius: 'md',
  fontFamily: 'Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif',
})

/** Night-mode CSS variable overrides (they must go through Mantine to take precedence). */
export const cssVariablesResolver: CSSVariablesResolver = () => ({
  variables: {},
  light: {},
  dark: {
    // Links and accent text: a softer, brighter blue (8:1 on cards).
    '--mantine-color-anchor': 'var(--mantine-color-blue-3)',
    '--mantine-color-blue-light-color': 'var(--mantine-color-blue-3)',
    // Tinted backgrounds a bit stronger, so selected / highlighted areas stand out on slate.
    '--mantine-color-blue-light': 'rgba(77, 171, 247, 0.16)',
    '--mantine-color-blue-light-hover': 'rgba(77, 171, 247, 0.22)',
  },
})
