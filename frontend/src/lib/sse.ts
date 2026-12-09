import type { ChatEvent } from '../types'

export class ApiError extends Error {
  code: string

  constructor(code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.code = code
  }
}

interface StreamOptions {
  signal: AbortSignal
  onEvent: (event: ChatEvent) => void
}

export function parseSseFrame(frame: string): ChatEvent | null {
  const lines = frame.split(/\r?\n/)
  const data: string[] = []
  let eventName = ''

  for (const line of lines) {
    if (line.startsWith('event:')) {
      eventName = line.slice('event:'.length).trim()
    } else if (line.startsWith('data:')) {
      data.push(line.slice('data:'.length).trimStart())
    }
  }

  if (data.length === 0) return null

  let payload: unknown
  try {
    payload = JSON.parse(data.join('\n'))
  } catch {
    throw new ApiError('invalid_stream', 'Malformed event received from the server.')
  }

  if (typeof payload !== 'object' || payload === null || !('type' in payload)) {
    throw new ApiError('invalid_stream', 'Event without a type received from the server.')
  }

  const event = payload as ChatEvent
  if (eventName && event.type !== eventName) {
    return { ...event, type: eventName } as ChatEvent
  }
  return event
}

export async function streamChat(question: string, options: StreamOptions): Promise<void> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
    signal: options.signal,
  })

  if (!response.ok) {
    let code = 'http_error'
    let message = response.statusText || 'Request failed.'
    try {
      const body = (await response.json()) as { code?: string; message?: string }
      code = body.code ?? code
      message = body.message ?? message
    } catch {
      // Keep the HTTP status text when the body is not JSON.
    }
    throw new ApiError(code, message)
  }

  if (!response.body) {
    throw new ApiError('empty_stream', 'The server returned no response body.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  const emit = (frame: string) => {
    const event = parseSseFrame(frame)
    if (event) options.onEvent(event)
  }

  try {
    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n')

      let boundary = buffer.indexOf('\n\n')
      while (boundary !== -1) {
        const frame = buffer.slice(0, boundary)
        buffer = buffer.slice(boundary + 2)
        if (frame.trim()) emit(frame)
        boundary = buffer.indexOf('\n\n')
      }
    }

    if (buffer.trim()) emit(buffer)
  } finally {
    reader.releaseLock()
  }
}
