import { NativeSelect } from '@mantine/core'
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
      <NativeSelect
        id="interface-language"
        aria-label={label}
        value={locale}
        data={LANGUAGE_OPTIONS}
        size="sm"
        radius="md"
        onChange={(event) => onChange(event.currentTarget.value as Locale)}
      />
    </div>
  )
}
