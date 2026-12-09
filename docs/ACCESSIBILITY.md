# Accessibility notes

This document records what was tested and what is still missing. Automated
tools catch only part of accessibility problems; a green axe run is not proof
that the chat works with a screen reader.

The demo GIF is [`docs/demo.gif`](demo.gif).

## Implemented features

- Landmarks: `header`, `main`, `footer`; one `h1`; headings in order.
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
- the full send → sources → answer flow with axe checks before and after;
- skip link is the first tab stop;
- language switcher changes `<html lang>` to `uk`;
- no horizontal overflow at 320 CSS px;
- no horizontal overflow with the root font size at 200%.

### Contrast check

Computed for the design tokens (WCAG AA text needs 4.5:1; large text 3:1):

| Pair | Ratio |
| --- | ---: |
| Light text / background | 15.15 |
| Light text / surface | 15.97 |
| Light muted / background | 6.61 |
| White / accent button | 8.04 |
| Light accent link / surface | 8.04 |
| Dark text / background | 16.30 |
| Dark text / surface | 14.58 |
| Dark muted / surface | 8.90 |
| Dark accent button text / accent | 8.26 |
| Light focus ring / surface | 5.02 |
| Dark focus ring / background | 10.69 |

## Manual checklist

Status in this environment (macOS 12, Chromium 1091 via Playwright 1.40):

- **Keyboard-only:** partially verified automatically (skip link, language
  switcher, 320px/200% layout). A full human pass through examples → textarea →
  Send → sources → Stop is **still pending**.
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
