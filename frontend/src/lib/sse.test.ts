import { describe, expect, it, vi } from 'vitest'
import { ApiError, parseSseFrame, streamChat } from './sse'
import type { ChatEvent } from '../types'

function sseResponse(frames: string[], chunkSize = 7): Response {
  const encoder = new TextEncoder()
  const payload = frames.join('')
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (let index = 0; index < payload.length; index += chunkSize) {
        controller.enqueue(encoder.encode(payload.slice(index, index + chunkSize)))
      }
      controller.close()
    },
  })
  return new Response(stream, {
    status: 200,
    headers: { 'content-type': 'text/event-stream' },
  })
}

describe('SSE parsing', () => {
  it('parses an event frame', () => {
    const event = parseSseFrame('event: token\ndata: {"type":"token","text":"Hi"}')

    expect(event).toEqual({ type: 'token', text: 'Hi' })
  })

  it('returns null for keep-alive frames', () => {
    expect(parseSseFrame(': ping')).toBeNull()
  })

  it('rejects malformed JSON', () => {
    expect(() => parseSseFrame('event: token\ndata: {')).toThrow(ApiError)
  })

  it('reads frames split across network chunks', async () => {
    const frames = [
      'event: retrieval\ndata: {"type":"retrieval","sources":[]}\n\n',
      'event: token\ndata: {"type":"token","text":"Hi"}\n\n',
      'event: final\ndata: {"type":"final","text":"Hi","sources":[],"refused":false,"language":"en","usage":null,"latency_ms":1}\n\n',
    ]
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(sseResponse(frames, 5)))
    const events: ChatEvent[] = []

    await streamChat('question', {
      signal: new AbortController().signal,
      onEvent: (event) => events.push(event),
    })

    expect(events.map((event) => event.type)).toEqual(['retrieval', 'token', 'final'])
  })

  it('turns JSON error responses into ApiError', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ code: 'rate_limited', message: 'Too many' }), {
          status: 429,
          headers: { 'content-type': 'application/json' },
        }),
      ),
    )

    await expect(
      streamChat('question', {
        signal: new AbortController().signal,
        onEvent: () => undefined,
      }),
    ).rejects.toMatchObject({ code: 'rate_limited', message: 'Too many' })
  })
})
