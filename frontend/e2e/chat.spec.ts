import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

const SOURCE = {
  number: 1,
  chunk_id: '1.1.1#normative#0',
  sc_id: '1.1.1',
  sc_title: 'Non-text Content',
  level: 'A',
  section: 'Normative',
  url: 'https://www.w3.org/TR/WCAG22/#non-text-content',
  url_understanding:
    'https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html',
}

const FINAL = {
  type: 'final',
  text: 'Alt text is required [1].',
  sources: [SOURCE],
  refused: false,
  language: 'en',
  usage: { prompt_tokens: 1, completion_tokens: 2, total_tokens: 3 },
  latency_ms: 12,
}

const SSE = [
  `event: retrieval\ndata: ${JSON.stringify({ type: 'retrieval', sources: [SOURCE] })}\n\n`,
  'event: token\ndata: {"type":"token","text":"Alt text is required "}\n\n',
  `event: final\ndata: ${JSON.stringify(FINAL)}\n\n`,
].join('')

test.beforeEach(async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.addInitScript(() => {
    window.localStorage.setItem('wcag-assistant-locale', 'en')
  })
  await page.route('**/api/chat', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'text/event-stream',
      body: SSE,
    }),
  )
})

test('landing page has no axe violations and opens chat with an example', async ({ page }) => {
  await page.goto('/')

  const initial = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).analyze()
  expect(initial.violations).toEqual([])

  await page.getByRole('button', { name: 'How large must touch targets be?' }).click()
  await expect(page).toHaveURL(/\/chat\?q=/)
  await expect(page.getByLabel('Your question')).toHaveValue('How large must touch targets be?')
})

test('chat flow has no axe violations before and after an answer', async ({ page }) => {
  await page.goto('/chat')

  const initial = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).analyze()
  expect(initial.violations).toEqual([])

  await page.getByLabel('Your question').fill('Do decorative images need alt text?')
  await page.getByRole('button', { name: 'Send' }).click()

  await expect(page.getByRole('log')).toContainText('Alt text is required')
  await expect(page.getByRole('link', { name: /Source 1: 1\.1\.1/ }).first()).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Sources' })).toBeVisible()

  const after = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).analyze()
  expect(after.violations).toEqual([])
})

test('skip link, language switcher and reflow work', async ({ page }) => {
  await page.goto('/chat')
  await expect(page.getByRole('link', { name: 'Skip to content' })).toBeVisible()
  await page.keyboard.press('Tab')
  await expect(page.getByRole('link', { name: 'Skip to content' })).toBeFocused()

  await expect(page.getByLabel('Interface language')).toHaveCSS('cursor', 'pointer')
  await page.getByLabel('Interface language').selectOption('ua')
  await expect(page.locator('html')).toHaveAttribute('lang', 'uk')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('WCAG 2.2')

  await page.setViewportSize({ width: 320, height: 800 })
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  )
  expect(overflow).toBe(false)

  await page.setViewportSize({ width: 1280, height: 800 })
  await page.evaluate(() => {
    document.documentElement.style.fontSize = '200%'
  })
  const zoomOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  )
  expect(zoomOverflow).toBe(false)
})

test('audit page runs an HTML check and has no axe violations', async ({ page }) => {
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
        nodes: [{ target: 'img', html: '<img src="x">', failure_summary: '' }],
        explanation: 'Images need alt text [1].',
        fix: 'Add an alt attribute [1].',
        sources: [SOURCE],
        refused: false,
        error: null,
      },
    ],
  }
  await page.route('**/api/audit', (route) =>
    route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(report) }),
  )
  await page.goto('/audit')

  const initial = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).analyze()
  expect(initial.violations).toEqual([])

  await page.getByRole('button', { name: 'Insert example' }).click()
  await page.getByRole('button', { name: 'Audit HTML' }).click()
  await expect(page.getByText('Images must have alternate text')).toBeVisible()
  await expect(page.getByRole('link', { name: /Source 1: 1\.1\.1/ }).first()).toBeVisible()

  const after = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).analyze()
  expect(after.violations).toEqual([])
})

test('does not add blank space below the footer after several messages', async ({ page }) => {
  await page.goto('/chat')

  for (let index = 0; index < 4; index += 1) {
    await page.getByLabel('Your question').fill(`Question ${index + 1}`)
    await page.getByRole('button', { name: 'Send' }).click()
    await expect(page.getByRole('log').getByText('Alt text is required [1].')).toHaveCount(
      index + 1,
    )
  }

  const sizes = await page.evaluate(() => ({
    document: document.documentElement.scrollHeight,
    body: document.body.scrollHeight,
  }))
  expect(sizes.document).toBeLessThanOrEqual(sizes.body + 1)
})
