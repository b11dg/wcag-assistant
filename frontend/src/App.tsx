import { MantineProvider } from '@mantine/core'
import { useEffect, useState } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { getStrings, htmlLang, initialLocale, persistLocale } from './i18n/strings'
import { AuditPage } from './pages/AuditPage'
import { ChatPage } from './pages/ChatPage'
import { LandingPage } from './pages/LandingPage'
import { theme } from './theme'
import type { Locale } from './types'

function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    document.documentElement.scrollTop = 0
    document.body.scrollTop = 0
  }, [pathname])
  return null
}

function App() {
  const [locale, setLocale] = useState<Locale>(initialLocale)
  const strings = getStrings(locale)

  useEffect(() => {
    document.documentElement.lang = htmlLang(locale)
    persistLocale(locale)
  }, [locale])

  return (
    <MantineProvider theme={theme} forceColorScheme="light">
      <a className="skip-link" href="#main">
        {strings.skipToContent}
      </a>
      <ScrollToTop />
      <Routes>
        <Route
          path="/"
          element={
            <LandingPage locale={locale} strings={strings} onLocaleChange={setLocale} />
          }
        />
        <Route
          path="/chat"
          element={<ChatPage locale={locale} strings={strings} onLocaleChange={setLocale} />}
        />
        <Route
          path="/audit"
          element={<AuditPage locale={locale} strings={strings} onLocaleChange={setLocale} />}
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </MantineProvider>
  )
}

export default App
