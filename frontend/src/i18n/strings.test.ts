import { describe, expect, it } from 'vitest'
import { getStrings, htmlLang, LANGUAGE_OPTIONS } from './strings'
import type { Locale } from '../types'

const LOCALES: Locale[] = ['ru', 'ua', 'en']

describe('i18n dictionaries', () => {
  it('have the same keys in every locale', () => {
    const [base, ...rest] = LOCALES.map((locale) => Object.keys(getStrings(locale)).sort())
    expect(base).toBeDefined()
    for (const keys of rest) expect(keys).toEqual(base)
  })

  it('provide four example questions per locale', () => {
    for (const locale of LOCALES) {
      expect(getStrings(locale).examples).toHaveLength(4)
    }
  })

  it('expose all interface languages', () => {
    expect(LANGUAGE_OPTIONS.map((option) => option.value)).toEqual(LOCALES)
  })

  it('maps the internal ua locale to the BCP-47 uk tag', () => {
    expect(htmlLang('ua')).toBe('uk')
    expect(htmlLang('ru')).toBe('ru')
    expect(htmlLang('en')).toBe('en')
  })
})
