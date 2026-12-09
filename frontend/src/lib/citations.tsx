import { Fragment, type ReactNode } from 'react'
import type { UiStrings } from '../i18n/strings'
import type { Source } from '../types'

const CITATION = /^\[(\d+)\]$/

export function renderWithCitations(
  text: string,
  sources: Source[],
  strings: UiStrings,
): ReactNode[] {
  const byNumber = new Map(sources.map((source) => [source.number, source]))

  return text.split(/(\[\d+\])/g).map((part, index) => {
    const match = CITATION.exec(part)
    if (!match) return <Fragment key={index}>{part}</Fragment>

    const source = byNumber.get(Number(match[1]))
    if (!source) return <Fragment key={index}>{part}</Fragment>

    return (
      <a
        key={index}
        className="citation"
        href={source.url}
        target="_blank"
        rel="noreferrer"
        aria-label={strings.sourceLabel(source.number, source.sc_id, source.sc_title, source.level)}
      >
        {part}
      </a>
    )
  })
}
