import { useEffect, useRef, useState } from 'react'
import { useI18n } from '../../i18n/I18nContext.jsx'

// Numerical trace of the selected pixel, shown as a terminal under the
// visualization: every formula evaluated with the engine's real numbers. Steps of
// earlier stages are dimmed, those of the active stage normal, those of the active
// frame highlighted; the terminal scrolls to the first highlighted step. Dark in
// both themes (terminal colours are fixed, see .terminal in app.css).
const show = (v) => {
  if (v == null) return '–'
  if (typeof v === 'number') {
    if (Number.isInteger(v)) return String(v)
    if (v !== 0 && Math.abs(v) < 1e-3) return v.toExponential(3)
    return String(+v.toFixed(6))
  }
  if (typeof v === 'boolean') return v ? 'true' : 'false'
  if (Array.isArray(v)) return `[${v.map(show).join(', ')}]`
  if (typeof v === 'object') return Object.entries(v).map(([k, x]) => `${k}=${show(x)}`).join(' ')
  return String(v)
}

export default function TracePanel({ trace, stage, frame, pixel, busy }) {
  const { t, pick } = useI18n()
  const box = useRef(null)
  const [tall, setTall] = useState(() => localStorage.getItem('terminal-tall') === '1')
  const toggle = () => { localStorage.setItem('terminal-tall', tall ? '0' : '1'); setTall(!tall) }
  useEffect(() => {
    const b = box.current
    const el = b?.querySelector('.ln.hl') ?? b?.querySelector('.ln.cur')
    if (el && b) b.scrollTop = el.offsetTop - b.offsetTop - 8
  }, [trace, stage.n, frame.key, tall])
  return (
    <section className={`terminal ${tall ? 'tall' : ''}`} aria-label={t('panel.trace')}>
      <div className="term-bar">
        <span className="term-dots" aria-hidden="true"><i /><i /><i /></span>
        <span className="term-title">{t('panel.trace')}</span>
        <span className="term-hint">{t('trace.hint')}</span>
        <button className="term-btn" onClick={toggle} aria-pressed={tall}>{tall ? t('trace.shrink') : t('trace.expand')}</button>
      </div>
      <div className="term-body" ref={box}>
        <div className="ln prompt">
          <span className="ps">$</span> trace --pixel {pixel ? `${pixel[0]},${pixel[1]}` : '–'} --stage {stage.n}
        </div>
        {!trace && <div className="ln dim">{busy ? t('visual.computing') : '–'}</div>}
        {trace?.steps.map((s, i) => {
          const cur = (s.stage ?? 1) === stage.n
          const hl = cur && frame.formulas.some((f) => s.formula.includes(f))
          return (
            <div key={i} className={`ln ${cur ? 'cur' : 'past'} ${hl ? 'hl' : ''}`}>
              <span className="fid">[{s.formula}]</span> <span className="expr">{s.expr}</span>
              {s.inputs && Object.keys(s.inputs).length > 0 && <span className="in">  {show(s.inputs)}</span>}
              <span className="out">  → {show(s.output)}</span>
              {s.note && <span className="note">  # {pick(s.note)}</span>}
            </div>
          )
        })}
        {trace?.decision && stage.n >= 6 && (
          <div className={`ln decision ${trace.decision.kept ? 'ok' : 'bad'}`}>
            {trace.decision.kept ? '✓' : '✗'} {pick(trace.decision.reason)}
          </div>
        )}
      </div>
    </section>
  )
}
