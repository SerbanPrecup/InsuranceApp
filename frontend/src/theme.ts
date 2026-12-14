import { createTheme, type CSSVariablesResolver, type MantineColorsTuple } from '@mantine/core'

/**
 * Visual world: a 1930s Bucharest modernist block.
 *   petrol — the painted steel of the window frames: the shell, primary actions
 *   brass  — door hardware: the one signature accent (selection, the premium's roof line)
 *   ground — lime render: the light work surface
 * Night mode keeps the same materials in shadow: green-black slate instead of neutral gray.
 */
const petrol: MantineColorsTuple = [
  '#E8F1EE',
  '#CFE2DB',
  '#A3C8BB',
  '#74AD9A',
  '#4D937E',
  '#357F6A',
  '#1E6A58',
  '#1E5A4F', // light-mode filled: white text 8:1
  '#17463E',
  '#16302B', // the rail
]

const brass: MantineColorsTuple = [
  '#FBF5E6',
  '#F3E6C2',
  '#E8D196',
  '#DCBA68',
  '#D2A94C',
  '#C79A3B',
  '#B0852C',
  '#8F6A1F',
  '#6E5118',
  '#4E3910',
]

/**
 * Night palette. Mantine uses these shades in dark mode as:
 *   0 text · 2 dimmed · 4 borders · 5 hover · 6 inputs · 7 cards · 8 page · 9 rail
 * Dimmed text on cards ≈ 6.2:1, main text ≈ 12.9:1.
 */
const dark: MantineColorsTuple = [
  '#E3EAE7',
  '#C2CEC9',
  '#97A6A0',
  '#7E8E88',
  '#3A4843',
  '#2C3935',
  '#222E2A',
  '#1A2522',
  '#121B19',
  '#0B1210',
]

const HEADINGS = 'Jost, "Segoe UI", system-ui, sans-serif'

export const theme = createTheme({
  primaryColor: 'petrol',
  // White on petrol-7 is 8:1; on petrol-5 (night) 4.8:1.
  primaryShade: { light: 7, dark: 5 },
  colors: { petrol, brass, dark },
  defaultRadius: 'md',
  radius: { xs: '4px', sm: '6px', md: '10px', lg: '16px', xl: '28px' },
  fontFamily: 'Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
  fontFamilyMonospace: 'ui-monospace, "Cascadia Mono", Consolas, monospace',
  headings: {
    fontFamily: HEADINGS,
    fontWeight: '600',
    sizes: {
      h1: { fontSize: '2.25rem', lineHeight: '1.1' },
      h2: { fontSize: '1.875rem', lineHeight: '1.15' },
      h3: { fontSize: '1.25rem', lineHeight: '1.25' },
      h4: { fontSize: '1.0625rem', lineHeight: '1.3' },
    },
  },
  components: {
    Button: { defaultProps: { radius: 'xl' } },
    Card: { defaultProps: { radius: 'lg', withBorder: true } },
    Paper: { defaultProps: { radius: 'lg' } },
    Badge: { defaultProps: { radius: 'xl' } },
    SegmentedControl: { defaultProps: { radius: 'xl' } },
    Modal: { defaultProps: { radius: 'lg', centered: true } },
    Tabs: { defaultProps: { color: 'brass' } },
  },
})

/** Ground, card, rail and text tokens per scheme (they must go through Mantine to take precedence). */
export const cssVariablesResolver: CSSVariablesResolver = () => ({
  variables: {
    '--app-rail': 'var(--mantine-color-petrol-9)',
    '--app-rail-text': '#C9D6D1',
    '--app-rail-muted': '#8FA79F',
    '--app-rail-active': 'var(--mantine-color-petrol-7)',
    '--app-rail-strong': '#fff',
    '--app-rail-hover': 'rgba(255, 255, 255, 0.06)',
    '--app-rail-divider': 'rgba(255, 255, 255, 0.08)',
    '--app-rail-recess': 'rgba(0, 0, 0, 0.22)',
    '--app-headings': HEADINGS,
  },
  light: {
    '--mantine-color-body': '#FFFFFF',
    '--app-ground': '#F2F3F1',
    '--app-line': '#DADDD8',
    '--app-line-soft': '#ECEEEA',
    '--mantine-color-default-border': '#DADDD8',
    '--mantine-color-dimmed': '#56635F',
    '--mantine-color-placeholder': '#6B7773',
    '--mantine-color-text': '#1A1D1F',
  },
  dark: {
    '--app-rail': 'var(--mantine-color-dark-9)',
    '--app-rail-active': 'var(--mantine-color-petrol-8)',
    '--app-ground': 'var(--mantine-color-dark-8)',
    '--app-line': 'var(--mantine-color-dark-4)',
    '--app-line-soft': 'var(--mantine-color-dark-5)',
    '--mantine-color-body': 'var(--mantine-color-dark-7)',
    '--mantine-color-placeholder': 'var(--mantine-color-dark-2)',
    '--mantine-color-anchor': 'var(--mantine-color-petrol-2)',
    '--mantine-color-petrol-light-color': 'var(--mantine-color-petrol-2)',
    '--mantine-color-petrol-light': 'rgba(77, 147, 126, 0.18)',
    '--mantine-color-petrol-light-hover': 'rgba(77, 147, 126, 0.26)',
  },
})
