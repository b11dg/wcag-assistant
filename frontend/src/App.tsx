import { useEffect, useRef, useState } from 'react'
import { ChatPanel } from './components/ChatPanel'
import { Footer } from './components/Footer'
import { LanguageSwitcher } from './components/LanguageSwitcher'
import { getStrings, htmlLang, initialLocale, persistLocale } from './i18n/strings'
import { ApiError, streamChat } from './lib/sse'
import type { ChatMessage, Locale } from './types'

const MAX_QUESTION = 500

function nextId(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID()
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

type MessagePatch = Partial<ChatMessage> | ((message: ChatMessage) => Partial<ChatMessage>)

function App() {
  const [locale, setLocale] = useState<Locale>(initialLocale)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [draft, setDraft] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [liveMessage, setLiveMessage] = useState('')
  const abortRef = useRef<AbortController | null>(null)

  const strings = getStrings(locale)

  useEffect(() => {
    document.documentElement.lang = htmlLang(locale)
    document.title = strings.appTitle
    persistLocale(locale)
  }, [locale, strings.appTitle])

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
        const message =
          error instanceof ApiError ? error.message : strings.errorGeneric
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

  return (
    <>
      <a className="skip-link" href="#main">
        {strings.skipToContent}
      </a>

      <div className="app">
        <header className="app-header">
          <div>
            <h1>{strings.appTitle}</h1>
            <p className="subtitle">{strings.appSubtitle}</p>
          </div>
          <LanguageSwitcher locale={locale} label={strings.languageLabel} onChange={setLocale} />
        </header>

        <main id="main" aria-label={strings.mainLabel}>
          <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">
            {liveMessage}
          </p>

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
            onSelectExample={handleSelectExample}
          />
        </main>

        <Footer strings={strings} />
      </div>
    </>
  )
}

export default App
