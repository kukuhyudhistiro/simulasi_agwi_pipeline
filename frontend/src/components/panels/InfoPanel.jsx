import { useState } from 'react'
import { useI18n } from '../../i18n/I18nContext.jsx'
import FormulaPanel from './FormulaPanel.jsx'
import CodePanel from './CodePanel.jsx'

// Right-hand panel of the Pipeline page: one tab strip for the explanation of the
// active stage. Formula (KaTeX, paper vs code notes) | Code (Python that runs,
// Algorithm 1) | Info (parameters used, fidelity checks, image, provenance).
// The chosen tab is kept in localStorage.
const TABS = ['formula', 'code', 'info']

const fmtVal = (v) => {
  if (v == null) return '–'
  if (typeof v === 'number') return Number.isInteger(v) ? String(v) : String(+v.toFixed(6))
  if (typeof v === 'boolean') return v ? 'true' : 'false'
  if (Array.isArray(v)) return v.length ? v.join(', ') : '–'
  return String(v)
}

function InfoTab({ res, image }) {
  const { t, pick } = useI18n()
  if (!res) return <p className="pending">{t('visual.computing')}</p>
  const p = res.params_resolved ?? {}
  const checks = res.fidelity ?? []
  const meta = image?.image
  return (
    <div className="info-tab">
      <h4>{t('info.params')}</h4>
      <table className="tbl kvt">
        <tbody>
          {Object.entries(p).filter(([, v]) => v == null || typeof v !== 'object' || Array.isArray(v)).map(([k, v]) => (
            <tr key={k}><td><code>{k}</code></td><td>{fmtVal(v)}</td></tr>
          ))}
        </tbody>
      </table>
      <h4>{t('info.fidelity')}</h4>
      {checks.length ? (
        <ul className="checks">
          {checks.map((c, i) => (
            <li key={i} className={c.pass ? 'ok' : 'bad'}>
              {c.pass ? '✓' : '✗'} {c.check} <span className="muted">max |Δ| = {fmtVal(c.max_abs_diff)}</span>
            </li>
          ))}
        </ul>
      ) : <p className="muted small">{t('info.no_checks')}</p>}
      {meta && (
        <>
          <h4>{t('info.image')}</h4>
          <p className="small">
            {meta.width}×{meta.height} · {meta.label ?? meta.sample ?? meta.name ?? meta.source}
            {meta.n_gt ? ` · GT ${meta.n_gt}` : ''}{meta.note ? ` · ${pick(meta.note)}` : ''}
          </p>
        </>
      )}
      {res.provenance && (
        <>
          <h4>{t('info.provenance')}</h4>
          <p className="small"><code>{res.provenance.reference}</code>
            {Number.isFinite(res.timing_ms?.compute) && <span className="muted"> · {t('info.compute')} {res.timing_ms.compute.toFixed(0)} ms</span>}</p>
        </>
      )}
    </div>
  )
}

export default function InfoPanel({ stage, frame, res, image }) {
  const { t } = useI18n()
  const [tab, setTabState] = useState(() => (TABS.includes(localStorage.getItem('info-tab')) ? localStorage.getItem('info-tab') : 'formula'))
  const setTab = (x) => { localStorage.setItem('info-tab', x); setTabState(x) }
  const nChecks = res?.fidelity?.length ?? 0
  const failed = res?.fidelity?.filter((c) => !c.pass).length ?? 0
  return (
    <section className="panel info">
      <div className="info-tabs" role="tablist">
        {TABS.map((x) => (
          <button key={x} role="tab" aria-selected={tab === x} className={tab === x ? 'active' : ''} onClick={() => setTab(x)}>
            {t(`panel.${x}`)}
            {x === 'info' && nChecks > 0 && <span className={`dot ${failed ? 'bad' : 'ok'}`}>{failed ? '✗' : '✓'}</span>}
          </button>
        ))}
      </div>
      <div className="info-body">
        {tab === 'formula' && <FormulaPanel stage={stage} frame={frame} />}
        {tab === 'code' && <CodePanel stage={stage} refs={res?.code} />}
        {tab === 'info' && <InfoTab res={res} image={image} />}
      </div>
    </section>
  )
}
