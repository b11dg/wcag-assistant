import { useRef } from 'react'
import type { UiStrings } from '../i18n/strings'

interface ComposerProps {
  value: string
  maxLength: number
  streaming: boolean
  strings: UiStrings
  onChange: (value: string) => void
  onSubmit: () => void
  onStop: () => void
}

export function Composer({
  value,
  maxLength,
  streaming,
  strings,
  onChange,
  onSubmit,
  onStop,
}: ComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const canSend = value.trim().length > 0 && !streaming

  const send = () => {
    if (!canSend) return
    onSubmit()
    textareaRef.current?.focus()
  }

  return (
    <form
      className="composer"
      aria-busy={streaming}
      onSubmit={(event) => {
        event.preventDefault()
        send()
      }}
    >
      <label htmlFor="question">{strings.questionLabel}</label>
      <textarea
        id="question"
        ref={textareaRef}
        value={value}
        maxLength={maxLength}
        placeholder={strings.questionPlaceholder}
        aria-describedby="question-hint question-count"
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault()
            send()
          }
        }}
      />
      <p id="question-hint" className="hint">
        {strings.questionHint}
      </p>
      <div className="composer-actions">
        <p id="question-count" className="counter" aria-live="off">
          {strings.characterCount(value.length, maxLength)}
        </p>
        <div className="composer-buttons">
          {streaming && (
            <button
              type="button"
              className="button button-secondary"
              onClick={() => {
                onStop()
                textareaRef.current?.focus()
              }}
            >
              {strings.stop}
            </button>
          )}
          <button type="submit" className="button button-primary" disabled={!canSend}>
            {strings.send}
          </button>
        </div>
      </div>
    </form>
  )
}
