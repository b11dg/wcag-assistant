import { createTheme } from '@mantine/core'

export const theme = createTheme({
  primaryColor: 'brand',
  primaryShade: 7,
  defaultRadius: 'lg',
  fontFamily:
    "'Inter Variable', 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
  headings: {
    fontFamily: "'Manrope Variable', 'Manrope', system-ui, sans-serif",
    fontWeight: '800',
    sizes: {
      h1: { fontSize: 'clamp(2.15rem, 4.6vw, 3.6rem)', lineHeight: '1.08' },
      h2: { fontSize: 'clamp(1.65rem, 3vw, 2.35rem)', lineHeight: '1.15' },
      h3: { fontSize: '1.15rem', lineHeight: '1.3' },
    },
  },
  colors: {
    brand: [
      '#eef2ff',
      '#e0e7ff',
      '#c7d2fe',
      '#a5b4fc',
      '#818cf8',
      '#6366f1',
      '#4f46e5',
      '#4338ca',
      '#3730a3',
      '#312e81',
    ],
  },
  shadows: {
    xs: '0 1px 2px rgb(16 24 40 / 6%)',
    sm: '0 1px 3px rgb(16 24 40 / 8%), 0 1px 2px rgb(16 24 40 / 4%)',
    md: '0 4px 12px rgb(16 24 40 / 8%), 0 2px 4px rgb(16 24 40 / 4%)',
    lg: '0 12px 28px rgb(16 24 40 / 10%), 0 4px 10px rgb(16 24 40 / 5%)',
    xl: '0 24px 56px rgb(16 24 40 / 14%), 0 8px 18px rgb(16 24 40 / 6%)',
  },
})
