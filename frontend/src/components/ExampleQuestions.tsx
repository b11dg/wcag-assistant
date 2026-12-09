import type { UiStrings } from '../i18n/strings'

interface ExampleQuestionsProps {
  strings: UiStrings
  onSelect: (question: string) => void
}

export function ExampleQuestions({ strings, onSelect }: ExampleQuestionsProps) {
  return (
    <section className="examples" aria-labelledby="examples-heading">
      <h2 id="examples-heading">{strings.examplesTitle}</h2>
      <ul>
        {strings.examples.map((question) => (
          <li key={question}>
            <button type="button" className="example-button" onClick={() => onSelect(question)}>
              {question}
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
