import { IconBooks } from '@tabler/icons-react'
import type { UiStrings } from '../i18n/strings'
import type { Source } from '../types'
import { SourceCard } from './SourceCard'

interface SourceListProps {
  sources: Source[]
  messageId: string
  strings: UiStrings
}

export function SourceList({ sources, messageId, strings }: SourceListProps) {
  const headingId = `${messageId}-sources`
  return (
    <section className="sources" aria-labelledby={headingId}>
      <h4 id={headingId} className="sources-title">
        <IconBooks size={15} aria-hidden="true" />
        {strings.sourcesTitle}
      </h4>
      <ul className="source-list">
        {sources.map((source) => (
          <SourceCard key={`${source.number}-${source.chunk_id}`} source={source} strings={strings} />
        ))}
      </ul>
    </section>
  )
}
