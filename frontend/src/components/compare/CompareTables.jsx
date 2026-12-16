import { useState } from 'react'
import { useI18n } from '../../i18n/I18nContext.jsx'
import { DATASETS, ENTRY_INFO, SERIES, TABLE4, TABLE4_USED, TABLE56, TABLE7, TABLE8 } from '../../content/paperTables.js'

// Three tabs: the numbers computed here (this image or the pooled BSDS500 samples), the
// manuscript's table for the group (Tables 5-7, 8 or 4, copied, not computed), and the
// per-image F of the pooled set.
const f4 = (v) => (v == null || !Number.isFinite(v) ? '–' : v.toFixed(4))
const f3 = (v) => (v == null ? '–' : v.toFixed(3))

export function Swatch({ id }) {
  const s = SERIES[id]
  return <span className={`sw ${s?.dash ? 'dashed' : ''}`} style={{ color: `var(--s${s?.slot ?? 0})` }} aria-hidden="true" />
}

// Manuscript ODS of an entry: Table 5 or 6 (method, by dataset), Table 8 (ablation) or
// Table 4 (grid). Extra variants (canny_soft, pc6, other run_ablation.py rows) have none.
export function paperOds(group, m, ds) {
  if (!m.table) return undefined
  if (group === 'method') return TABLE56[ds]?.[m.table]?.ods[0]
  if (group === 'ablation') return TABLE8[m.table]?.[0]
  if (group === 'grid') return TABLE4[m.table]?.[0]
  return undefined
}
const REF = { method: 'agwi', ablation: 'A1_AGWi_full', grid: TABLE4_USED }   // ratio denominator
const PAPER_TABLE = { method: { bsds500: 5, uded: 6 }, ablation: 8, grid: 4 }
// competition ranking (1 = highest ODS; equal values share a rank)
const ranks = (vals) => vals.map((v) => 1 + vals.filter((x) => x > v).length)
// pairs ordered the same way in both lists, among pairs untied in both
function concordance(a, b) {
  let same = 0, n = 0
  for (let i = 0; i < a.length; i++) {
    for (let j = i + 1; j < a.length; j++) {
      if (a[i] === a[j] || b[i] === b[j]) continue
      n += 1
      if (Math.sign(a[i] - a[j]) === Math.sign(b[i] - b[j])) same += 1
    }
  }
  return { same, n }
}

const best = (rows, key) => Math.max(...rows.map((r) => r[key]).filter((v) => v != null && Number.isFinite(v)))

function SimTable({ group, ds, entries, summaries, tIndex, scopeLabel, focus, onFocus, label }) {
  const { t, pick } = useI18n()
  const rows = entries.filter((m) => summaries?.[m.id]).map((m) => {
    const s = summaries[m.id]
    return { m, ods: s.ods, ois: s.ois, ap: s.ap, ods_t: s.ods_t, ft: s.F[tIndex], paper: paperOds(group, m, ds) }
  })
  if (!rows.length) return <p className="pending">{t('visual.computing')}</p>
  const b = Object.fromEntries(['ods', 'ois', 'ap', 'ft'].map((k) => [k, best(rows, k)]))
  // ranks and ratios only among rows that have a manuscript value, so both sides rank the same set
  const paired = rows.filter((r) => r.paper != null && Number.isFinite(r.ods))
  const rs = ranks(paired.map((r) => r.ods))
  const rp = ranks(paired.map((r) => r.paper))
  const rank = Object.fromEntries(paired.map((r, i) => [r.m.id, [rs[i], rp[i]]]))
  const ref = paired.find((r) => r.m.id === REF[group])
  const refLabel = ref ? label(ref.m) : null
  const cc = paired.length > 1 ? concordance(paired.map((r) => r.ods), paired.map((r) => r.paper)) : null
  const tableNo = group === 'method' ? PAPER_TABLE.method[ds] : PAPER_TABLE[group]
  const src = `${t('cmp.table')} ${tableNo}${group === 'method' ? `, ${ds === 'uded' ? 'UDED' : 'BSDS500'}` : ''}`
  return (
    <>
      <p className="muted small">{scopeLabel}</p>
      <table className="tbl cmp">
        <thead><tr><th>{t('cmp.method')}</th><th>ODS</th><th>OIS</th><th>AP</th><th>t (ODS)</th><th>F @ t = {((tIndex + 1) / 100).toFixed(2)}</th>
          {paired.length > 0 && <th title={t('cmp.rank_title')}>{t('cmp.rank_head')}<br /><span className="muted small">{t('cmp.sim_vs_paper')}</span></th>}
          {ref && <th title={t('cmp.ratio_title')}>ODS ÷ {refLabel}<br /><span className="muted small">{t('cmp.sim_vs_paper')}</span></th>}
        </tr></thead>
        <tbody>
          {rows.map(({ m, ...r }) => (
            <tr key={m.id} className={focus === m.id ? 'hl' : ''} onClick={() => onFocus(m.id)} title={pick(ENTRY_INFO[m.id]?.info)}>
              <td><Swatch id={m.id} /> {label(m)}</td>
              {['ods', 'ois', 'ap'].map((k) => <td key={k} className={r[k] === b[k] ? 'best' : ''}>{f4(r[k])}</td>)}
              <td>{r.ods_t == null ? '–' : r.ods_t.toFixed(2)}</td>
              <td className={r.ft === b.ft ? 'best' : ''}>{f4(r.ft)}</td>
              {paired.length > 0 && (rank[m.id]
                ? <td className={`pair ${rank[m.id][0] === rank[m.id][1] ? 'same' : 'off'}`}>{rank[m.id][0]} <span className="muted">/</span> {rank[m.id][1]}</td>
                : <td className="muted">–</td>)}
              {ref && (rank[m.id]
                ? <td className="pair">{(r.ods / ref.ods).toFixed(3)} <span className="muted">/</span> {(r.paper / ref.paper).toFixed(3)}</td>
                : <td className="muted">–</td>)}
            </tr>
          ))}
        </tbody>
      </table>
      {cc && cc.n > 0 && (
        <p className={`rank-summary ${cc.same === cc.n ? 'same' : ''}`}>
          {t('cmp.rank_summary').replace('{c}', cc.same).replace('{n}', cc.n).replace('{src}', src)}
        </p>
      )}
      {paired.length > 0 && <p className="muted small">{t(group === 'grid' ? 'cmp.rank_note_grid' : 'cmp.rank_note')}</p>}
      <p className="muted small">{t('cmp.sim_note')}</p>
    </>
  )
}

function MethodPaper({ ds: ds0, entries, focus, onFocus, label }) {
  const { t, pick } = useI18n()
  const [ds, setDs] = useState(ds0 ?? 'bsds500')
  const d = DATASETS.find((x) => x.id === ds)
  const rows = entries.filter((m) => TABLE56[ds][m.table])
  const b = (k) => Math.max(...rows.map((m) => TABLE56[ds][m.table][k][0]))
  return (
    <>
      <div className="seg small-seg">
        {DATASETS.map((x) => <button key={x.id} className={ds === x.id ? 'active' : ''} onClick={() => setDs(x.id)}>{x.label}</button>)}
      </div>
      <p className="muted small">{pick(d.note)} · {t('cmp.paper_source')}</p>
      <table className="tbl cmp">
        <thead><tr><th>{t('cmp.method')}</th><th>ODS [95% CI]</th><th>OIS</th><th>AP</th><th>{t('cmp.t7_head')}</th></tr></thead>
        <tbody>
          {rows.map((m) => {
            const v = TABLE56[ds][m.table]
            const w = TABLE7[ds][m.table]
            return (
              <tr key={m.id} className={focus === m.id ? 'hl' : ''} onClick={() => onFocus(m.id)} title={pick(ENTRY_INFO[m.id]?.info)}>
                <td><Swatch id={m.id} /> {label(m)}</td>
                {['ods', 'ois', 'ap'].map((k) => (
                  <td key={k} className={v[k][0] === b(k) ? 'best' : ''}>{f3(v[k][0])}{k === 'ods' && <span className="muted ci"> [{f3(v[k][1])}, {f3(v[k][2])}]</span>}</td>
                ))}
                <td className="small">{w ? `${w[0]}, p ${w[1]}, δ ${w[2]} (${t(`cmp.effect_${w[3]}`)})` : '–'}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="muted small">{t('cmp.paper_notes_method')}</p>
    </>
  )
}

function AblationPaper({ entries, focus, onFocus, label }) {
  const { t, pick } = useI18n()
  const rows = entries.filter((m) => TABLE8[m.table])
  return (
    <>
      <p className="muted small">{t('cmp.paper_source8')}</p>
      <table className="tbl cmp">
        <thead><tr><th>{t('cmp.variant')}</th><th>ODS</th><th>{t('cmp.diff')}</th><th>p</th></tr></thead>
        <tbody>
          {rows.map((m) => {
            const v = TABLE8[m.table]
            return (
              <tr key={m.id} className={focus === m.id ? 'hl' : ''} onClick={() => onFocus(m.id)} title={pick(ENTRY_INFO[m.id]?.info)}>
                <td><Swatch id={m.id} /> {label(m)}</td>
                <td className={v[0] === 0.540 ? 'best' : ''}>{f3(v[0])}</td><td>{v[1]}</td><td>{v[2]}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="muted small">{t('cmp.paper_notes_ablation')}</p>
    </>
  )
}

function GridPaper({ entries, focus, onFocus, label }) {
  const { t, pick } = useI18n()
  const rows = entries.filter((m) => TABLE4[m.table])
  const b = (i) => Math.max(...rows.map((m) => TABLE4[m.table][i]))
  return (
    <>
      <p className="muted small">{t('cmp.paper_source4')}</p>
      <table className="tbl cmp">
        <thead><tr><th>{t('cmp.setting')}</th><th>ODS</th><th>OIS</th><th>AP</th><th>{t('cmp.std_f')}</th></tr></thead>
        <tbody>
          {rows.map((m) => {
            const v = TABLE4[m.table]
            return (
              <tr key={m.id} className={focus === m.id ? 'hl' : ''} onClick={() => onFocus(m.id)} title={pick(ENTRY_INFO[m.id]?.info)}>
                <td><Swatch id={m.id} /> {label(m)}{m.table === TABLE4_USED ? ' †' : ''}</td>
                {[0, 1, 2].map((i) => <td key={i} className={v[i] === b(i) ? 'best' : ''}>{f3(v[i])}</td>)}
                <td>{f3(v[3])}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="muted small">{t('cmp.paper_notes_grid')}</p>
    </>
  )
}

function PerImageTable({ entries, setResult, labels, focus, onFocus, label }) {
  const { t } = useI18n()
  if (!setResult) return <p className="muted">{t('cmp.per_image_need_set')}</p>
  const names = setResult.set
  const shown = entries.filter((m) => setResult.methods[m.id])
  return (
    <>
      <p className="muted small">{t('cmp.per_image_note')}</p>
      <table className="tbl cmp">
        <thead><tr><th>{t('cmp.method')}</th>{names.map((n) => <th key={n}>{labels[n] ?? n}</th>)}</tr></thead>
        <tbody>
          {shown.map((m) => (
            <tr key={m.id} className={focus === m.id ? 'hl' : ''} onClick={() => onFocus(m.id)}>
              <td><Swatch id={m.id} /> {label(m)}</td>
              {names.map((n) => {
                const v = setResult.methods[m.id].per_image[n].ods
                const bb = Math.max(...shown.map((x) => setResult.methods[x.id].per_image[n].ods))
                return <td key={n} className={v === bb ? 'best' : ''}>{f4(v)}</td>
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}

export default function CompareTables({ group, ds, entries, summaries, setResult, tIndex, scopeLabel, sampleLabels, focus, onFocus, label }) {
  const { t } = useI18n()
  const [tab, setTab] = useState('sim')
  const props = { entries, focus, onFocus, label }
  return (
    <section className="panel cmp-tables">
      <div className="info-tabs" role="tablist">
        {['sim', 'paper', 'per_image'].map((x) => (
          <button key={x} role="tab" aria-selected={tab === x} className={tab === x ? 'active' : ''} onClick={() => setTab(x)}>{t(`cmp.tab_${x === 'paper' ? `paper_${group}` : x}`)}</button>
        ))}
      </div>
      <div className="info-body">
        {tab === 'sim' && <SimTable {...props} group={group} ds={ds} summaries={summaries} tIndex={tIndex} scopeLabel={scopeLabel} />}
        {tab === 'paper' && group === 'method' && <MethodPaper key={ds} {...props} ds={ds} />}
        {tab === 'paper' && group === 'ablation' && <AblationPaper {...props} />}
        {tab === 'paper' && group === 'grid' && <GridPaper {...props} />}
        {tab === 'per_image' && <PerImageTable {...props} setResult={setResult} labels={sampleLabels} />}
      </div>
    </section>
  )
}
