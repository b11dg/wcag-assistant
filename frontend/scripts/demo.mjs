import { execFileSync, spawn } from 'node:child_process'
import { mkdirSync, rmSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from '@playwright/test'

const here = dirname(fileURLToPath(import.meta.url))
const root = resolve(here, '..')
const assets = resolve(root, '..', 'docs', 'assets')
const videoDir = join(root, 'test-results', 'demo-video')
const port = 4174
const baseURL = `http://127.0.0.1:${port}`

const SOURCE = {
  number: 1,
  chunk_id: '2.5.8#intent#1',
  sc_id: '2.5.8',
  sc_title: 'Target Size (Minimum)',
  level: 'AA',
  section: 'Intent',
  url: 'https://www.w3.org/TR/WCAG22/#target-size-minimum',
  url_understanding: 'https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html',
}

const FINAL = {
  type: 'final',
  text: 'Мінімальний розмір цілі дотику за WCAG 2.5.8 — 24 × 24 CSS-пікселі [1].',
  sources: [SOURCE],
  refused: false,
  language: 'ua',
  usage: { prompt_tokens: 100, completion_tokens: 40, total_tokens: 140 },
  latency_ms: 900,
}

const SSE = [
  `event: retrieval\ndata: ${JSON.stringify({ type: 'retrieval', sources: [SOURCE] })}\n\n`,
  `event: final\ndata: ${JSON.stringify(FINAL)}\n\n`,
].join('')

const AUDIT = {
  language: 'uk',
  latency_ms: 700,
  violations: [
    {
      rule_id: 'image-alt',
      impact: 'critical',
      help: 'Images must have alternate text',
      description: 'Ensure img elements have alternate text or a role of none or presentation',
      sc_ids: ['1.1.1'],
      nodes: [{ target: 'img', html: '<img src="map.png">', failure_summary: '' }],
      explanation: 'Зображення не має текстової альтернативи, що порушує WCAG 1.1.1 [1].',
      fix: 'Додайте описовий alt: <img src="map.png" alt="Карта маршрутів"> [1].',
      sources: [{ ...SOURCE, number: 1, sc_id: '1.1.1', sc_title: 'Non-text Content', level: 'A' }],
      refused: false,
      error: null,
    },
  ],
}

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
mkdirSync(assets, { recursive: true })

const server = spawn(join(root, 'node_modules', '.bin', 'vite'), ['--host', '127.0.0.1', '--port', String(port)], {
  cwd: root,
  stdio: 'ignore',
})

async function record(name, setup, run) {
  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    recordVideo: { dir: join(videoDir, name), size: { width: 1280, height: 800 } },
  })
  await context.addInitScript(() => {
    globalThis.localStorage.setItem('wcag-assistant-locale', 'ua')
  })
  await setup(context)
  const page = await context.newPage()
  await run(page)
  const video = page.video()
  await context.close()
  const videoPath = await video.path()
  const gifPath = join(assets, `${name}.gif`)
  execFileSync('ffmpeg', [
    '-y',
    '-i',
    videoPath,
    '-vf',
    'fps=10,scale=960:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=96:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=5',
    '-loop',
    '0',
    gifPath,
  ])
  console.log(`demo: ${gifPath}`)
}

let browser

try {
  await waitForServer(baseURL)
  browser = await chromium.launch()

  await record(
    'demo-chat',
    async (context) => {
      await context.route('**/api/chat', (route) =>
        route.fulfill({ status: 200, contentType: 'text/event-stream', body: SSE }),
      )
    },
    async (page) => {
      await page.goto(`${baseURL}/chat`)
      await page.getByRole('button', { name: 'Який мінімальний розмір області дотику?' }).click()
      await page.waitForTimeout(700)
      await page.getByRole('button', { name: 'Надіслати' }).click()
      await page.getByRole('heading', { name: 'Джерела' }).waitFor()
      await page.waitForTimeout(1600)
    },
  )

  await record(
    'demo-audit',
    async (context) => {
      await context.route('**/api/audit', (route) =>
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify(AUDIT),
        }),
      )
    },
    async (page) => {
      await page.goto(`${baseURL}/audit`)
      await page.getByRole('button', { name: 'Вставити приклад' }).click()
      await page.waitForTimeout(700)
      await page.getByRole('button', { name: 'Перевірити HTML' }).click()
      await page.getByRole('heading', { name: 'Images must have alternate text' }).waitFor()
      await page.waitForTimeout(1600)
    },
  )
} finally {
  if (browser) await browser.close()
  server.kill('SIGTERM')
}
