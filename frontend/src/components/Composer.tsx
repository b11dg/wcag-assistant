import { IconPlayerStop, IconSend } from '@tabler/icons-react'
import { Button, Textarea } from '@mantine/core'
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
      <Textarea
        id="question"
        ref={textareaRef}
        label={strings.questionLabel}
        value={value}
        maxLength={maxLength}
        placeholder={strings.questionPlaceholder}
        aria-describedby="question-hint question-count"
        autosize
        minRows={2}
        maxRows={6}
        radius="lg"
        size="md"
        classNames={{ input: 'composer-input' }}
        onChange={(event) => onChange(event.currentTarget.value)}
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
            <Button
              type="button"
              variant="default"
              radius="xl"
              leftSection={<IconPlayerStop size={16} aria-hidden="true" />}
              onClick={() => {
                onStop()
                textareaRef.current?.focus()
              }}
            >
              {strings.stop}
            </Button>
          )}
          <Button
            type="submit"
            radius="xl"
            disabled={!canSend}
            leftSection={<IconSend size={16} aria-hidden="true" />}
            className="btn-primary-glow"
          >
            {strings.send}
          </Button>
        </div>
      </div>
    </form>
  )
}
