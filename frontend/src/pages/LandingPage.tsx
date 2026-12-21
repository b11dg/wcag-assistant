import {
  IconAccessible,
  IconArrowRight,
  IconBook2,
  IconChevronDown,
  IconCode,
  IconExternalLink,
  IconLanguage,
  IconListCheck,
  IconSearch,
  IconShieldCheck,
  IconSparkles,
  IconUser,
} from '@tabler/icons-react'
import {
  Badge,
  Button,
  Container,
  Group,
  Paper,
  SimpleGrid,
  Text,
  ThemeIcon,
  Title,
} from '@mantine/core'
import { useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ExampleQuestions } from '../components/ExampleQuestions'
import { Footer } from '../components/Footer'
import { SiteHeader } from '../components/SiteHeader'
import type { UiStrings } from '../i18n/strings'
import type { Locale } from '../types'

const FEATURE_ICONS = [
  IconBook2,
  IconListCheck,
  IconLanguage,
  IconSearch,
  IconShieldCheck,
  IconCode,
]

const FEATURE_COLORS = ['brand', 'teal', 'violet', 'indigo', 'green', 'grape']

interface LandingPageProps {
  locale: Locale
  strings: UiStrings
  onLocaleChange: (locale: Locale) => void
}

export function LandingPage({ locale, strings, onLocaleChange }: LandingPageProps) {
  const navigate = useNavigate()

  useEffect(() => {
    document.title = `${strings.brandName} — ${strings.landingTitle}`
  }, [strings])

  useEffect(() => {
    const elements = Array.from(document.querySelectorAll<HTMLElement>('[data-reveal]'))
    if (typeof IntersectionObserver === 'undefined') {
      elements.forEach((element) => element.classList.add('is-revealed'))
      return
    }
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-revealed')
            observer.unobserve(entry.target)
          }
        })
      },
      { threshold: 0.08, rootMargin: '0px 0px -8% 0px' },
    )
    elements.forEach((element) => observer.observe(element))
    return () => observer.disconnect()
  }, [])

  const openExample = (question: string) => {
    navigate(`/chat?q=${encodeURIComponent(question)}`)
  }

  return (
    <div className="page landing-page">
      <SiteHeader
        locale={locale}
        strings={strings}
        onLocaleChange={onLocaleChange}
        variant="landing"
      />

      <main id="main">
        <section className="hero">
          <div className="hero-glow hero-glow-a" aria-hidden="true" />
          <div className="hero-glow hero-glow-b" aria-hidden="true" />

          <Container size="lg" className="hero-inner">
            <div className="hero-copy">
              <Badge
                variant="light"
                color="brand"
                size="lg"
                radius="xl"
                leftSection={<IconSparkles size={15} aria-hidden="true" />}
                className="hero-badge"
              >
                {strings.landingBadge}
              </Badge>

              <h1 className="hero-title">{strings.landingTitle}</h1>
              <p className="hero-lead">{strings.landingLead}</p>

              <Group gap="md" wrap="wrap" className="hero-actions">
                <Button
                  component={Link}
                  to="/chat"
                  size="lg"
                  radius="xl"
                  rightSection={<IconArrowRight size={18} aria-hidden="true" />}
                  className="btn-primary-glow"
                >
                  {strings.landingPrimaryCta}
                </Button>
                <Button
                  component="a"
                  href="#how"
                  size="lg"
                  radius="xl"
                  variant="default"
                  leftSection={<IconChevronDown size={18} aria-hidden="true" />}
                >
                  {strings.landingSecondaryCta}
                </Button>
              </Group>

              <ul className="hero-stats">
                {strings.landingStats.map((stat) => (
                  <li key={stat.label} className="hero-stat">
                    <span className="hero-stat-value">{stat.value}</span>
                    <span className="hero-stat-label">{stat.label}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="hero-visual" aria-hidden="true">
              <div className="preview-window">
                <div className="preview-bar">
                  <span className="preview-dots">
                    <span />
                    <span />
                    <span />
                  </span>
                  <span className="preview-url">{strings.brandName}</span>
                </div>
                <div className="preview-body">
                  <div className="preview-user">
                    <span className="preview-avatar preview-avatar-user">
                      <IconUser size={16} />
                    </span>
                    <p>{strings.landingPreviewQuestion}</p>
                  </div>
                  <div className="preview-assistant">
                    <div className="preview-assistant-head">
                      <span className="preview-avatar preview-avatar-bot">
                        <IconAccessible size={16} />
                      </span>
                      <span>{strings.assistant}</span>
                    </div>
                    <p className="preview-answer">
                      {strings.landingPreviewAnswer}{' '}
                      <span className="preview-citation">[1]</span>
                    </p>
                    <div className="preview-source">
                      <span className="preview-source-level">AA</span>
                      <span>{strings.landingPreviewSource}</span>
                      <IconExternalLink size={14} />
                    </div>
                  </div>
                </div>
              </div>

              <div className="preview-float preview-float-a">
                <IconShieldCheck size={18} />
                <span>W3C · WCAG 2.2</span>
              </div>
              <div className="preview-float preview-float-b">
                <IconSparkles size={18} />
                <span>RU · UA · EN</span>
              </div>
            </div>
          </Container>
        </section>

        <section id="features" className="section" aria-labelledby="features-heading">
          <Container size="lg">
            <div className="section-head" data-reveal>
              <h2 id="features-heading">{strings.landingFeaturesTitle}</h2>
              <p>{strings.landingFeaturesLead}</p>
            </div>
            <div data-reveal>
            <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} spacing="lg">
              {strings.landingFeatures.map((feature, index) => {
                const Icon = FEATURE_ICONS[index % FEATURE_ICONS.length]
                return (
                  <Paper key={feature.title} withBorder radius="xl" p="xl" shadow="sm" className="feature-card">
                    <ThemeIcon
                      size={46}
                      radius="xl"
                      variant="light"
                      color={FEATURE_COLORS[index % FEATURE_COLORS.length]}
                      className="feature-icon"
                    >
                      <Icon size={23} aria-hidden="true" />
                    </ThemeIcon>
                    <Title order={3} className="feature-title">
                      {feature.title}
                    </Title>
                    <Text className="feature-body">{feature.body}</Text>
                  </Paper>
                )
              })}
            </SimpleGrid>
            </div>
          </Container>
        </section>

        <section id="how" className="section section-soft" aria-labelledby="how-heading">
          <Container size="lg">
            <div className="section-head" data-reveal>
              <h2 id="how-heading">{strings.landingHowTitle}</h2>
              <p>{strings.landingHowLead}</p>
            </div>
            <ol className="steps-list" data-reveal>
              {strings.landingHowSteps.map((step, index) => (
                <li key={step.title} className="step-card">
                  <span className="step-number" aria-hidden="true">
                    {index + 1}
                  </span>
                  <h3>{step.title}</h3>
                  <p>{step.body}</p>
                </li>
              ))}
            </ol>
          </Container>
        </section>

        <section
          className="section audit-promo-section"
          aria-labelledby="audit-promo-heading"
        >
          <Container size="lg">
            <div className="audit-promo" data-reveal>
              <span className="audit-promo-icon" aria-hidden="true">
                <IconCode size={26} />
              </span>
              <div className="audit-promo-copy">
                <h2 id="audit-promo-heading">{strings.auditPromoTitle}</h2>
                <p>{strings.auditPromoBody}</p>
              </div>
              <Button
                component={Link}
                to="/audit"
                size="lg"
                radius="xl"
                variant="default"
                rightSection={<IconArrowRight size={18} aria-hidden="true" />}
              >
                {strings.auditPromoButton}
              </Button>
            </div>
          </Container>
        </section>

        <section id="examples" className="section" aria-labelledby="landing-examples-heading">
          <Container size="lg">
            <div className="section-head" data-reveal>
              <h2 id="landing-examples-heading">{strings.landingExamplesTitle}</h2>
              <p>{strings.landingExamplesLead}</p>
            </div>
            <Paper withBorder radius="xl" p="xl" shadow="sm" className="landing-examples-card" data-reveal>
              <ExampleQuestions strings={strings} onSelect={openExample} heading={null} />
            </Paper>
          </Container>
        </section>

        <section className="landing-cta" aria-labelledby="cta-heading">
          <Container size="lg">
            <div className="cta-panel" data-reveal>
              <div className="cta-copy">
                <h2 id="cta-heading">{strings.landingCtaTitle}</h2>
                <p>{strings.landingCtaBody}</p>
                <p className="cta-note">{strings.landingCtaNote}</p>
              </div>
              <Button
                component={Link}
                to="/chat"
                size="xl"
                radius="xl"
                rightSection={<IconArrowRight size={20} aria-hidden="true" />}
                className="btn-primary-glow"
              >
                {strings.openChat}
              </Button>
            </div>
          </Container>
        </section>
      </main>

      <Footer strings={strings} />
    </div>
  )
}
