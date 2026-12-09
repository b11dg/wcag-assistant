import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { getStrings } from '../i18n/strings'
import type { ChatMessage, Source } from '../types'
import { Message } from './Message'

const SOURCE: Source = {
  number: 1,
  chunk_id: '2.5.8#normative#0',
  sc_id: '2.5.8',
  sc_title: 'Target Size (Minimum)',
  level: 'AA',
  section: 'Normative',
  url: 'https://www.w3.org/TR/WCAG22/#target-size-minimum',
  url_understanding:
    'https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html',
}

const MESSAGE: ChatMessage = {
  id: 'm1',
  role: 'assistant',
  text: 'Targets must be 24 by 24 CSS pixels [1]. An unknown marker [9] stays text.',
  sources: [SOURCE],
  status: 'done',
  language: 'en',
}

describe('Message', () => {
  it('renders known citations as labelled links and leaves unknown markers as text', () => {
    render(<Message message={MESSAGE} strings={getStrings('en')} />)

    const citation = screen.getByRole('link', {
      name: 'Source 1: 2.5.8 Target Size (Minimum), level AA',
    })
    expect(citation).toHaveTextContent('[1]')
    expect(citation).toHaveAttribute('href', SOURCE.url)
    expect(screen.getByText(/\[9\]/)).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /9/ })).not.toBeInTheDocument()
  })

  it('hides the typing indicator from assistive technology', () => {
    render(
      <Message
        message={{ ...MESSAGE, status: 'streaming', text: '' }}
        strings={getStrings('en')}
      />,
    )

    expect(screen.getByText('Assistant is typing…')).toHaveAttribute('aria-hidden', 'true')
  })
})
