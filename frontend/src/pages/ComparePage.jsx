import { useEffect, useMemo, useState } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'
import ImageSource from '../components/ImageSource.jsx'
import MapCanvas from '../components/canvas/MapCanvas.jsx'
import PRChart from '../components/compare/PRChart.jsx'
import CompareTables, { Swatch } from '../components/compare/CompareTables.jsx'
import { DEFAULT_FOCUS, DEFAULT_SHOWN, ENTRY_INFO } from '../content/paperTables.js'

// Comparison and ablation (Tables 4, 5-7 and 8 of the manuscript) on the image chosen on
// either page. Maps: computed live (agwi.compare; A-GWi variants through agwi.vec) and
// checked against the native maps by SHA-256. PR curves and ODS/OIS/AP: evaluate_v2 on
// the 99 thresholds, from the native precomputation for the bundled samples, otherwise
// computed here in parts at low priority.
const INVERTED = [255, 0]          // maps shown inverted, as Figs. 8-9
const FADED = [600, 0]             // inverted and light, as background of the TP/FP/FN overlay
const DS = { bsds500: 'BSDS500', uded: 'UDED' }
const PART = 9                     // thresholds per live curve request

function useCompare(pl, group, ids, scope) {
  const { engine, image, meta } = pl
  const key = image?.image_key
  const sample = image?.image?.sample
  const hasStored = !!(sample && meta?.samples?.[sample]?.compare)
  // pooled scope: the dataset of the chosen image (UDED, Table 6) or else BSDS500 (Table 5)
  const setGroup = meta?.samples?.[sample]?.group === 'uded' ? 'uded' : 'bsds500'
  const setNames = useMemo(() => Object.entries(meta?.samples ?? {}).filter(([, s]) => s.group === setGroup && s.compare).map(([k]) => k), [meta, setGroup])
  const setKey = `${setGroup}|${group}`
  const [maps, setMaps] = useState({})          // `${key}|${id}` -> {u8 array, info}
  const [checks, setChecks] = useState({})      // `${key}|${id}` -> fidelity check
  const [curves, setCurves] = useState({})      // `${key or set}|${id}` -> summary
  const [setRes, setSetRes] = useState({})      // group -> compare_curves(set) result
  const [progress, setProgress] = useState(null)
  const [err, setErr] = useState(null)
  const idsKey = ids.join(',')

  // maps of the shown entries, one request each so they appear one by one
  useEffect(() => {
    if (!key) return undefined
    let alive = true
    ;(async () => {
      for (const id of ids) {
        if (!alive) return
        if (maps[`${key}|${id}`]) continue
        const r = await engine.run('compare_maps', { image: { image_key: key }, methods: [id] })
        if (!alive) return
        setMaps((m) => ({ ...m, [`${key}|${id}`]: { arr: r.arrays[id], info: r.methods[id] } }))
        if (r.fidelity?.[0]) setChecks((c) => ({ ...c, [`${key}|${id}`]: r.fidelity[0] }))
      }
    })().catch((e) => alive && setErr(e.message))
    return () => { alive = false }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [engine, key, idsKey])

  // PR curves: this image (stored, or live in parts) or the pooled BSDS500 samples
  useEffect(() => {
    if (!key || !meta) return undefined
    let alive = true
    const all = (meta.compare_entries ?? []).filter((e) => e.group === group).map((e) => e.id)
    if (scope === 'set') {
      if (setRes[setKey] || !setNames.length) return undefined
      engine.run('compare_curves', { set: setNames, methods: all })
        .then((r) => alive && setSetRes((s) => ({ ...s, [setKey]: r }))).catch((e) => alive && setErr(e.message))
      return () => { alive = false }
    }
    if (!image?.image?.n_gt) return undefined
    if (hasStored) {
      if (all.every((id) => curves[`${key}|${id}`])) return undefined
      engine.run('compare_curves', { image: { image_key: key }, methods: all })
        .then((r) => alive && setCurves((c) => ({ ...c, ...Object.fromEntries(Object.entries(r.methods).map(([id, s]) => [`${key}|${id}`, s])) })))
        .catch((e) => alive && setErr(e.message))
      return () => { alive = false }
    }
    ;(async () => {                       // no precomputation: live, shown entries only
      for (const [i, id] of ids.entries()) {
        if (curves[`${key}|${id}`]) continue
        let r
        for (let p = 0; p < 99; p += PART) {
          if (!alive) return
          setProgress([i, ids.length, p])
          r = await engine.run('compare_curves', { image: { image_key: key }, method: id, part: [p, p + PART] }, { priority: 'low' })
        }
        if (alive && r?.summary) setCurves((c) => ({ ...c, [`${key}|${id}`]: r.summary }))
      }
      if (alive) setProgress(null)
    })().catch((e) => alive && setErr(e.message))
    return () => { alive = false }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [engine, key, meta, group, scope, idsKey, hasStored])

  const summaries = scope === 'set' ? setRes[setKey]?.methods
    : Object.fromEntries(Object.entries(curves).filter(([k]) => k.startsWith(`${key}|`)).map(([k, v]) => [k.slice(key.length + 1), v]))
  return {
    map: (id) => maps[`${key}|${id}`], check: (id) => checks[`${key}|${id}`], summaries,
    setRes: setRes[setKey], setNames, setGroup, hasStored, err, progress,
  }
}

function FocusView({ pl, cmp, id, tIndex, label }) {
  const { t, pick } = useI18n()
  const [ev, setEv] = useState(null)
  const [verify, setVerify] = useState({})
  const key = pl.image?.image_key
  const thr = (tIndex + 1) / 100
  const hasGt = !!pl.image?.image?.n_gt
  const mp = cmp.map(id)
  useEffect(() => {
    if (!key || !hasGt || !mp) return undefined
    let alive = true
    setEv(null)
    const h = setTimeout(() => pl.engine.run('compare_eval', { image: { image_key: key }, method: id, threshold: thr })
      .then((r) => alive && setEv(r)).catch(() => {}), 120)
    return () => { alive = false; clearTimeout(h) }
  }, [pl.engine, key, id, thr, hasGt, mp])
  const vkey = `${key}|${id}`
  const runVerify = () => {
    setVerify((v) => ({ ...v, [vkey]: 'run' }))
    pl.engine.run('compare_verify', { image: { image_key: key }, method: id })
      .then((r) => setVerify((v) => ({ ...v, [vkey]: r.fidelity[0] })))
      .catch((e) => setVerify((v) => ({ ...v, [vkey]: { pass: false, check: e.message } })))
  }
  const vr = verify[vkey]
  const a = ev?.arrays
  return (
    <section className="panel cmp-focus">
      <div className="panel-head">
        <h3><Swatch id={id} /> {label}</h3>
        <span className="muted small">{pick(ENTRY_INFO[id]?.info)}</span>
      </div>
      {!mp ? <p className="pending">{t('visual.computing')}</p> : (
        <div className="focus-row">
          <MapCanvas arr={mp.arr} cmap="gray" range={INVERTED} showRange={false} height={300} title={t('cmp.map')}
            note={mp.info.cached ? t('cmp.same_map') : `${mp.info.ms.toFixed(0)} ms`} />
          {hasGt && (
            <MapCanvas arr={mp.arr} cmap="gray" range={FADED} showRange={false} height={300}
              title={`${t('cmp.overlay')} t = ${thr.toFixed(2)}`}
              overlays={a ? [{ arr: a.fn, color: [40, 90, 220] }, { arr: a.tp, color: [20, 150, 60] }, { arr: a.fp, color: [210, 40, 40] }] : []} />
          )}
          {hasGt && (
            <div className="focus-stats">
              <p className="legend-line small"><i className="lg tp" /> TP <i className="lg fp" /> FP <i className="lg fn" /> FN</p>
              {ev ? (
                <table className="tbl">
                  <tbody>
                    <tr><td>cntP / sumP</td><td>{ev.counts.cntP} / {ev.counts.sumP}</td></tr>
                    <tr><td>cntR / sumR</td><td>{ev.counts.cntR} / {ev.counts.sumR}</td></tr>
                    <tr><td>P</td><td>{ev.P.toFixed(4)}</td></tr>
                    <tr><td>R</td><td>{ev.R.toFixed(4)}</td></tr>
                    <tr><td>F</td><td><strong>{ev.F.toFixed(4)}</strong></td></tr>
                  </tbody>
                </table>
              ) : <p className="pending">{t('visual.computing')}</p>}
              {cmp.hasStored && (
                <div className="verify">
                  <button onClick={runVerify} disabled={vr === 'run'}>{vr === 'run' ? t('cmp.verifying') : t('cmp.verify')}</button>
                  {vr && vr !== 'run' && (
                    <span className={`badge-fid ${vr.pass ? 'ok' : 'bad'}`}>
                      {vr.pass ? '✓' : '≈'} {vr.pass ? t('cmp.verify_ok') : `${t('cmp.verify_diff')} ${vr.max_abs_diff ?? ''}`}
                    </span>
                  )}
                  <p className="muted small">{t('cmp.verify_hint')}</p>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  )
}

const stored = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d } catch { return d } }

export default function ComparePage({ pl }) {
  const { t, pick } = useI18n()
  const [group, setGroup] = useState('method')
  const [scope, setScope] = useState('image')
  const [tIndex, setTIndex] = useState(49)
  const [shown, setShown] = useState(() => ({ ...DEFAULT_SHOWN, ...stored('agwi-cmp-shown', {}) }))
  const [focus, setFocus] = useState(DEFAULT_FOCUS)
  const all = (pl.meta?.compare_entries ?? []).filter((e) => e.group === group)
  const ids = all.filter((e) => shown[group].includes(e.id)).map((e) => e.id)
  const cmp = useCompare(pl, group, ids, scope)
  const label = (e) => pick(ENTRY_INFO[e.id]?.label) || e.label
  const labels = Object.fromEntries(all.map((e) => [e.id, label(e)]))
  const hasGt = !!pl.image?.image?.n_gt
  const toggle = (id) => setShown((s) => {
    const cur = s[group]
    const n = { ...s, [group]: cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id] }
    localStorage.setItem('agwi-cmp-shown', JSON.stringify(n))
    return n
  })
  const sampleLabels = Object.fromEntries(Object.entries(pl.meta?.samples ?? {}).map(([k, s]) => [k, s.label]))
  const summaries = cmp.summaries
  const scopeLabel = scope === 'set' ? t('cmp.scope_set_note').replace('{n}', cmp.setNames.length).replace('{ds}', DS[cmp.setGroup])
    : cmp.hasStored ? t('cmp.scope_image_note') : t('cmp.scope_live_note')
  const checks = ids.map((id) => cmp.check(id)).filter(Boolean)
  const failed = checks.filter((c) => !c.pass)
  const gtUnion = useMemo(() => {
    const ar = pl.image?.arrays
    const gts = Object.keys(ar ?? {}).filter((k) => /^gt\d+$/.test(k)).map((k) => ar[k])
    if (!gts.length) return null
    const data = new Uint8Array(gts[0].data.length)
    for (const g of gts) for (let i = 0; i < data.length; i++) if (g.data[i]) data[i] = 1
    return { data, shape: gts[0].shape }
  }, [pl.image])
  const fid = focus[group]

  return (
    <div className="compare">
      <div className="controls">
        <ImageSource spec={pl.imageSpec} setSpec={pl.setImageSpec} image={pl.image} samples={pl.meta?.samples} />
      </div>
      {pl.status.phase !== 'ready' && <div className="status">{t(`status.${pl.status.phase}`)}…</div>}
      {cmp.err && <div className="status bad">{cmp.err}</div>}
      <div className="cmp-bar">
        <div className="seg" role="group" aria-label={t('cmp.group')}>
          {['method', 'ablation', 'grid'].map((g) => (
            <button key={g} className={group === g ? 'active' : ''} aria-pressed={group === g} onClick={() => setGroup(g)}>{t(`cmp.group_${g}`)}</button>
          ))}
        </div>
        <div className="seg" role="group" aria-label={t('cmp.scope')}>
          <button className={scope === 'image' ? 'active' : ''} onClick={() => setScope('image')}>{t('cmp.scope_image')}</button>
          <button className={scope === 'set' ? 'active' : ''} onClick={() => setScope('set')} disabled={!cmp.setNames.length}>
            {t('cmp.scope_set').replace('{n}', cmp.setNames.length).replace('{ds}', DS[cmp.setGroup])}
          </button>
        </div>
        <label className="slider">t = {((tIndex + 1) / 100).toFixed(2)}
          <input type="range" min={0} max={98} value={tIndex} onChange={(e) => setTIndex(Number(e.target.value))} aria-label="threshold" />
        </label>
        {checks.length > 0 && (
          <span className={`badge-fid ${failed.length ? 'warn' : 'ok'}`} title={checks.map((c) => `${c.pass ? '✓' : '≈'} ${c.check}`).join('\n')}>
            {failed.length ? `≈ ${checks.length - failed.length}/${checks.length}` : `✓ ${checks.length}`} {t('cmp.maps_native')}
          </span>
        )}
        {cmp.progress && <span className="muted small">{t('cmp.live_progress')} {cmp.progress[0] + 1}/{cmp.progress[1]} ({cmp.progress[2]}/99)</span>}
      </div>
      <p className="border-note small">{t(`cmp.group_note_${group}`)}</p>
      <div className="chips" role="group" aria-label={t('cmp.methods')}>
        {all.map((e) => (
          <button key={e.id} className={`mchip ${shown[group].includes(e.id) ? 'on' : ''}`} aria-pressed={shown[group].includes(e.id)}
            onClick={() => toggle(e.id)} title={pick(ENTRY_INFO[e.id]?.info)}>
            <Swatch id={e.id} />{label(e)}{e.extra ? ' *' : ''}
          </button>
        ))}
      </div>
      <div className="cmp-main">
        <section className="panel cmp-grid">
          <div className="panel-head"><h3>{t('cmp.maps_title')}</h3><span className="muted small">{t('cmp.maps_hint')}</span></div>
          <div className="tiles">
            <MapCanvas arr={pl.image?.arrays?.rgb} cmap="rgb" height={110} title={t('cmp.input')} />
            {gtUnion && <MapCanvas arr={gtUnion} cmap="binary" height={110} title={`GT (${t('cmp.union')} ${pl.image.image.n_gt})`} />}
            {ids.map((id) => {
              const mp = cmp.map(id)
              const F = scope === 'image' ? summaries?.[id]?.F?.[tIndex] : undefined
              return (
                <div key={id} className={`tile ${fid === id ? 'focus' : ''}`} onClick={() => setFocus((f) => ({ ...f, [group]: id }))}>
                  {mp ? <MapCanvas arr={mp.arr} cmap="gray" range={INVERTED} showRange={false} height={110}
                    title={labels[id]} note={F != null ? `F@t ${F.toFixed(3)}` : undefined} />
                    : <div className="map placeholder small">{labels[id]}<br />{t('visual.computing')}</div>}
                </div>
              )
            })}
          </div>
        </section>
        <section className="panel cmp-pr">
          <div className="panel-head"><h3>{t('cmp.pr_title')}</h3><span className="muted small">{scopeLabel}</span></div>
          {!hasGt && scope === 'image' ? <p className="muted">{t('cmp.no_gt')}</p>
            : summaries && Object.keys(summaries).length ? <PRChart methods={all} summaries={summaries} shown={ids} tIndex={tIndex} labels={labels}
              focus={fid} onFocus={(id) => setFocus((f) => ({ ...f, [group]: id }))} t={t} />
              : <p className="pending">{t('visual.computing')}</p>}
        </section>
      </div>
      <div className="cmp-lower">
        <FocusView pl={pl} cmp={cmp} id={fid} tIndex={tIndex} label={labels[fid] ?? fid} />
        <CompareTables group={group} ds={cmp.setGroup} entries={all} summaries={summaries} setResult={cmp.setRes} tIndex={tIndex}
          scopeLabel={scopeLabel} sampleLabels={sampleLabels} focus={fid} label={label}
          onFocus={(id) => setFocus((f) => ({ ...f, [group]: id }))} />
      </div>
    </div>
  )
}
