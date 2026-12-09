import { useEffect, useRef } from 'react'
import type { UiStrings } from '../i18n/strings'
import type { ChatMessage } from '../types'
import { Message } from './Message'

interface MessageListProps {
  messages: ChatMessage[]
  strings: UiStrings
}

export function MessageList({ messages, strings }: MessageListProps) {
  const logRef = useRef<HTMLDivElement>(null)
  const stickToBottom = useRef(true)

  useEffect(() => {
    const node = logRef.current
    if (node && stickToBottom.current) node.scrollTop = node.scrollHeight
  }, [messages])

  return (
    <section className="conversation" aria-labelledby="conversation-heading">
      <h2 id="conversation-heading" className="sr-only">
        {strings.conversationLabel}
      </h2>

      {messages.length === 0 && <p className="empty-state">{strings.emptyState}</p>}

      <div
        className="messages"
        role="log"
        aria-live="off"
        aria-relevant="additions"
        ref={logRef}
        onScroll={(event) => {
          const node = event.currentTarget
          stickToBottom.current =
            node.scrollHeight - node.scrollTop - node.clientHeight < 48
        }}
      >
        {messages.map((message) => (
          <Message key={message.id} message={message} strings={strings} />
        ))}
      </div>
    </section>
  )
}
