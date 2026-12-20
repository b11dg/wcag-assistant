import { IconBrandGithub, IconExternalLink } from '@tabler/icons-react'
import { Anchor, Container, Group } from '@mantine/core'
import type { UiStrings } from '../i18n/strings'

interface FooterProps {
  strings: UiStrings
}

export function Footer({ strings }: FooterProps) {
  return (
    <footer className="site-footer">
      <Container size="lg" className="footer-inner">
        <p className="footer-copy">
          {strings.footerAttribution}{' '}
          <Anchor href="https://www.w3.org/TR/WCAG22/" target="_blank" rel="noreferrer">
            WCAG 2.2 (W3C)
            <IconExternalLink size={13} aria-hidden="true" />
          </Anchor>
        </p>
        <Group gap="md" wrap="wrap" className="footer-links">
          <Anchor href="https://github.com/b11dg/wcag-assistant" target="_blank" rel="noreferrer">
            <IconBrandGithub size={16} aria-hidden="true" />
            {strings.footerRepo}
          </Anchor>
        </Group>
      </Container>
    </footer>
  )
}
