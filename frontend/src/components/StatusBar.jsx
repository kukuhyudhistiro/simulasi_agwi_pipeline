import { useEffect, useState } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'

// Fixed status bar at the bottom of the window, like a desktop application:
//   [● what the engine is doing] [libraries] [engine + runtime] [version · commit · build date]
// The engine reports its loading phase (onStatus) and the libraries and requests in
// flight (onInfo, engine/activity.js); build info is injected by vite.config.js.

const OP_STAGE = { preprocess: 1, activity: 2, adaptive: 3, kernel: 4, response: 5, max_pooling: 6, final: 7 }

function useEngineInfo(engine) {
  const [info, setInfo] = useState(null)
  useEffect(() => engine.onInfo?.(setInfo), [engine])
  return info
}

const fill = (s, vars) => Object.entries(vars).reduce((a, [k, v]) => a.replaceAll(`{${k}}`, v), s)
const fmtMs = (ms) => (ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${Math.round(ms)} ms`)

export default function StatusBar({ pl }) {
  const { t, lang } = useI18n()
  const info = useEngineInfo(pl.engine)
  const [loadMs, setLoadMs] = useState(null)
  useEffect(() => { if (pl.status.phase === 'ready' && pl.status.ms) setLoadMs(pl.status.ms) }, [pl.status])

  const opName = (op) => (OP_STAGE[op] ? `Stage ${OP_STAGE[op]} · ${t(`stage_short.s${OP_STAGE[op]}`)}` : t(`statusbar.op.${op}`))
  const phase = pl.status.phase
  let state, text
  if (phase === 'error') {
    state = 'bad'; text = `${t('status.error')}: ${pl.status.message}`
  } else if (phase !== 'ready') {
    state = 'load'; text = `${t(`status.${phase}`)}…`
  } else if (pl.error) {
    state = 'bad'; text = pl.error
  } else if (info?.normal) {
    state = 'busy'
    text = `${t('statusbar.computing')}: ${opName(info.op)}…`
    if (info.normal > 1) text += ` ${fill(t('statusbar.queued'), { n: info.normal - 1 })}`
  } else {
    state = 'ok'
    text = t('statusbar.ready')
    if (info?.last) text += ` · ${fill(t('statusbar.last'), { op: opName(info.last.op), ms: fmtMs(info.last.ms) })}${info.last.ok ? '' : ` (${t('statusbar.failed')})`}`
    else if (loadMs) text += ` · ${fill(t('statusbar.loaded_in'), { s: (loadMs / 1000).toFixed(1) })}`
  }

  const rt = pl.meta?.runtime
  const engineText = pl.engine.kind === 'http'
    ? `FastAPI · ${pl.engine.base}`
    : `Pyodide ${__PYODIDE_VERSION__}${rt ? ` · Python ${rt.python}` : ''}`
  const engineTitle = rt ? `Python ${rt.python} · numpy ${rt.numpy} · OpenCV ${rt.opencv} · Pillow ${rt.pillow} (${rt.platform})` : undefined
  const built = new Date(__BUILD_TIME__)
  const builtText = built.toLocaleString(lang === 'id' ? 'id-ID' : 'en-GB', { dateStyle: 'medium', timeStyle: 'short' })

  return (
    <footer className="statusbar">
      <div className={`sb-cell sb-main ${state}`} role="status" aria-live="polite" title={text}>
        <span className={`sb-dot ${state}`} aria-hidden="true" />
        <span className="sb-text">{text}</span>
      </div>
      {info?.low > 0 && (
        <div className="sb-cell sb-bg" title={t('statusbar.background_title')}>
          <span className="sb-dot busy" aria-hidden="true" />
          {fill(t('statusbar.background'), { n: info.low })}
        </div>
      )}
      <div className="sb-cell sb-libs" title={t('statusbar.libs_title')}>
        {info?.libs?.length ? info.libs.join(' · ') : '–'}
        {info?.loading?.length > 0 && <span className="sb-loading">{fill(t('statusbar.loading_libs'), { libs: info.loading.join(', ') })}</span>}
      </div>
      <div className="sb-cell sb-engine" title={engineTitle}>{engineText}</div>
      <div className="sb-cell sb-build" title={`${t('statusbar.build')} ${__BUILD_TIME__}`}>
        v{__APP_VERSION__} · {__BUILD_COMMIT__} · {t('statusbar.build')} {builtText}
      </div>
    </footer>
  )
}
