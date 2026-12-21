import type { Locale, Source } from '../types'

export interface AuditNode {
  target: string
  html: string
  failure_summary: string
}

export interface AuditViolation {
  rule_id: string
  impact: string
  help: string
  description: string
  sc_ids: string[]
  nodes: AuditNode[]
  explanation: string
  fix: string
  sources: Source[]
  refused: boolean
  error: string | null
}

export interface AuditReport {
  violations: AuditViolation[]
  language: Locale
  latency_ms: number
}

export class AuditApiError extends Error {
  code: string

  constructor(code: string, message: string) {
    super(message)
    this.name = 'AuditApiError'
    this.code = code
  }
}

export async function runAudit(html: string, signal?: AbortSignal): Promise<AuditReport> {
  const response = await fetch('/api/audit', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ html }),
    signal,
  })

  if (!response.ok) {
    let code = 'http_error'
    let message = response.statusText || 'Request failed.'
    try {
      const body = (await response.json()) as { code?: string; message?: string }
      code = body.code ?? code
      message = body.message ?? message
    } catch {
      // Keep HTTP status text when the body is not JSON.
    }
    throw new AuditApiError(code, message)
  }

  return (await response.json()) as AuditReport
}
