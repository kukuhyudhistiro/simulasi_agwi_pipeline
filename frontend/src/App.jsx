import { useState } from 'react'
import { useI18n } from './i18n/I18nContext.jsx'
import PipelinePage from './pages/PipelinePage.jsx'
import { usePipeline } from './hooks/usePipeline.js'
import AboutPage from './pages/AboutPage.jsx'
import ComparePage from './pages/ComparePage.jsx'
import ErrorBoundary from './components/ErrorBoundary.jsx'
import StatusBar from './components/StatusBar.jsx'
import { useTheme } from './theme/ThemeContext.jsx'

export default function App() {
  const { t, lang, setLang } = useI18n()
  const { theme, setTheme } = useTheme()
  const [page, setPage] = useState('pipeline')
  // One pipeline state for all pages: the chosen image carries over.
  const pl = usePipeline()
  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <strong>A-GWi</strong>
          <span className="muted">{t('app.subtitle')}</span>
        </div>
        <nav className="tabs">
          {['pipeline', 'compare', 'about'].map((p) => (
            <button key={p} className={page === p ? 'active' : ''} onClick={() => setPage(p)}>
              {t(`nav.${p}`)}
            </button>
          ))}
        </nav>
        <div className="lang theme" role="group" aria-label={t('app.theme')}>
          {['light', 'dark'].map((m) => (
            <button key={m} className={theme === m ? 'active' : ''} aria-pressed={theme === m} onClick={() => setTheme(m)}>
              {m === 'light' ? '☀︎' : '☾'} {t(`app.theme_${m}`)}
            </button>
          ))}
        </div>
        <div className="lang" role="group" aria-label={t('app.language')}>
          {['id', 'en'].map((l) => (
            <button key={l} className={lang === l ? 'active' : ''} onClick={() => setLang(l)}>
              {l.toUpperCase()}
            </button>
          ))}
        </div>
      </header>
      <main><ErrorBoundary name={page} resetKey={page}>{page === 'pipeline' ? <PipelinePage pl={pl} /> : page === 'compare' ? <ComparePage pl={pl} /> : <AboutPage />}</ErrorBoundary></main>
      <StatusBar pl={pl} />
    </div>
  )
}
