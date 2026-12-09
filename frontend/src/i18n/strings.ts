import type { Locale } from '../types'

export interface UiStrings {
  appTitle: string
  appSubtitle: string
  skipToContent: string
  mainLabel: string
  conversationLabel: string
  emptyState: string
  languageLabel: string
  examplesTitle: string
  examples: string[]
  questionLabel: string
  questionHint: string
  questionPlaceholder: string
  characterCount: (used: number, max: number) => string
  send: string
  stop: string
  streamingStatus: string
  you: string
  assistant: string
  sourcesTitle: string
  openSource: string
  sourceLabel: (number: number, scId: string, title: string, level: string) => string
  answerReady: (sources: number) => string
  answerRefused: string
  generationStopped: string
  errorGeneric: string
  errorPrefix: (message: string) => string
  footerAttribution: string
  footerRepo: string
}

export const LANGUAGE_OPTIONS: Array<{ value: Locale; label: string }> = [
  { value: 'ru', label: 'Русский' },
  { value: 'ua', label: 'Українська' },
  { value: 'en', label: 'English' },
]

const RU: UiStrings = {
  appTitle: 'WCAG 2.2 — помощник по доступности',
  appSubtitle: 'Ответы по WCAG 2.2 со ссылками на критерии и Understanding-страницы.',
  skipToContent: 'Перейти к содержимому',
  mainLabel: 'Чат',
  conversationLabel: 'История диалога',
  emptyState: 'Задайте вопрос о доступности по WCAG 2.2. Например: «Какой минимальный размер области нажатия?»',
  languageLabel: 'Язык интерфейса',
  examplesTitle: 'Примеры вопросов',
  examples: [
    'Какое минимальное соотношение контраста для текста AA?',
    'Что требует критерий 2.4.7?',
    'Разрешена ли CAPTCHA?',
    'Какой минимальный размер области нажатия?',
  ],
  questionLabel: 'Ваш вопрос',
  questionHint: 'До 500 символов. Enter — отправить, Shift+Enter — новая строка.',
  questionPlaceholder: 'Спросите о критерии WCAG, например: «Что требует 1.4.3?»',
  characterCount: (used, max) => `${used} из ${max} символов`,
  send: 'Отправить',
  stop: 'Остановить генерацию',
  streamingStatus: 'Ассистент печатает',
  you: 'Вы',
  assistant: 'Ассистент',
  sourcesTitle: 'Источники',
  openSource: 'Открыть на W3C',
  sourceLabel: (number, scId, title, level) =>
    `Источник ${number}: ${scId} ${title}, уровень ${level}`,
  answerReady: (sources) => `Ответ готов. Источников: ${sources}.`,
  answerRefused: 'Ассистент не нашёл ответа в доступных источниках.',
  generationStopped: 'Генерация остановлена.',
  errorGeneric: 'Не удалось получить ответ. Попробуйте ещё раз.',
  errorPrefix: (message) => `Ошибка: ${message}`,
  footerAttribution: 'Основано на WCAG 2.2 (W3C).',
  footerRepo: 'Репозиторий',
}

const UA: UiStrings = {
  appTitle: 'WCAG 2.2 — помічник з доступності',
  appSubtitle: 'Відповіді за WCAG 2.2 з посиланнями на критерії та сторінки Understanding.',
  skipToContent: 'Перейти до вмісту',
  mainLabel: 'Чат',
  conversationLabel: 'Історія діалогу',
  emptyState: 'Задайте питання про доступність за WCAG 2.2. Наприклад: «Який мінімальний розмір області дотику?»',
  languageLabel: 'Мова інтерфейсу',
  examplesTitle: 'Приклади питань',
  examples: [
    'Який мінімальний контраст для тексту AA?',
    'Що вимагає критерій 2.4.7?',
    'Чи дозволена CAPTCHA?',
    'Який мінімальний розмір області дотику?',
  ],
  questionLabel: 'Ваше питання',
  questionHint: 'До 500 символів. Enter — надіслати, Shift+Enter — новий рядок.',
  questionPlaceholder: 'Запитайте про критерій WCAG, наприклад: «Що вимагає 1.4.3?»',
  characterCount: (used, max) => `${used} з ${max} символів`,
  send: 'Надіслати',
  stop: 'Зупинити генерацію',
  streamingStatus: 'Асистент друкує',
  you: 'Ви',
  assistant: 'Асистент',
  sourcesTitle: 'Джерела',
  openSource: 'Відкрити на W3C',
  sourceLabel: (number, scId, title, level) =>
    `Джерело ${number}: ${scId} ${title}, рівень ${level}`,
  answerReady: (sources) => `Відповідь готова. Джерел: ${sources}.`,
  answerRefused: 'Асистент не знайшов відповіді в доступних джерелах.',
  generationStopped: 'Генерацію зупинено.',
  errorGeneric: 'Не вдалося отримати відповідь. Спробуйте ще раз.',
  errorPrefix: (message) => `Помилка: ${message}`,
  footerAttribution: 'На основі WCAG 2.2 (W3C).',
  footerRepo: 'Репозиторій',
}

const EN: UiStrings = {
  appTitle: 'WCAG 2.2 accessibility assistant',
  appSubtitle: 'Answers grounded in WCAG 2.2 with links to criteria and Understanding pages.',
  skipToContent: 'Skip to content',
  mainLabel: 'Chat',
  conversationLabel: 'Conversation history',
  emptyState: 'Ask an accessibility question about WCAG 2.2. For example: “How large must touch targets be?”',
  languageLabel: 'Interface language',
  examplesTitle: 'Example questions',
  examples: [
    'What is the minimum contrast for AA text?',
    'What does 2.4.7 require?',
    'Is CAPTCHA allowed?',
    'How large must touch targets be?',
  ],
  questionLabel: 'Your question',
  questionHint: 'Up to 500 characters. Enter sends, Shift+Enter adds a new line.',
  questionPlaceholder: 'Ask about a WCAG criterion, for example: “What does 1.4.3 require?”',
  characterCount: (used, max) => `${used} of ${max} characters`,
  send: 'Send',
  stop: 'Stop generating',
  streamingStatus: 'Assistant is typing',
  you: 'You',
  assistant: 'Assistant',
  sourcesTitle: 'Sources',
  openSource: 'Open on W3C',
  sourceLabel: (number, scId, title, level) =>
    `Source ${number}: ${scId} ${title}, level ${level}`,
  answerReady: (sources) => `Answer ready, ${sources} sources.`,
  answerRefused: 'The assistant could not find the answer in the available sources.',
  generationStopped: 'Generation stopped.',
  errorGeneric: 'Could not get an answer. Please try again.',
  errorPrefix: (message) => `Error: ${message}`,
  footerAttribution: 'Based on WCAG 2.2 (W3C).',
  footerRepo: 'Repository',
}

const DICTIONARIES: Record<Locale, UiStrings> = { ru: RU, ua: UA, en: EN }

export function getStrings(locale: Locale): UiStrings {
  return DICTIONARIES[locale]
}

export function htmlLang(locale: Locale): string {
  return locale === 'ua' ? 'uk' : locale
}

export function initialLocale(): Locale {
  if (typeof window === 'undefined') return 'en'
  const stored = window.localStorage.getItem('wcag-assistant-locale')
  if (stored === 'ru' || stored === 'ua' || stored === 'en') return stored
  const browser = window.navigator.language.toLowerCase()
  if (browser.startsWith('uk')) return 'ua'
  if (browser.startsWith('ru')) return 'ru'
  return 'en'
}

export function persistLocale(locale: Locale): void {
  if (typeof window !== 'undefined') {
    window.localStorage.setItem('wcag-assistant-locale', locale)
  }
}
