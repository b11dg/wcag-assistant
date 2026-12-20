import { IconSparkles } from '@tabler/icons-react'
import { useEffect, useRef } from 'react'
import type { UiStrings } from '../i18n/strings'
import type { ChatMessage } from '../types'
import { Message } from './Message'

interface MessageListProps {
  messages: ChatMessage[]
  strings: UiStrings
}

export function MessageList({ messages, strings }: MessageListProps) {
  const endRef = useRef<HTMLDivElement>(null)
  const stickToBottom = useRef(true)
  const previousCount = useRef(messages.length)

  useEffect(() => {
    const onScroll = () => {
      const doc = document.documentElement
      stickToBottom.current = window.innerHeight + window.scrollY >= doc.scrollHeight - 200
    }
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  useEffect(() => {
    const grew = messages.length > previousCount.current
    const streaming = messages.some((message) => message.status === 'streaming')
    if ((grew || streaming) && stickToBottom.current) {
      const target = endRef.current
      if (target && typeof target.scrollIntoView === 'function') {
        target.scrollIntoView({ block: 'end', behavior: 'auto' })
      }
    }
    previousCount.current = messages.length
  }, [messages])

  return (
    <section className="conversation" aria-labelledby="conversation-heading">
      <h2 id="conversation-heading" className="sr-only">
        {strings.conversationLabel}
      </h2>

      <div
        className="messages"
        role="log"
        aria-live="off"
        aria-relevant="additions"
      >
        {messages.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state-icon" aria-hidden="true">
              <IconSparkles size={26} />
            </span>
            <h3>{strings.emptyStateTitle}</h3>
            <p>{strings.emptyState}</p>
          </div>
        ) : (
          messages.map((message) => (
            <Message key={message.id} message={message} strings={strings} />
          ))
        )}
        <div ref={endRef} className="messages-end" aria-hidden="true" />
      </div>
    </section>
  )
}
