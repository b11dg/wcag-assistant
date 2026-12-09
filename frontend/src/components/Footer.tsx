import type { UiStrings } from '../i18n/strings'

interface FooterProps {
  strings: UiStrings
}

export function Footer({ strings }: FooterProps) {
  return (
    <footer className="footer">
      <p>
        {strings.footerAttribution}{' '}
        <a href="https://www.w3.org/TR/WCAG22/" target="_blank" rel="noreferrer">
          WCAG 2.2
        </a>
        {' · '}
        <a
          href="https://github.com/b11dg/wcag-assistant"
          target="_blank"
          rel="noreferrer"
        >
          {strings.footerRepo}
        </a>
      </p>
    </footer>
  )
}
