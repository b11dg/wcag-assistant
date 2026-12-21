import {
  IconCircleCheck,
  IconCode,
  IconSearch,
  IconShieldCheck,
} from '@tabler/icons-react'
import { Badge, Button, Container, Textarea } from '@mantine/core'
import { useEffect, useState, type FormEvent } from 'react'
import { Footer } from '../components/Footer'
import { SiteHeader } from '../components/SiteHeader'
import { SourceList } from '../components/SourceList'
import type { UiStrings } from '../i18n/strings'
import { AuditApiError, runAudit, type AuditReport, type AuditViolation } from '../lib/audit'
import { renderWithCitations } from '../lib/citations'
import type { Locale } from '../types'

const MAX_HTML = 12000

interface AuditPageProps {
  locale: Locale
  strings: UiStrings
  onLocaleChange: (locale: Locale) => void
}

function ViolationCard({
  violation,
  strings,
}: {
  violation: AuditViolation
  strings: UiStrings
}) {
  const sources = violation.sources
  return (
    <li className="audit-card">
      <div className="audit-card-head">
        <span className={`impact-badge impact-${violation.impact}`}>
          {strings.auditImpactLabel(violation.impact)}
        </span>
        <code className="audit-rule">{violation.rule_id}</code>
        {violation.sc_ids.map((scId) => (
          <span key={scId} className="sc-chip">
            {scId}
          </span>
        ))}
      </div>

      <h3 className="audit-card-title">{violation.help || violation.rule_id}</h3>
      {violation.description && <p className="audit-description">{violation.description}</p>}

      {violation.nodes.length > 0 && (
        <div className="audit-block">
          <h4>{strings.auditSelectors}</h4>
          <ul className="audit-nodes">
            {violation.nodes.map((node, index) => (
              <li key={`${node.target}-${index}`}>
                <code className="audit-selector">{node.target}</code>
                {node.html && <pre className="audit-node-html">{node.html}</pre>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {violation.refused ? (
        <p className="message-stopped">{violation.explanation}</p>
      ) : (
        <>
          {violation.error && <p className="message-error">{violation.error}</p>}
          {violation.explanation && (
            <div className="audit-block">
              <h4>{strings.auditWhatWrong}</h4>
              <p className="message-text">
                {renderWithCitations(violation.explanation, sources, strings)}
              </p>
            </div>
          )}
          {violation.fix && (
            <div className="audit-block">
              <h4>{strings.auditHowFix}</h4>
              <p className="message-text">{renderWithCitations(violation.fix, sources, strings)}</p>
            </div>
          )}
          {sources.length > 0 && (
            <SourceList
              sources={sources}
              messageId={`audit-${violation.rule_id}`}
              strings={strings}
            />
          )}
        </>
      )}
    </li>
  )
}

export function AuditPage({ locale, strings, onLocaleChange }: AuditPageProps) {
  const [html, setHtml] = useState('')
  const [report, setReport] = useState<AuditReport | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [liveMessage, setLiveMessage] = useState('')

  useEffect(() => {
    document.title = `${strings.auditTitle} — ${strings.brandName}`
  }, [strings.auditTitle, strings.brandName])

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (!html.trim() || loading) return
    setLoading(true)
    setError('')
    setReport(null)
    setLiveMessage(strings.auditRunning)
    try {
      const result = await runAudit(html)
      setReport(result)
      setLiveMessage(
        result.violations.length === 0
          ? strings.auditNoViolationsTitle
          : strings.auditCount(result.violations.length),
      )
    } catch (caught) {
      const message = caught instanceof AuditApiError ? caught.message : strings.auditErrorGeneric
      setError(message)
      setLiveMessage(strings.errorPrefix(message))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page audit-page">
      <SiteHeader
        locale={locale}
        strings={strings}
        onLocaleChange={onLocaleChange}
        variant="chat"
      />

      <main id="main" className="chat-main">
        <Container size="lg" className="chat-container">
          <div className="chat-intro">
            <Badge
              variant="light"
              color="brand"
              radius="xl"
              leftSection={<IconCode size={14} aria-hidden="true" />}
            >
              {strings.auditBadge}
            </Badge>
            <h1>{strings.auditTitle}</h1>
            <p>{strings.auditLead}</p>
          </div>

          <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">
            {liveMessage}
          </p>

          <div className="audit-layout">
            <form className="audit-form composer" aria-busy={loading} onSubmit={handleSubmit}>
              <Textarea
                id="html-snippet"
                label={strings.auditHtmlLabel}
                value={html}
                maxLength={MAX_HTML}
                placeholder={strings.auditHtmlPlaceholder}
                aria-describedby="html-hint html-count"
                autosize
                minRows={10}
                maxRows={22}
                radius="lg"
                size="md"
                className="audit-textarea-wrap"
                classNames={{ input: 'composer-input audit-textarea' }}
                onChange={(event) => setHtml(event.currentTarget.value)}
              />
              <p id="html-hint" className="hint">
                {strings.auditHtmlHint}
              </p>
              <div className="composer-actions">
                <p id="html-count" className="counter" aria-live="off">
                  {strings.auditCharCount(html.length, MAX_HTML)}
                </p>
                <div className="composer-buttons">
                  <Button
                    type="button"
                    variant="default"
                    radius="xl"
                    disabled={loading}
                    onClick={() => setHtml(strings.auditExampleHtml)}
                  >
                    {strings.auditInsertExample}
                  </Button>
                  <Button
                    type="submit"
                    radius="xl"
                    disabled={!html.trim() || loading}
                    leftSection={
                      loading ? (
                        <span className="btn-spinner" aria-hidden="true" />
                      ) : (
                        <IconShieldCheck size={16} aria-hidden="true" />
                      )
                    }
                    className="btn-primary-glow"
                  >
                    {loading ? strings.auditRunning : strings.auditRun}
                  </Button>
                </div>
              </div>
            </form>

            <section
              className="audit-results"
              aria-labelledby="audit-results-heading"
              aria-busy={loading}
            >
              <h2 id="audit-results-heading">{strings.auditResultsTitle}</h2>

              {error && <p className="message-error">{error}</p>}

              {loading && (
                <div className="audit-loading">
                  <div className="empty-state audit-loading-card">
                    <span className="empty-state-icon audit-pulse" aria-hidden="true">
                      <IconSearch size={24} />
                    </span>
                    <p className="audit-loading-text">
                      <span className="typing-dots" aria-hidden="true">
                        <span />
                        <span />
                        <span />
                      </span>
                      {strings.auditRunning}
                    </p>
                    <p className="hint">{strings.auditLoadingHint}</p>
                  </div>
                  <div className="audit-skeleton" aria-hidden="true">
                    <div className="skeleton-card">
                      <div className="skeleton-line skeleton-badge" />
                      <div className="skeleton-line skeleton-title" />
                      <div className="skeleton-line" />
                      <div className="skeleton-line skeleton-short" />
                    </div>
                    <div className="skeleton-card">
                      <div className="skeleton-line skeleton-badge" />
                      <div className="skeleton-line skeleton-title" />
                      <div className="skeleton-line skeleton-short" />
                    </div>
                  </div>
                </div>
              )}

              {!loading && !report && !error && (
                <div className="empty-state">
                  <span className="empty-state-icon" aria-hidden="true">
                    <IconCode size={24} />
                  </span>
                  <p>{strings.auditEmptyHint}</p>
                </div>
              )}

              {!loading && report && report.violations.length === 0 && (
                <div className="empty-state audit-success">
                  <span className="empty-state-icon" aria-hidden="true">
                    <IconCircleCheck size={24} />
                  </span>
                  <h3>{strings.auditNoViolationsTitle}</h3>
                  <p>{strings.auditNoViolationsBody}</p>
                </div>
              )}

              {!loading && report && report.violations.length > 0 && (
                <div className="audit-report">
                  <p className="audit-summary">{strings.auditCount(report.violations.length)}</p>
                  <ul className="audit-list">
                    {report.violations.map((violation) => (
                      <ViolationCard
                        key={violation.rule_id}
                        violation={violation}
                        strings={strings}
                      />
                    ))}
                  </ul>
                </div>
              )}
            </section>
          </div>
        </Container>
      </main>

      <Footer strings={strings} />
    </div>
  )
}
