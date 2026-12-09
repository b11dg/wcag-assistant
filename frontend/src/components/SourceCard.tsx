import type { UiStrings } from '../i18n/strings'
import type { Source } from '../types'

interface SourceCardProps {
  source: Source
  strings: UiStrings
}

export function SourceCard({ source, strings }: SourceCardProps) {
  return (
    <li className="source-card">
      <a href={source.url} target="_blank" rel="noreferrer">
        <span className="source-number">[{source.number}]</span>{' '}
        <span className="source-sc">{source.sc_id}</span> {source.sc_title}
        <span className="source-level"> · {source.level}</span>
        <span className="sr-only"> — {strings.openSource}</span>
      </a>
      <p className="source-section">{source.section}</p>
    </li>
  )
}
