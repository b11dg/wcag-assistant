import type { UiStrings } from '../i18n/strings'
import { renderWithCitations } from '../lib/citations'
import type { ChatMessage } from '../types'
import { SourceList } from './SourceList'

interface MessageProps {
  message: ChatMessage
  strings: UiStrings
}

export function Message({ message, strings }: MessageProps) {
  const author = message.role === 'user' ? strings.you : strings.assistant
  const headingId = `${message.id}-author`

  return (
    <article className={`message message-${message.role}`} aria-labelledby={headingId}>
      <h3 id={headingId} className="message-author">
        {author}
      </h3>

      {message.status === 'streaming' && (
        <p className="streaming-indicator" aria-hidden="true">
          {strings.streamingStatus}…
        </p>
      )}

      {message.text && (
        <p className="message-text" lang={message.language}>
          {message.role === 'assistant'
            ? renderWithCitations(message.text, message.sources, strings)
            : message.text}
        </p>
      )}

      {message.status === 'error' && message.error && (
        <p className="message-error">{strings.errorPrefix(message.error)}</p>
      )}

      {message.status === 'stopped' && (
        <p className="message-stopped">{strings.generationStopped}</p>
      )}

      {message.status !== 'streaming' && message.sources.length > 0 && (
        <SourceList sources={message.sources} messageId={message.id} strings={strings} />
      )}
    </article>
  )
}
