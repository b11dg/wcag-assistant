import { IconArrowRight } from '@tabler/icons-react'
import { Button } from '@mantine/core'
import type { UiStrings } from '../i18n/strings'

interface ExampleQuestionsProps {
  strings: UiStrings
  onSelect: (question: string) => void
  heading?: string | null
  headingId?: string
}

export function ExampleQuestions({
  strings,
  onSelect,
  heading,
  headingId = 'examples-heading',
}: ExampleQuestionsProps) {
  const showHeading = heading !== null
  return (
    <section
      className="examples"
      aria-labelledby={showHeading ? headingId : undefined}
    >
      {showHeading && (
        <h2 id={headingId} className="examples-title">
          {heading ?? strings.examplesTitle}
        </h2>
      )}
      <ul className="examples-list">
        {strings.examples.map((question) => (
          <li key={question}>
            <Button
              variant="default"
              radius="md"
              className="example-button"
              onClick={() => onSelect(question)}
              rightSection={<IconArrowRight size={15} aria-hidden="true" />}
            >
              {question}
            </Button>
          </li>
        ))}
      </ul>
    </section>
  )
}
