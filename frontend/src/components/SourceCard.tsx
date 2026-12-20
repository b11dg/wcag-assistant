import { IconExternalLink } from '@tabler/icons-react'
import type { UiStrings } from '../i18n/strings'
import type { Source } from '../types'

interface SourceCardProps {
  source: Source
  strings: UiStrings
}

export function SourceCard({ source, strings }: SourceCardProps) {
  return (
    <li className="source-card">
      <a
        href={source.url}
        target="_blank"
        rel="noreferrer"
        aria-label={`${strings.sourceLabel(source.number, source.sc_id, source.sc_title, source.level)} — ${strings.openSource}`}
      >
        <span className="source-number" aria-hidden="true">
          {source.number}
        </span>
        <span className="source-main">
          <span className="source-line">
            <span className="source-sc">{source.sc_id}</span> {source.sc_title}
          </span>
          <span className="source-section">{source.section}</span>
        </span>
        <span className={`source-level source-level-${source.level.toLowerCase()}`}>
          {source.level}
        </span>
        <IconExternalLink size={15} className="source-ext" aria-hidden="true" />
      </a>
    </li>
  )
}
