import katex from 'katex'
import { useI18n } from '../../i18n/I18nContext.jsx'
import { formulasById } from '../../content/formulaRegistry.js'

// Role macros used in formulas.json: input / parameter / intermediate / output.
const MACROS = {
  '\\vin': '\\htmlClass{v-in}{#1}',
  '\\vpar': '\\htmlClass{v-par}{#1}',
  '\\vmid': '\\htmlClass{v-mid}{#1}',
  '\\vout': '\\htmlClass{v-out}{#1}',
}
const render = (tex) =>
  katex.renderToString(tex, {
    displayMode: true,
    throwOnError: false,
    macros: MACROS,
    trust: (ctx) => ctx.command === '\\htmlClass',
    strict: false,
  })

export default function FormulaPanel({ stage, frame }) {
  const active = new Set(frame?.formulas ?? [])
  const { t, pick } = useI18n()
  return (
    <div className="formula-list">
      <div className="legend">
        {['in', 'par', 'mid', 'out'].map((r) => (
          <span key={r} className={`chip v-${r}`}>{t(`role.${r}`)}</span>
        ))}
      </div>
      {stage.formulas.map((id) => {
        const f = formulasById[id]
        if (!f) return <article key={id} className="formula"><header><span className="fid">{id}</span></header></article>
        return (
          <article key={id} className={`formula ${active.has(id) ? 'active' : ''}`}>
            <header>
              <span className="fid">{f.eq ? `${id} · Eq. (${f.eq})` : id}</span>
              <span>{pick(f.title)}</span>
              <span className="muted">§{f.section}</span>
            </header>
            <div dangerouslySetInnerHTML={{ __html: render(f.latex) }} />
            {f.code_note && (
              <p className="note"><strong>{t('panel.paper_vs_code')}:</strong> {pick(f.code_note)}</p>
            )}
          </article>
        )
      })}
    </div>
  )
}
