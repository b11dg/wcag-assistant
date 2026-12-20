import type { UiStrings } from '../i18n/strings'
import type { ChatMessage } from '../types'
import { Composer } from './Composer'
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
}: ChatPanelProps) {
  return (
    <section className="chat-panel" aria-label={strings.mainLabel}>
      <MessageList messages={messages} strings={strings} />
      <div className="composer-sticky">
        <Composer
          value={draft}
          maxLength={maxLength}
          streaming={streaming}
          strings={strings}
          onChange={onChangeDraft}
          onSubmit={onSubmit}
          onStop={onStop}
        />
      </div>
    </section>
  )
}
