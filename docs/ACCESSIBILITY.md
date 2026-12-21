# Accessibility notes

This document records what was tested and what is still missing. Automated
tools catch only part of accessibility problems; a green axe run is not proof
that the chat works with a screen reader.

Demo GIFs: [`docs/assets/demo-chat.gif`](assets/demo-chat.gif) and [`docs/assets/demo-audit.gif`](assets/demo-audit.gif).

## Implemented features

- Light-only design system built on Mantine 9 (ready-made accessible
  components, focus rings, inputs, buttons, badges) with Manrope/Inter variable
  fonts and Tabler icons. The previous automatic dark theme was removed.
- Three routes: landing at `/` (hero, features, how it works, HTML-audit promo,
  examples, CTA), chat at `/chat` and HTML audit at `/audit` (deep links are
  served by FastAPI; examples navigate to `/chat?q=...` with the question
  pre-filled).
- Chat uses document-level scrolling instead of a fixed inner scroll box; the
  composer sits in normal flow after the messages (no overlay) and the page
  auto-scrolls only while the user is near the bottom.
- Loading animations (chat typing dots, audit typing dots + shimmer skeletons,
  button spinner, scroll reveals, message/card entrances) are decorative or
  mirrored by the polite live region; all animations and transitions are
  disabled under `prefers-reduced-motion`. Refusal answers show no
  source list; all links/buttons/selects use a pointer cursor and the header
  language switcher is a compact select with an accessible name.
- Landmarks: `header`, `main`, `footer`; one `h1` per page; headings in order.
- Skip link to `#main`.
- Interface language switcher (RU/UA/EN); `<html lang>` uses BCP-47 (`ru`,
  `uk`, `en`) while the internal locale code for Ukrainian remains `ua`.
- The conversation is a `role="log"` with `aria-live="off"`. Tokens update
  visually without being announced; one polite live region announces completion
  (“Answer ready, N sources” / “Відповідь готова…” / “Ответ готов…”), refusal,
  stop and errors.
- Citation markers `[1]` in answers are real links with accessible names
  (“Source 1: 1.4.3 Contrast (Minimum), level AA”), not bare numbers.
- Sources are a keyboard-accessible list of links.
- Visible focus (`:focus-visible`, 3px outline), light/dark tokens, AA contrast
  for text and controls, `prefers-reduced-motion` support, minimum 24×24 CSS px
  targets, 320 CSS px reflow and 200% root text size checks.
- Composer: visible label, hint, character counter, Enter sends, Shift+Enter
  adds a line, a visible “Stop generating” button aborts the stream.

## Automated coverage

### Unit and component tests

```bash
cd frontend
npm run lint        # ESLint + eslint-plugin-jsx-a11y
npm test            # Vitest + Testing Library + jest-axe
```

Covered:
- i18n dictionaries have the same keys; examples and `lang` mapping;
- SSE parsing across chunk boundaries and API error mapping;
- citation links vs unknown markers;
- streaming answer, citation links, one completion announcement;
- stop/abort behavior and localized announcement;
- refusal announcement;
- axe checks before and after an answer.

### End-to-end tests

```bash
cd frontend
npx playwright install chromium
npm run test:e2e
```

Covered against a stub SSE API:
- landing page has no axe violations and an example button opens
  `/chat?q=...` with the question pre-filled;
- HTML audit page runs a mocked audit, renders a cited violation and passes axe
  before and after;
- the full send → sources → answer flow on `/chat` with axe checks before and
  after;
- skip link is the first tab stop;
- language switcher changes `<html lang>` to `uk`;
- no horizontal overflow at 320 CSS px and with the root font size at 200%
  (chat layout);
- no blank space below the footer after several messages.

### Contrast check

Computed for the light-only design tokens (WCAG AA text needs 4.5:1; large text
3:1):

| Pair | Ratio |
| --- | ---: |
| Ink `#101828` / page background `#f6f7fb` | 16.58 |
| Ink / surface `#ffffff` | 17.75 |
| Muted `#475467` / page background | 7.18 |
| Muted / surface | 7.69 |
| White / brand button `#4338ca` | 7.90 |
| Brand link `#4338ca` / surface | 7.90 |
| Brand strong `#3730a3` / brand soft `#eef2ff` | 8.88 |
| Level A badge `#0b5a52` / `#e6f5f2` | 7.20 |
| Level AA badge `#3730a3` / `#eef2ff` | 8.88 |
| Level AAA badge `#5b21b6` / `#f4f0ff` | 8.02 |
| CTA note `#e0e7ff` / CTA gradient mid `#4338ca` | 6.41 |
| Error `#b42318` / notice background `#fff6e8` | 6.14 |

## Manual checklist

Status in this environment (macOS 12, Chromium 1091 via Playwright 1.40):

- **Keyboard-only:** partially verified automatically (skip link, language
  switcher, 320px/200% layout). A full human pass through landing → chat →
  examples → textarea → Send → sources → Stop is **still pending**.
- **VoiceOver (macOS):** **not run**. Screen-reader automation is not available
  in this environment, and a recorded VoiceOver session must be done by a human.
  Checklist:
  1. Turn VoiceOver on (`Cmd+F5`) and open the app in Safari/Chrome.
  2. Confirm the skip link, landmarks, headings and language switch are
     announced.
  3. Send a question; confirm tokens are **not** announced one by one and that
     one completion message is announced.
  4. Confirm the refusal, stop and error messages are announced.
  5. Tab to a citation `[1]` and a source link; confirm the accessible names.
- **Forced colors / high contrast:** not tested.
- **Safari and Firefox:** manual smoke not run; only Chromium was automated.
- **Zoom:** 200% is approximated by changing the root font size in Chromium;
  browser-level zoom should still be checked manually.

## Known gaps and honesty

- axe and jest-axe cannot judge whether announcements are useful or correctly
  timed; that needs a screen-reader pass.
- Live-region behavior differs between screen readers; the current design
  deliberately keeps the log silent and announces once at the end.
- The chat sends the question as-is; the backend strips bidi/zero-width
  characters and validates citations.
- The demo GIF is generated with `npm run demo:gif` against a stub SSE stream, so
  it shows the UI behavior, not a live model response.
