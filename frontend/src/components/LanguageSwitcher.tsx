import { LANGUAGE_OPTIONS } from '../i18n/strings'
import type { Locale } from '../types'

interface LanguageSwitcherProps {
  locale: Locale
  label: string
  onChange: (locale: Locale) => void
}

export function LanguageSwitcher({ locale, label, onChange }: LanguageSwitcherProps) {
  return (
    <div className="language-switcher">
      <label htmlFor="interface-language">{label}</label>
      <div className="select-wrapper">
        <select
          id="interface-language"
          value={locale}
          onChange={(event) => onChange(event.target.value as Locale)}
        >
          {LANGUAGE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  )
}
