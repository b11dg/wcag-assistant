import { IconPlus, IconSparkles } from '@tabler/icons-react'
import { Badge, Button, Container } from '@mantine/core'
import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ChatPanel } from '../components/ChatPanel'
import { ExampleQuestions } from '../components/ExampleQuestions'
import { Footer } from '../components/Footer'
import { SiteHeader } from '../components/SiteHeader'
import type { UiStrings } from '../i18n/strings'
import { ApiError, streamChat } from '../lib/sse'
import type { ChatMessage, Locale } from '../types'

const MAX_QUESTION = 500

function nextId(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID()
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

type MessagePatch = Partial<ChatMessage> | ((message: ChatMessage) => Partial<ChatMessage>)

interface ChatPageProps {
  locale: Locale
  strings: UiStrings
  onLocaleChange: (locale: Locale) => void
}

export function ChatPage({ locale, strings, onLocaleChange }: ChatPageProps) {
  const [searchParams] = useSearchParams()
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [draft, setDraft] = useState(() => searchParams.get('q') ?? '')
  const [streaming, setStreaming] = useState(false)
  const [liveMessage, setLiveMessage] = useState('')
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    document.title = strings.appTitle
  }, [strings.appTitle])

  const patchAssistant = (id: string, patch: MessagePatch) => {
    setMessages((current) =>
      current.map((message) => {
        if (message.id !== id) return message
        const update = typeof patch === 'function' ? patch(message) : patch
        return { ...message, ...update }
      }),
    )
  }

  const handleSubmit = async () => {
    const question = draft.trim()
    if (!question || streaming) return

    const assistantId = nextId()
    const userMessage: ChatMessage = {
      id: nextId(),
      role: 'user',
      text: question,
      sources: [],
      status: 'done',
    }
    const assistantMessage: ChatMessage = {
      id: assistantId,
      role: 'assistant',
      text: '',
      sources: [],
      status: 'streaming',
    }

    setMessages((current) => [...current, userMessage, assistantMessage])
    setDraft('')
    setLiveMessage('')
    setStreaming(true)

    const controller = new AbortController()
    abortRef.current = controller

    try {
      await streamChat(question, {
        signal: controller.signal,
        onEvent: (event) => {
          if (event.type === 'retrieval') {
            patchAssistant(assistantId, { sources: event.sources })
          } else if (event.type === 'token') {
            patchAssistant(assistantId, (message) => ({ text: message.text + event.text }))
          } else if (event.type === 'final') {
            patchAssistant(assistantId, {
              text: event.text,
              sources: event.sources,
              language: event.language,
              status: event.refused ? 'refused' : 'done',
            })
            setLiveMessage(
              event.refused ? strings.answerRefused : strings.answerReady(event.sources.length),
            )
          } else if (event.type === 'error') {
            patchAssistant(assistantId, { status: 'error', error: event.message })
            setLiveMessage(strings.errorPrefix(event.message))
          }
        },
      })
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') {
        patchAssistant(assistantId, { status: 'stopped' })
        setLiveMessage(strings.generationStopped)
      } else {
        const message = error instanceof ApiError ? error.message : strings.errorGeneric
        patchAssistant(assistantId, { status: 'error', error: message })
        setLiveMessage(strings.errorPrefix(message))
      }
    } finally {
      setStreaming(false)
      abortRef.current = null
    }
  }

  const handleStop = () => {
    abortRef.current?.abort()
  }

  const handleSelectExample = (question: string) => {
    setDraft(question)
    document.getElementById('question')?.focus()
  }

  const handleNewDialog = () => {
    abortRef.current?.abort()
    setMessages([])
    setDraft('')
    setLiveMessage('')
    document.getElementById('question')?.focus()
  }

  return (
    <div className="page chat-page">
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
              leftSection={<IconSparkles size={14} aria-hidden="true" />}
            >
              {strings.chatDemoBadge}
            </Badge>
            <h1>{strings.appTitle}</h1>
            <p>{strings.appSubtitle}</p>
          </div>

          <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">
            {liveMessage}
          </p>

          <div className={`chat-layout ${messages.length > 0 ? 'has-messages' : ''}`}>
            <aside className="chat-sidebar" aria-label={strings.chatSidebarLabel}>
              <Button
                variant="light"
                color="brand"
                radius="md"
                fullWidth
                leftSection={<IconPlus size={17} aria-hidden="true" />}
                onClick={handleNewDialog}
              >
                {strings.chatNewDialog}
              </Button>
              <ExampleQuestions strings={strings} onSelect={handleSelectExample} />
            </aside>

            <div className="chat-column">
              <ChatPanel
                messages={messages}
                strings={strings}
                draft={draft}
                maxLength={MAX_QUESTION}
                streaming={streaming}
                onChangeDraft={setDraft}
                onSubmit={() => {
                  void handleSubmit()
                }}
                onStop={handleStop}
              />
            </div>
          </div>
        </Container>
      </main>

      <Footer strings={strings} />
    </div>
  )
}
