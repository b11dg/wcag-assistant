import { IconAccessible, IconUser } from '@tabler/icons-react'
import type { UiStrings } from '../i18n/strings'
import { renderWithCitations } from '../lib/citations'
import type { ChatMessage } from '../types'
import { SourceList } from './SourceList'

interface MessageProps {
  message: ChatMessage
  strings: UiStrings
}

export function Message({ message, strings }: MessageProps) {
  const isUser = message.role === 'user'
  const author = isUser ? strings.you : strings.assistant
  const headingId = `${message.id}-author`

  return (
    <article className={`message message-${message.role}`} aria-labelledby={headingId}>
      <div className="message-avatar" aria-hidden="true">
        {isUser ? <IconUser size={18} /> : <IconAccessible size={18} />}
      </div>

      <div className="message-body">
        <div className="message-head">
          <h3 id={headingId} className="message-author">
            {author}
          </h3>
          {message.status === 'streaming' && (
            <p className="streaming-indicator" aria-hidden="true">
              <span className="typing-dots">
                <span />
                <span />
                <span />
              </span>
              {strings.streamingStatus}…
            </p>
          )}
        </div>

        {message.text && (
          <p className="message-text" lang={message.language}>
            {isUser
              ? message.text
              : renderWithCitations(message.text, message.sources, strings)}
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
      </div>
    </article>
  )
}
