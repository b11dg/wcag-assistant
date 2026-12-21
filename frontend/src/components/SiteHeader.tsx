import { IconArrowLeft, IconArrowRight, IconBrandGithub } from '@tabler/icons-react'
import { Button, Container, Group } from '@mantine/core'
import { Link } from 'react-router-dom'
import type { UiStrings } from '../i18n/strings'
import type { Locale } from '../types'
import { LanguageSwitcher } from './LanguageSwitcher'
import { Logo } from './Logo'

interface SiteHeaderProps {
  locale: Locale
  strings: UiStrings
  onLocaleChange: (locale: Locale) => void
  variant: 'landing' | 'chat'
}

export function SiteHeader({ locale, strings, onLocaleChange, variant }: SiteHeaderProps) {
  return (
    <header className="site-header">
      <Container size="lg" className="header-inner">
        <Logo label={strings.brandName} />

        {variant === 'landing' && (
          <nav className="header-nav">
            <a href="#features">{strings.landingNavFeatures}</a>
            <a href="#how">{strings.landingNavHow}</a>
            <a href="#examples">{strings.landingNavExamples}</a>
            <Link to="/audit">{strings.landingNavAudit}</Link>
          </nav>
        )}

        <Group gap="sm" wrap="wrap" className="header-actions">
          <LanguageSwitcher locale={locale} label={strings.languageLabel} onChange={onLocaleChange} />
          {variant === 'landing' ? (
            <Button
              component={Link}
              to="/chat"
              radius="xl"
              rightSection={<IconArrowRight size={16} />}
              className="header-cta"
            >
              {strings.openChat}
            </Button>
          ) : (
            <Group gap={4} wrap="nowrap" className="header-chat-actions">
              <Button
                component="a"
                href="https://github.com/b11dg/wcag-assistant"
                target="_blank"
                rel="noreferrer"
                variant="subtle"
                color="gray"
                radius="xl"
                leftSection={<IconBrandGithub size={17} />}
                className="header-icon-button"
              >
                GitHub
              </Button>
              <Button
                component={Link}
                to="/"
                variant="default"
                radius="xl"
                leftSection={<IconArrowLeft size={16} />}
              >
                {strings.backHome}
              </Button>
            </Group>
          )}
        </Group>
      </Container>
    </header>
  )
}
