import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { axe } from 'jest-axe'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import App from './App'
import type { FinalEvent, Source } from './types'

const SOURCE: Source = {
  number: 1,
  chunk_id: '1.1.1#normative#0',
  sc_id: '1.1.1',
  sc_title: 'Non-text Content',
  level: 'A',
  section: 'Normative',
  url: 'https://www.w3.org/TR/WCAG22/#non-text-content',
  url_understanding: 'https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html',
}

const FINAL: FinalEvent = {
  type: 'final',
  text: 'Alt text is required [1].',
  sources: [SOURCE],
  refused: false,
  language: 'en',
  usage: { prompt_tokens: 1, completion_tokens: 2, total_tokens: 3 },
  latency_ms: 10,
}

function sseBody(final: FinalEvent = FINAL): string {
  return [
    `event: retrieval\ndata: ${JSON.stringify({ type: 'retrieval', sources: final.sources })}\n\n`,
    'event: token\ndata: {"type":"token","text":"Alt text "}\n\n',
    'event: token\ndata: {"type":"token","text":"is required "}\n\n',
    `event: final\ndata: ${JSON.stringify(final)}\n\n`,
  ].join('')
}

function sseResponse(body: string): Response {
  const encoder = new TextEncoder()
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      controller.enqueue(encoder.encode(body))
      controller.close()
    },
  })
  return new Response(stream, {
    status: 200,
    headers: { 'content-type': 'text/event-stream' },
  })
}

function renderApp(path = '/chat') {
  window.localStorage.setItem('wcag-assistant-locale', 'en')
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

describe('App', () => {
  it('renders the landing page with no axe violations', async () => {
    const { container } = renderApp('/')

    expect(
      screen.getByRole('heading', { level: 1, name: /Accessibility answers you can trust/ }),
    ).toBeInTheDocument()
    expect((await axe(container)).violations).toEqual([])
  })

  it('navigates from the landing page to the chat', async () => {
    const user = userEvent.setup()
    renderApp('/')

    await user.click(screen.getAllByRole('link', { name: 'Open chat' })[0])

    expect(await screen.findByLabelText('Your question')).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 1, name: /WCAG 2.2/ })).toBeInTheDocument()
  })

  it('streams an answer, renders citation links and announces completion once', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(sseResponse(sseBody())))
    const user = userEvent.setup()
    renderApp()

    await user.type(screen.getByLabelText('Your question'), 'Do decorative images need alt text?')
    await user.click(screen.getByRole('button', { name: 'Send' }))

    const log = screen.getByRole('log')
    await waitFor(() => expect(within(log).getByText(/Alt text is required/)).toBeInTheDocument())

    const citationLinks = await screen.findAllByRole('link', { name: /Source 1: 1\.1\.1/ })
    expect(citationLinks.some((link) => link.textContent === '[1]')).toBe(true)
    expect(screen.getByText('Sources')).toBeInTheDocument()

    await waitFor(() =>
      expect(screen.getByRole('status')).toHaveTextContent('Answer ready, 1 sources.'),
    )
  })

  it('stops generation with the stop button and announces it', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(
        (_input: RequestInfo | URL, init?: RequestInit) =>
          new Promise<Response>((_resolve, reject) => {
            init?.signal?.addEventListener('abort', () =>
              reject(new DOMException('Aborted', 'AbortError')),
            )
          }),
      ),
    )
    const user = userEvent.setup()
    renderApp()

    await user.type(screen.getByLabelText('Your question'), 'Question')
    await user.click(screen.getByRole('button', { name: 'Send' }))
    await user.click(await screen.findByRole('button', { name: 'Stop generating' }))

    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Generation stopped.'))
    expect(within(screen.getByRole('log')).getByText('Generation stopped.')).toBeInTheDocument()
  })

  it('announces refusals and keeps the refusal text', async () => {
    const refusal: FinalEvent = {
      ...FINAL,
      text: 'The assistant could not find the answer in the available sources.',
      sources: [],
      refused: true,
    }
    const body = [
      `event: retrieval\ndata: ${JSON.stringify({ type: 'retrieval', sources: [SOURCE] })}\n\n`,
      `event: final\ndata: ${JSON.stringify(refusal)}\n\n`,
    ].join('')
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(sseResponse(body)))
    const user = userEvent.setup()
    renderApp()

    await user.type(screen.getByLabelText('Your question'), 'Capital of France?')
    await user.click(screen.getByRole('button', { name: 'Send' }))

    await waitFor(() =>
      expect(screen.getByRole('status')).toHaveTextContent(
        'The assistant could not find the answer in the available sources.',
      ),
    )
    expect(screen.queryByText('Sources')).not.toBeInTheDocument()
  })

  it('prefills the question from the landing example link', () => {
    renderApp(`/chat?q=${encodeURIComponent('How large must touch targets be?')}`)

    expect(screen.getByLabelText('Your question')).toHaveValue('How large must touch targets be?')
  })

  it('renders audit results with cited explanation and no axe violations', async () => {
    const report = {
      language: 'en',
      latency_ms: 12,
      violations: [
        {
          rule_id: 'image-alt',
          impact: 'critical',
          help: 'Images must have alternate text',
          description: 'Ensure img elements have alternate text',
          sc_ids: ['1.1.1'],
          nodes: [{ target: 'img', html: '<img src="x">', failure_summary: 'Fix any of the following' }],
          explanation: 'Images need alt text [1].',
          fix: 'Add an alt attribute [1].',
          sources: [SOURCE],
          refused: false,
          error: null,
        },
      ],
    }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(report), {
          status: 200,
          headers: { 'content-type': 'application/json' },
        }),
      ),
    )
    const user = userEvent.setup()
    const { container } = renderApp('/audit')

    expect(
      screen.getByRole('heading', { level: 1, name: 'HTML accessibility audit' }),
    ).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Insert example' }))
    await user.click(screen.getByRole('button', { name: 'Audit HTML' }))
    await screen.findByText('Images must have alternate text')
    expect(screen.getByText('What is wrong')).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: /Source 1: 1\.1\.1/ }).length).toBeGreaterThan(0)

    expect((await axe(container)).violations).toEqual([])
  })

  it('shows animated loading and skeleton cards while auditing', async () => {
    let resolveFetch: ((value: Response) => void) | undefined
    vi.stubGlobal(
      'fetch',
      vi.fn(
        () =>
          new Promise<Response>((resolve) => {
            resolveFetch = resolve
          }),
      ),
    )
    const user = userEvent.setup()
    const { container } = renderApp('/audit')

    await user.click(screen.getByRole('button', { name: 'Insert example' }))
    await user.click(screen.getByRole('button', { name: 'Audit HTML' }))

    expect(container.querySelector('.audit-loading-text')).not.toBeNull()
    expect(container.querySelectorAll('.skeleton-card').length).toBe(2)

    resolveFetch?.(
      new Response(JSON.stringify({ violations: [], language: 'en', latency_ms: 1 }), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    )
    await screen.findByRole('heading', { name: 'No violations found' })
  })

  it('has no axe violations in the initial state', async () => {
    const { container } = renderApp()

    expect((await axe(container)).violations).toEqual([])
  })

  it('has no axe violations after an answer', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(sseResponse(sseBody())))
    const user = userEvent.setup()
    const { container } = renderApp()

    await user.type(screen.getByLabelText('Your question'), 'Question')
    await user.click(screen.getByRole('button', { name: 'Send' }))
    await screen.findByText('Sources')

    expect((await axe(container)).violations).toEqual([])
  })
})
