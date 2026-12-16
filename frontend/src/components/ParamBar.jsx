import { useI18n } from '../i18n/I18nContext.jsx'

// Setting (Table 2 of the paper, an ablation variant of Table 8 or a point of the
// Table 4 grid), the HE switch, and the main A-GWi parameters. The engine reports
// every field that differs from Table 2 in params_resolved.changed; the bar shows them
// with a badge, since such a run is an ablation, not the A-GWi of the paper.
const NUM = {
  f_min: [0.03, 0.05, 0.08, 0.12, 0.2],
  f_max: [0.25, 0.35, 0.45],
  k_steepness: [5, 10, 25, 40],
  rho_center: [0.0906, 0.25, 0.5],
  aspect: [0.5, 1.0],
  n_orientations: [4, 8, 16],
  kernel_size: [5, 7, 9],
}

export default function ParamBar({ params, setParams, resolved, presets }) {
  const { t } = useI18n()
  const set = (k, v) => setParams((p) => {
    const n = { ...p, [k]: v }
    if (v === undefined) delete n[k]
    return n
  })
  const preset = params.preset ?? 'table2'
  const names = Object.keys(presets ?? { table2: {} })
  const ablations = names.filter((n) => n.startsWith('A'))
  const grid = names.filter((n) => n.startsWith('G_'))
  const he = resolved ? resolved.he : params.he !== false
  const changed = resolved?.changed ?? []
  return (
    <div className="parambar">
      <label>{t('param.preset')}{' '}
        <select value={preset} onChange={(e) => setParams({ preset: e.target.value })}>
          <option value="table2">{t('param.table2')}</option>
          <optgroup label={t('param.group_ablation')}>
            {ablations.map((n) => <option key={n} value={n}>{n.replace(/_/g, ' ')}</option>)}
          </optgroup>
          <optgroup label={t('param.group_grid')}>
            {grid.map((n) => <option key={n} value={n}>f_min {presets[n].f_min}, k_s {presets[n].k_steepness}</option>)}
          </optgroup>
        </select>
      </label>
      <div className="seg" role="group" aria-label="HE">
        <button className={he ? 'active' : ''} onClick={() => set('he', true)}>{t('param.he_on')}</button>
        <button className={!he ? 'active' : ''} onClick={() => set('he', false)}>{t('param.he_off')}</button>
      </div>
      <details className="sens">
        <summary>{t('param.advanced')}{changed.length > 0 && <span className="badge-sens">{changed.length}</span>}</summary>
        <div className="sens-grid">
          {Object.entries(NUM).map(([k, vals]) => {
            const cur = params[k] ?? resolved?.[k]
            const opts = cur != null && !vals.includes(cur) ? [...vals, cur].sort((a, b) => a - b) : vals
            return (
              <label key={k}>{t(`param.${k}`)}
                <select value={cur == null ? '' : String(cur)} onChange={(e) => set(k, Number(e.target.value))}>
                  {opts.map((v) => <option key={v} value={String(v)}>{v}</option>)}
                </select>
              </label>
            )
          })}
          <button onClick={() => setParams({ preset: 'table2' })}>{t('param.reset')}</button>
        </div>
      </details>
      {changed.length > 0 && <span className="badge-sens wide">{t('param.changed_badge')}: {changed.join(', ')}</span>}
    </div>
  )
}
