import type { UiStrings } from '../i18n/strings'
import type { ChatMessage } from '../types'
import { Composer } from './Composer'
import { ExampleQuestions } from './ExampleQuestions'
import { MessageList } from './MessageList'

interface ChatPanelProps {
  messages: ChatMessage[]
  strings: UiStrings
  draft: string
  maxLength: number
  streaming: boolean
  onChangeDraft: (value: string) => void
  onSubmit: () => void
  onStop: () => void
  onSelectExample: (question: string) => void
}

export function ChatPanel({
  messages,
  strings,
  draft,
  maxLength,
  streaming,
  onChangeDraft,
  onSubmit,
  onStop,
  onSelectExample,
}: ChatPanelProps) {
  return (
    <section className="chat-panel" aria-label={strings.mainLabel}>
      <MessageList messages={messages} strings={strings} />
      <ExampleQuestions strings={strings} onSelect={onSelectExample} />
      <Composer
        value={draft}
        maxLength={maxLength}
        streaming={streaming}
        strings={strings}
        onChange={onChangeDraft}
        onSubmit={onSubmit}
        onStop={onStop}
      />
    </section>
  )
}
