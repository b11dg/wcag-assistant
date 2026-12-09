import { execFileSync, spawn } from 'node:child_process'
import { existsSync, mkdirSync, rmSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from '@playwright/test'

const here = dirname(fileURLToPath(import.meta.url))
const root = resolve(here, '..')
const docs = resolve(root, '..', 'docs')
const videoDir = join(root, 'test-results', 'demo-video')
const port = 4174
const baseURL = `http://127.0.0.1:${port}`

const SOURCE = {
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

const FINAL = {
  type: 'final',
  text: 'Touch targets must be at least 24 by 24 CSS pixels, or have enough spacing [1].',
  sources: [SOURCE],
  refused: false,
  language: 'en',
  usage: { prompt_tokens: 10, completion_tokens: 20, total_tokens: 30 },
  latency_ms: 1200,
}

const SSE = [
  `event: retrieval\ndata: ${JSON.stringify({ type: 'retrieval', sources: [SOURCE] })}\n\n`,
  'event: token\ndata: {"type":"token","text":"Touch targets must be at least "}\n\n',
  'event: token\ndata: {"type":"token","text":"24 by 24 CSS pixels "}\n\n',
  'event: token\ndata: {"type":"token","text":"[1].\\n\\n"}\n\n',
  `event: final\ndata: ${JSON.stringify(FINAL)}\n\n`,
].join('')

async function waitForServer(url, timeoutMs = 30000) {
  const started = Date.now()
  while (Date.now() - started < timeoutMs) {
    try {
      const response = await fetch(url)
      if (response.ok) return
    } catch {
      // Server is still starting.
    }
    await new Promise((resolvePromise) => setTimeout(resolvePromise, 300))
  }
  throw new Error(`Vite did not start at ${url}`)
}

rmSync(videoDir, { recursive: true, force: true })
mkdirSync(videoDir, { recursive: true })
mkdirSync(docs, { recursive: true })

const server = spawn(join(root, 'node_modules', '.bin', 'vite'), ['--host', '127.0.0.1', '--port', String(port)], {
  cwd: root,
  stdio: 'ignore',
})

try {
  await waitForServer(baseURL)

  const browser = await chromium.launch()
  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    recordVideo: { dir: videoDir, size: { width: 1280, height: 800 } },
  })
  await context.addInitScript(() => {
    globalThis.localStorage.setItem('wcag-assistant-locale', 'en')
  })
  const page = await context.newPage()
  await page.route('**/api/chat', (route) =>
    route.fulfill({ status: 200, contentType: 'text/event-stream', body: SSE }),
  )

  await page.goto(baseURL)
  await page.getByLabel('Your question').type('How large must touch targets be?', { delay: 35 })
  await page.getByRole('button', { name: 'Send' }).click()
  await page.getByRole('heading', { name: 'Sources' }).waitFor()
  await page.waitForTimeout(1500)

  const video = page.video()
  await context.close()
  const videoPath = await video.path()
  await browser.close()

  const gifPath = join(docs, 'demo.gif')
  if (existsSync(videoPath)) {
    execFileSync('ffmpeg', [
      '-y',
      '-i',
      videoPath,
      '-vf',
      'fps=8,scale=960:-1:flags=lanczos',
      '-loop',
      '0',
      gifPath,
    ])
    console.log(`demo: ${gifPath}`)
  }
} finally {
  server.kill('SIGTERM')
}
