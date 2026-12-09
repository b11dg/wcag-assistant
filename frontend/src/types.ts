export type Locale = 'ru' | 'ua' | 'en'

export interface Source {
  number: number
  chunk_id: string
  sc_id: string
  sc_title: string
  level: string
  section: string
  url: string
  url_understanding: string
}

export interface Usage {
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
}

export interface RetrievalEvent {
  type: 'retrieval'
  sources: Source[]
}

export interface TokenEvent {
  type: 'token'
  text: string
}

export interface FinalEvent {
  type: 'final'
  text: string
  sources: Source[]
  refused: boolean
  language: Locale
  usage: Usage | null
  latency_ms: number
}

export interface ErrorEvent {
  type: 'error'
  code: string
  message: string
}

export type ChatEvent = RetrievalEvent | TokenEvent | FinalEvent | ErrorEvent

export type MessageRole = 'user' | 'assistant'
export type MessageStatus = 'streaming' | 'done' | 'refused' | 'error' | 'stopped'

export interface ChatMessage {
  id: string
  role: MessageRole
  text: string
  sources: Source[]
  status: MessageStatus
  language?: Locale
  error?: string
}
