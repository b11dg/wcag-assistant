import type { Locale } from '../types'

export interface FeatureCopy {
  title: string
  body: string
}

export interface StatCopy {
  value: string
  label: string
}

export interface StepCopy {
  title: string
  body: string
}

export interface UiStrings {
  brandName: string
  appTitle: string
  appSubtitle: string
  skipToContent: string
  openChat: string
  backHome: string
  landingNavFeatures: string
  landingNavHow: string
  landingNavExamples: string
  landingBadge: string
  landingTitle: string
  landingLead: string
  landingPrimaryCta: string
  landingSecondaryCta: string
  landingStats: StatCopy[]
  landingFeaturesTitle: string
  landingFeaturesLead: string
  landingFeatures: FeatureCopy[]
  landingHowTitle: string
  landingHowLead: string
  landingHowSteps: StepCopy[]
  landingExamplesTitle: string
  landingExamplesLead: string
  landingPreviewQuestion: string
  landingPreviewAnswer: string
  landingPreviewSource: string
  landingCtaTitle: string
  landingCtaBody: string
  landingCtaNote: string
  chatDemoBadge: string
  chatNewDialog: string
  chatSidebarLabel: string
  mainLabel: string
  conversationLabel: string
  emptyStateTitle: string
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
  brandName: 'WCAG Assistant',
  appTitle: 'WCAG 2.2 — помощник по доступности',
  appSubtitle: 'Ответы по WCAG 2.2 со ссылками на критерии и Understanding-страницы.',
  skipToContent: 'Перейти к содержимому',
  openChat: 'Открыть чат',
  backHome: 'На главную',
  landingNavFeatures: 'Возможности',
  landingNavHow: 'Как это работает',
  landingNavExamples: 'Примеры',
  landingBadge: 'WCAG 2.2 · русский · українська · English',
  landingTitle: 'Ответы по WCAG 2.2, которым можно доверять',
  landingLead:
    'Задайте вопрос о доступности на русском, украинском или английском. Ассистент найдёт нужный критерий, ответит по официальным источникам W3C и покажет ссылки на первоисточники.',
  landingPrimaryCta: 'Открыть чат',
  landingSecondaryCta: 'Как это работает',
  landingStats: [
    { value: '2.2', label: 'актуальная версия WCAG' },
    { value: '3', label: 'языка общения' },
    { value: '100%', label: 'ответов со ссылками на W3C' },
  ],
  landingFeaturesTitle: 'Доступность без догадок',
  landingFeaturesLead:
    'Не пересказ из памяти модели, а поиск по корпусу W3C с проверкой каждой цитаты.',
  landingFeatures: [
    {
      title: 'Только первоисточники',
      body: 'Ответ строится по нормативным текстам WCAG 2.2 и Understanding-страницам W3C.',
    },
    {
      title: 'Цитаты и проверка',
      body: 'Каждый ответ ссылается на критерии, а ссылки ведут прямо к нужному разделу стандарта.',
    },
    {
      title: 'Три языка',
      body: 'Спрашивайте на русском, украинском или английском — ответ будет на языке вопроса.',
    },
    {
      title: 'Гибридный поиск',
      body: 'Семантический поиск и BM25 находят нужный раздел даже при неточной формулировке.',
    },
    {
      title: 'Честный отказ',
      body: 'Если в источниках нет ответа, ассистент прямо скажет об этом, а не придумает факт.',
    },
    {
      title: 'Доступный интерфейс',
      body: 'Контраст AA, клавиатурная навигация, корректная работа со скринридерами и масштаб 200%.',
    },
  ],
  landingHowTitle: 'Путь от вопроса до ответа',
  landingHowLead: 'Четыре шага, которые занимают секунды.',
  landingHowSteps: [
    { title: 'Спросите', body: 'Опишите задачу или назовите критерий своими словами.' },
    { title: 'Поиск по WCAG', body: 'Гибридный поиск и реранкер выбирают релевантные фрагменты.' },
    { title: 'Ответ с опорой', body: 'Модель отвечает только по найденным источникам.' },
    {
      title: 'Проверьте ссылки',
      body: 'Каждая цифра [1] ведёт к критерию или Understanding-странице.',
    },
  ],
  landingExamplesTitle: 'Попробуйте прямо сейчас',
  landingExamplesLead: 'Выберите пример — откроется чат с готовым вопросом.',
  landingPreviewQuestion: 'Какой минимальный размер области нажатия?',
  landingPreviewAnswer:
    'Минимальный размер цели нажатия по WCAG 2.5.8 (AA) — 24 × 24 CSS-пикселя.',
  landingPreviewSource: '2.5.8 Target Size (Minimum) · AA',
  landingCtaTitle: 'Готовы задать свой вопрос?',
  landingCtaBody: 'Чат открывается в браузере — регистрация не нужна.',
  landingCtaNote: 'Демо на бесплатном хостинге: первый запуск может занять ~20 секунд.',
  chatDemoBadge: 'Онлайн-демо',
  chatNewDialog: 'Новый диалог',
  chatSidebarLabel: 'Навигация по чату',
  mainLabel: 'Чат',
  conversationLabel: 'История диалога',
  emptyStateTitle: 'Чем помочь с доступностью?',
  emptyState:
    'Задайте вопрос о WCAG 2.2 — о контрасте, клавиатурной навигации или размере целей. Каждый ответ будет со ссылками на W3C.',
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
  footerAttribution: 'Материалы основаны на стандарте',
  footerRepo: 'Репозиторий',
}

const UA: UiStrings = {
  brandName: 'WCAG Assistant',
  appTitle: 'WCAG 2.2 — помічник з доступності',
  appSubtitle: 'Відповіді за WCAG 2.2 з посиланнями на критерії та сторінки Understanding.',
  skipToContent: 'Перейти до вмісту',
  openChat: 'Відкрити чат',
  backHome: 'На головну',
  landingNavFeatures: 'Можливості',
  landingNavHow: 'Як це працює',
  landingNavExamples: 'Приклади',
  landingBadge: 'WCAG 2.2 · русский · українська · English',
  landingTitle: 'Відповіді з WCAG 2.2, яким можна довіряти',
  landingLead:
    'Задайте питання про доступність українською, російською або англійською. Помічник знайде потрібний критерій, відповість за офіційними джерелами W3C і покаже посилання на першоджерела.',
  landingPrimaryCta: 'Відкрити чат',
  landingSecondaryCta: 'Як це працює',
  landingStats: [
    { value: '2.2', label: 'актуальна версія WCAG' },
    { value: '3', label: 'мови спілкування' },
    { value: '100%', label: 'відповідей із посиланнями на W3C' },
  ],
  landingFeaturesTitle: 'Доступність без здогадок',
  landingFeaturesLead:
    'Не переказ із пам’яті моделі, а пошук по корпусу W3C із перевіркою кожної цитати.',
  landingFeatures: [
    {
      title: 'Лише першоджерела',
      body: 'Відповідь будується за нормативними текстами WCAG 2.2 і сторінками Understanding W3C.',
    },
    {
      title: 'Цитати й перевірка',
      body: 'Кожна відповідь посилається на критерії, а посилання ведуть прямо до потрібного розділу стандарту.',
    },
    {
      title: 'Три мови',
      body: 'Запитуйте українською, російською або англійською — відповідь буде мовою питання.',
    },
    {
      title: 'Гібридний пошук',
      body: 'Семантичний пошук і BM25 знаходять потрібний розділ навіть за неточного формулювання.',
    },
    {
      title: 'Чесна відмова',
      body: 'Якщо в джерелах немає відповіді, помічник прямо скаже про це, а не вигадає факт.',
    },
    {
      title: 'Доступний інтерфейс',
      body: 'Контраст AA, клавіатурна навігація, коректна робота зі скринрідерами та масштаб 200%.',
    },
  ],
  landingHowTitle: 'Шлях від питання до відповіді',
  landingHowLead: 'Чотири кроки, які займають секунди.',
  landingHowSteps: [
    { title: 'Запитайте', body: 'Опишіть задачу або назвіть критерій своїми словами.' },
    { title: 'Пошук по WCAG', body: 'Гібридний пошук і реранкер обирають релевантні фрагменти.' },
    { title: 'Відповідь з опорою', body: 'Модель відповідає лише за знайденими джерелами.' },
    {
      title: 'Перевірте посилання',
      body: 'Кожна цифра [1] веде до критерію або сторінки Understanding.',
    },
  ],
  landingExamplesTitle: 'Спробуйте просто зараз',
  landingExamplesLead: 'Виберіть приклад — відкриється чат із готовим питанням.',
  landingPreviewQuestion: 'Який мінімальний розмір області дотику?',
  landingPreviewAnswer:
    'Мінімальний розмір цілі дотику за WCAG 2.5.8 (AA) — 24 × 24 CSS-пікселі.',
  landingPreviewSource: '2.5.8 Target Size (Minimum) · AA',
  landingCtaTitle: 'Готові поставити своє питання?',
  landingCtaBody: 'Чат відкривається в браузері — реєстрація не потрібна.',
  landingCtaNote: 'Демо на безкоштовному хостингу: перший запуск може зайняти ~20 секунд.',
  chatDemoBadge: 'Онлайн-демо',
  chatNewDialog: 'Новий діалог',
  chatSidebarLabel: 'Навігація чату',
  mainLabel: 'Чат',
  conversationLabel: 'Історія діалогу',
  emptyStateTitle: 'Чим допомогти з доступністю?',
  emptyState:
    'Поставте питання про WCAG 2.2 — про контраст, клавіатурну навігацію або розмір цілей. Кожна відповідь буде з посиланнями на W3C.',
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
  footerAttribution: 'Матеріали основані на стандарті',
  footerRepo: 'Репозиторій',
}

const EN: UiStrings = {
  brandName: 'WCAG Assistant',
  appTitle: 'WCAG 2.2 accessibility assistant',
  appSubtitle: 'Answers grounded in WCAG 2.2 with links to criteria and Understanding pages.',
  skipToContent: 'Skip to content',
  openChat: 'Open chat',
  backHome: 'Back to home',
  landingNavFeatures: 'Features',
  landingNavHow: 'How it works',
  landingNavExamples: 'Examples',
  landingBadge: 'WCAG 2.2 · Русский · Українська · English',
  landingTitle: 'Accessibility answers you can trust',
  landingLead:
    'Ask an accessibility question in English, Russian or Ukrainian. The assistant finds the right success criterion, answers from official W3C sources and links every claim to its source.',
  landingPrimaryCta: 'Open chat',
  landingSecondaryCta: 'See how it works',
  landingStats: [
    { value: '2.2', label: 'latest WCAG version' },
    { value: '3', label: 'languages' },
    { value: '100%', label: 'answers linked to W3C' },
  ],
  landingFeaturesTitle: 'Accessibility without guessing',
  landingFeaturesLead:
    'Not a model reciting from memory — retrieval over the W3C corpus with checked citations.',
  landingFeatures: [
    {
      title: 'Primary sources only',
      body: 'Answers are built from normative WCAG 2.2 text and W3C Understanding pages.',
    },
    {
      title: 'Citations you can check',
      body: 'Every answer cites success criteria, and each citation links straight to the standard.',
    },
    {
      title: 'Three languages',
      body: 'Ask in English, Russian or Ukrainian — the answer comes back in the language of the question.',
    },
    {
      title: 'Hybrid retrieval',
      body: 'Semantic search and BM25 find the right section even when the wording is imprecise.',
    },
    {
      title: 'Honest refusals',
      body: 'When the sources do not contain the answer, the assistant says so instead of inventing one.',
    },
    {
      title: 'Accessible by design',
      body: 'AA contrast, keyboard navigation, screen-reader friendly live regions and 200% zoom.',
    },
  ],
  landingHowTitle: 'From question to cited answer',
  landingHowLead: 'Four steps that take seconds.',
  landingHowSteps: [
    { title: 'Ask', body: 'Describe the task or name a success criterion in your own words.' },
    { title: 'Search WCAG', body: 'Hybrid retrieval and a reranker select the relevant passages.' },
    { title: 'Grounded answer', body: 'The model answers using only the retrieved sources.' },
    {
      title: 'Check the links',
      body: 'Every [1] marker opens the success criterion or its Understanding page.',
    },
  ],
  landingExamplesTitle: 'Try it right now',
  landingExamplesLead: 'Pick an example to open the chat with the question pre-filled.',
  landingPreviewQuestion: 'How large must touch targets be?',
  landingPreviewAnswer:
    'WCAG 2.5.8 (AA) requires touch targets of at least 24 × 24 CSS pixels.',
  landingPreviewSource: '2.5.8 Target Size (Minimum) · AA',
  landingCtaTitle: 'Ready to ask your own question?',
  landingCtaBody: 'The chat runs in your browser — no sign-up required.',
  landingCtaNote: 'Demo runs on free hosting: the first request may take ~20 seconds.',
  chatDemoBadge: 'Live demo',
  chatNewDialog: 'New conversation',
  chatSidebarLabel: 'Chat navigation',
  mainLabel: 'Chat',
  conversationLabel: 'Conversation history',
  emptyStateTitle: 'What can I help you with?',
  emptyState:
    'Ask a WCAG 2.2 question — about contrast, keyboard navigation or target sizes, for example. Every answer links back to W3C.',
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
  footerAttribution: 'Built on the',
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
