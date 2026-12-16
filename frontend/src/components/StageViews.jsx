import { useEffect, useState } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'
import MapCanvas from './canvas/MapCanvas.jsx'
import { EnvelopeDiagram, Histogram, Matrix, OrientationLegend, OrientationWheel, SigmoidChart } from './canvas/Charts.jsx'
import { usePixelOp } from '../hooks/usePipeline.js'

// Visualization of one stage frame. Every array comes from the engine (Python);
// JS only maps values to colors.

function Loading() {
  const { t } = useI18n()
  return <p className="pending">{t('visual.computing')}</p>
}

// --------------------------------------------------------------------------- Stage 1
function Stage1({ pl, frame, pick }) {
  const { t } = useI18n()
  const r = pl.get('preprocess')
  const rgb = pl.image?.arrays?.rgb
  if (!r) return <Loading />
  const a = r.arrays
  const he = !!a.he_u8
  const px = pl.pixel
  switch (frame) {
    case 'rgb':
      return <MapCanvas arr={rgb} cmap="rgb" pixel={px} onPick={pick} title="I (RGB)" height={360} />
    case 'gray':
      return (
        <div className="row2">
          <MapCanvas arr={rgb} cmap="rgb" pixel={px} onPick={pick} title="I (RGB)" />
          <MapCanvas arr={a.gray_u8} range={[0, 255]} pixel={px} onPick={pick} title="I_gray (uint8)" />
        </div>
      )
    case 'histogram':
      return (
        <div className="row2">
          <MapCanvas arr={a.gray_u8} range={[0, 255]} pixel={px} onPick={pick} title="I_gray" />
          <Histogram hist={r.tables.hist_gray} cdf={r.tables.cdf_gray} labels={['hist(I_gray)']} />
        </div>
      )
    case 'he':
      if (!he) return <p className="notice">{t('visual.no_he')}</p>
      return (
        <div>
          <div className="row2">
            <MapCanvas arr={a.gray_u8} range={[0, 255]} pixel={px} onPick={pick} title="I_gray" />
            <MapCanvas arr={a.he_u8} range={[0, 255]} pixel={px} onPick={pick} title="HistEq(I_gray)" />
          </div>
          <Histogram hist={r.tables.hist_gray} hist2={r.tables.hist_out} labels={['I_gray', 'HistEq']} height={110} />
        </div>
      )
    default:
      return <MapCanvas arr={a.I_norm} range={[0, 1]} pixel={px} onPick={pick} title="I_norm ∈ [0, 1]" height={360} />
  }
}

// --------------------------------------------------------------------------- helpers
const at = (arr, px) => (arr && px ? arr.data[px[1] * arr.shape[1] + px[0]] : undefined)
const fmt = (v, d = 4) => (v == null ? '–' : typeof v === 'number' ? (Number.isInteger(v) ? String(v) : Math.abs(v) < 1e-3 && v !== 0 ? v.toExponential(2) : v.toFixed(d)) : String(v))
const pct = (v) => (v == null ? '–' : `${(100 * v).toFixed(1)} %`)

function sobel2d(kx, ky, transpose) {
  // cv2.Sobel(dx=1): rows smoothed by ky, columns differentiated by kx -> K[r][c] = ky[r] * kx[c]
  const k = kx.length
  const out = new Float64Array(k * k)
  for (let r = 0; r < k; r++) for (let c = 0; c < k; c++) out[r * k + c] = transpose ? kx[r] * ky[c] : ky[r] * kx[c]
  return out
}

// --------------------------------------------------------------------------- Stage 2
function Stage2({ pl, frame, pick }) {
  const { t } = useI18n()
  const r = pl.get('activity')
  if (!r) return <Loading />
  const a = r.arrays, s = r.stats, tb = r.tables
  const px = pl.pixel
  const sobel = s.density === 'sobel'
  const rho = a.rho ?? a.rho_raw
  const rhoLines = [
    { at: s.rho_median, cls: 'med', label: `median ${fmt(s.rho_median, 3)}` },
    { at: s.rho_center, cls: 'rc', label: `ρ_c = ${s.rho_center}` },
  ]
  switch (frame) {
    case 'gx':
    case 'gy': {
      if (!sobel) return <p className="notice">{t('visual.variance_note')}</p>
      const gx = frame === 'gx'
      return (
        <div className="row2">
          <div>
            <Matrix data={sobel2d(tb.sobel_kx, tb.sobel_ky, !gx)} k={tb.sobel_kx.length} digits={0} size={200}
              title={`Sobel ${s.sobel_ksize}×${s.sobel_ksize}, ${gx ? 'dx = 1' : 'dy = 1'}`} />
            <p className="kv">{gx ? 'G_x' : 'G_y'}({px?.join(', ')}) = {fmt(at(gx ? a.gx : a.gy, px))}<br />
              <span className="ref">{t('visual.sobel_note')}</span></p>
          </div>
          <MapCanvas arr={gx ? a.gx : a.gy} cmap="diverging" range="symmetric" pixel={px} onPick={pick} title={gx ? 'G_x' : 'G_y'} />
        </div>
      )
    }
    case 'energy':
      return (
        <div className="row2">
          <MapCanvas arr={a.energy} cmap="viridis" range="robust" pixel={px} onPick={pick}
            title={sobel ? 'E_grad = √(G_x² + G_y²)' : 'var₅ₓ₅(I_norm) (A8)'} note={t('visual.clipped')} />
          <p className="kv">E({px?.join(', ')}) = {fmt(at(a.energy, px))}<br />min = {fmt(s.energy_min)}<br />max = {fmt(s.energy_max)}</p>
        </div>
      )
    case 'minmax':
      return (
        <div className="row2">
          <MapCanvas arr={a.energy_n} cmap="viridis" range={[0, 1]} pixel={px} onPick={pick} title="minmax(E_grad) ∈ [0, 1]" />
          <MapCanvas arr={a.energy_n} cmap="viridis" range="robust" pixel={px} onPick={pick} title={t('visual.robust_view')} note={t('visual.clipped')} />
        </div>
      )
    default:
      return (
        <div>
          <div className="row2">
            <MapCanvas arr={a.rho_raw} cmap="viridis" range={[0, 1]} pixel={px} onPick={pick}
              title={`ρ_L = GaussianBlur(·, ${s.blur_ksize}×${s.blur_ksize}), σ = ${fmt(s.blur_sigma, 2)}`} />
            {a.rho
              ? <MapCanvas arr={a.rho} cmap="viridis" range={[0, 1]} pixel={px} onPick={pick} title={`transform_rho(ρ_L, '${s.rho_transform}')`} />
              : <MapCanvas arr={a.rho_raw} cmap="viridis" range="robust" pixel={px} onPick={pick} title={t('visual.robust_view')} note={t('visual.clipped')} />}
          </div>
          <Histogram hist={tb.hist_rho} labels={['hist ρ_L']} axis="ρ_L: 0 … 1" vlines={rhoLines} height={110} />
          <p className="kv">ρ_L({px?.join(', ')}) = {fmt(at(rho, px))} · median {fmt(s.rho_median, 4)} · p99 {fmt(s.rho_p99, 3)} · max {fmt(s.rho_max, 3)} · {t('visual.above_center')} {pct(s.frac_above_center)}<br />
            <span className="ref">{t('visual.rho_paper')}</span></p>
        </div>
      )
  }
}

// --------------------------------------------------------------------------- Stage 3
function Stage3({ pl, frame, pick }) {
  const { t } = useI18n()
  const r = pl.get('adaptive')
  const r2 = pl.get('activity')
  if (!r || !r2) return <Loading />
  const a = r.arrays, s = r.stats, tb = r.tables
  const px = pl.pixel
  const rho = r2.arrays.rho ?? r2.arrays.rho_raw
  const f0p = at(a.f0, px), sxp = at(a.sigma_x, px), syp = at(a.sigma_y, px)
  const k = r.params_resolved?.kernel_size ?? 7
  const [slo, shi] = s.sigma_bounds
  switch (frame) {
    case 'sigmoid':
      return (
        <div>
          <SigmoidChart curve={{ rho: tb.curve_rho, f0: tb.curve_f0 }} hist={tb.hist_rho} fmin={s.f_min} fmax={s.f_max}
            rhoC={s.rho_c} median={s.rho_median} point={px ? [at(rho, px), f0p] : null} band={0.01 * (s.f_max - s.f_min)} />
          <p className="kv">z(median) = k_s (ρ̃_L − ρ_c) = {s.k_s} × ({fmt(s.rho_median, 4)} − {s.rho_c}) = {fmt(s.z_at_median, 2)} → S = {fmt(1 / (1 + Math.exp(-s.z_at_median)))}<br />
            {t('visual.pixel')}: ρ_L = {fmt(at(rho, px))}, S = {fmt(at(a.S, px))}, f₀ = {fmt(f0p)}<br />
            <span className="ref">{t('visual.sigmoid_paper')}</span></p>
        </div>
      )
    case 'f0':
      return (
        <div>
          <div className="row2">
            <MapCanvas arr={a.f0} cmap="viridis" range={[Math.min(s.f_min, s.f_max), Math.max(s.f_min, s.f_max)]} pixel={px} onPick={pick}
              title={`f₀ ∈ [${s.f_min}, ${s.f_max}]`} />
            <MapCanvas arr={rho} cmap="viridis" range={[0, 1]} pixel={px} onPick={pick} title="ρ_L (input)" />
          </div>
          <Histogram hist={tb.hist_f0} labels={['hist f₀']} axis={`f₀: ${s.f_min} … ${s.f_max}`} height={90} />
          <p className="kv">f₀({px?.join(', ')}) = {fmt(f0p)} · median {fmt(s.f0_median, 5)} · p99 {fmt(s.f0_p99, 4)}<br />
            {t('visual.at_fmin')}: <strong>{pct(s.frac_f0_at_fmin)}</strong> · {t('visual.above_mid')}: {pct(s.frac_f0_above_mid)}<br />
            <span className="ref">{t('visual.f0_paper')}</span></p>
        </div>
      )
    case 'sigma':
      return (
        <div className="row2">
          <MapCanvas arr={a.sigma_x} cmap="viridis" range={[slo, shi]} pixel={px} onPick={pick} title={`σ_x = c / f₀ ∈ [${fmt(slo, 3)}, ${fmt(shi, 3)}]`} />
          <p className="kv">c = √(ln 2 / 2) / π = {fmt(s.c, 6)}{r.params_resolved?.sigma_relation === 'octave' ? ' (A10: 3×)' : ''}<br />
            σ_x({px?.join(', ')}) = {fmt(sxp)} px<br />min {fmt(s.sigma_min, 3)} · max {fmt(s.sigma_max, 3)}<br />
            <span className="ref">{t('visual.sigma_note')}</span></p>
        </div>
      )
    default:
      return (
        <div>
          <div className="row3">
            <EnvelopeDiagram k={k} sx={sxp} sy={syp} f0={f0p} title={`${t('visual.pixel')}: f₀ = ${fmt(f0p, 3)}`} />
            <EnvelopeDiagram k={k} sx={s.c / s.f_min} sy={s.c / s.f_min / s.gamma} f0={s.f_min} title={`f_min = ${s.f_min}`} />
            <EnvelopeDiagram k={k} sx={s.c / s.f_max} sy={s.c / s.f_max / s.gamma} f0={s.f_max} title={`f_max = ${s.f_max}`} />
          </div>
          <p className="kv">σ_x = {fmt(sxp, 3)}, σ_y = σ_x / γ = {fmt(syp, 3)} (γ = {s.gamma}) · λ = 1/f₀ = {fmt(1 / f0p, 2)} px<br />
            <span className="ref">{t('visual.envelope_note')}</span></p>
        </div>
      )
  }
}

// --------------------------------------------------------------------------- Stages 4-6
const thetaDeg = (i, N) => ((i * 180) / N).toFixed(1).replace('.0', '')
const layerOf = (arr, i) => {
  const [, k1, k2] = arr.shape
  return arr.data.subarray(i * k1 * k2, (i + 1) * k1 * k2)
}

function Thumbs({ arr, N, cmap, range, active, pixel, onPick }) {
  return (
    <div className="thumbs">
      {Array.from({ length: N }, (_, i) => (
        <div key={i} className={i === active ? 'thumb active' : 'thumb'}>
          <MapCanvas arr={arr} layer={i} cmap={cmap} range={range} height={90} pixel={pixel} onPick={onPick} showRange={false} />
          <span>{thetaDeg(i, N)}°</span>
        </div>
      ))}
    </div>
  )
}

function NormTable({ rows, N, theta }) {
  return (
    <table className="tbl">
      <thead><tr><th />{Array.from({ length: N }, (_, i) => <th key={i} className={i === theta ? 'hlc' : ''}>{thetaDeg(i, N)}°</th>)}</tr></thead>
      <tbody>{rows.map((r) => (
        <tr key={r.label}><td>{r.label}</td>{r.norm.map((v, i) => <td key={i} className={i === theta ? 'hlc' : ''}>{fmt(v, 3)}</td>)}</tr>
      ))}</tbody>
    </table>
  )
}

function Stage4({ pl, frame, theta, N, pick }) {
  const { t } = useI18n()
  const r = pl.get('kernel')
  const ka = usePixelOp(pl, 'kernel_at')
  if (!r || !ka) return <Loading />
  const a = ka.arrays, s = ka.stats, tb = ka.tables
  const k = a.psi.shape[1]
  const th = thetaDeg(theta, N)
  const big = k <= 7 ? 200 : 180
  switch (frame) {
    case 'rotate':
      return (
        <div>
          <div className="row4">
            <Matrix data={layerOf(a.x, theta)} k={k} digits={0} size={150} title={t('visual.m_row')} />
            <Matrix data={layerOf(a.y, theta)} k={k} digits={0} size={150} title={t('visual.n_col')} />
            <Matrix data={layerOf(a.xr, theta)} k={k} digits={1} size={150} title={`m′ (θ = ${th}°)`} />
            <Matrix data={layerOf(a.yr, theta)} k={k} digits={1} size={150} title={`n′ (θ = ${th}°)`} />
          </div>
          <p className="kv"><span className="ref">{t('visual.axis_note')}</span></p>
        </div>
      )
    case 'kernel_pixel':
      return (
        <div>
          <div className="row3">
            <Matrix data={layerOf(a.env, theta)} k={k} signed={false} size={big} title={`exp(−½(m′²/σ_x² + n′²/σ_y²))`} />
            <Matrix data={layerOf(a.car, theta)} k={k} size={big} title={`× sin(2π f₀ m′)`} />
            <Matrix data={layerOf(a.psi, theta)} k={k} size={big} title={`= ψ_imag (θ = ${th}°)`} />
          </div>
          <p className="kv">{t('visual.pixel')} ({s.pixel.join(', ')}): f₀ = {fmt(s.f0)}, σ_x = {fmt(s.sigma_x, 3)}, σ_y = {fmt(s.sigma_y, 3)} · ‖ψ‖₂ = {fmt(tb.norm[theta], 4)} · Σψ = {fmt(tb.dc[theta])}</p>
        </div>
      )
    case 'bank':
      return (
        <div>
          <div className="bank">
            {Array.from({ length: N }, (_, i) => (
              <Matrix key={i} data={layerOf(a.psi, i)} k={k} size={92} title={`${thetaDeg(i, N)}°`} />
            ))}
          </div>
          <NormTable rows={[{ label: `‖ψ‖₂ ${t('visual.pixel').toLowerCase()}`, norm: tb.norm }]} N={N} theta={theta} />
          <p className="kv"><span className="ref">{t('visual.bank_note')}</span></p>
        </div>
      )
    default: {
      const st = r.stats, smp = r.tables.samples, refs = r.tables.refs
      const sk = r.arrays.sample_kernels
      const kk = sk.shape[2]
      const per = N * kk * kk
      return (
        <div>
          <div className="row2">
            <MapCanvas arr={r.arrays.norm0} cmap="viridis" range="minmax" pixel={pl.pixel} onPick={pick}
              title={`‖ψ_imag‖₂ (θ = 0°) ∈ [${fmt(st.norm0_min, 3)}, ${fmt(st.norm0_max, 3)}]`}
              markers={smp.map((q) => [q.x, q.y, 'circle'])} />
            <div className="bank">
              {smp.map((q, i) => (
                <Matrix key={q.q} data={sk.data.subarray(i * per + theta * kk * kk, i * per + (theta + 1) * kk * kk)} k={kk} size={92}
                  title={`q${q.q * 100} ρ=${fmt(q.rho, 2)} f₀=${fmt(q.f0, 3)}`} />
              ))}
            </div>
          </div>
          <NormTable N={N} theta={theta} rows={[
            { label: `f_min = ${refs.f_min.f0}`, norm: refs.f_min.norm },
            { label: `f_max = ${refs.f_max.f0}`, norm: refs.f_max.norm },
            ...smp.map((q) => ({ label: `q${q.q * 100} (f₀ ${fmt(q.f0, 3)})`, norm: q.norm })),
          ]} />
          <p className="kv"><span className="ref">{t('visual.norm_note')}</span></p>
        </div>
      )
    }
  }
}

function WindowTracer({ pl, theta, N, progress, playing }) {
  const { t } = useI18n()
  const pre = pl.get('preprocess')
  const ka = usePixelOp(pl, 'kernel_at')
  if (!ka) return <Loading />
  const a = ka.arrays, tb = ka.tables
  const k = a.patch.shape[0]
  const patch = a.patch.data
  const psi = layerOf(a.psi, theta)
  const prod = layerOf(a.prod, theta)
  const n = playing ? Math.round(progress * k * k) : k * k
  let partial = 0
  for (let i = 0; i < n; i++) partial += prod[i]
  const [px, py] = ka.stats.pixel
  const h = (k - 1) / 2
  return (
    <div>
      <div className="row4">
        <MapCanvas arr={pre?.arrays.I_norm} range={[0, 1]} pixel={pl.pixel} onPick={(x, y) => pl.setPixel([x, y])}
          title="I_norm" height={180} markers={[[px - h, py - h, 'corner'], [px + h, py + h, 'corner']]} />
        <Matrix data={patch} k={k} signed={false} size={170} title={`${t('visual.window')} ${k}×${k}${ka.stats.border ? ' (reflect)' : ''}`} progressCells={n} />
        <Matrix data={psi} k={k} size={170} title={`ψ_imag (θ = ${thetaDeg(theta, N)}°)`} progressCells={n} />
        <Matrix data={prod} k={k} size={170} title="I · ψ" progressCells={n} />
      </div>
      <p className="kv">
        Σ ({n}/{k * k}) = <strong>{fmt(partial, 6)}</strong>
        {n === k * k && <> · R_θ (agwi.vec) = <strong>{fmt(tb.R[theta], 6)}</strong></>}
        {' '}<span className="ref">{t('visual.window_note')}</span>
      </p>
    </div>
  )
}

function Stage5({ pl, frame, theta, N, progress, playing, pick }) {
  const { t } = useI18n()
  if (frame === 'window') return <WindowTracer pl={pl} theta={theta} N={N} progress={progress} playing={playing} />
  const r = pl.get('response')
  if (!r) return <Loading />
  return (
    <div>
      <MapCanvas arr={r.arrays.R} layer={theta} cmap="diverging" range="symmetric" pixel={pl.pixel} onPick={pick}
        title={`R_θ, θ = ${thetaDeg(theta, N)}°`} note={t('visual.clipped')} height={300} />
      <Thumbs arr={r.arrays.R} N={N} cmap="diverging" range="symmetric" active={theta} pixel={pl.pixel} onPick={pick} />
    </div>
  )
}

function Stage6({ pl, frame, theta, N, trace, pick }) {
  const { t } = useI18n()
  const R = pl.get('response')
  const r = pl.get('max_pooling')
  if (!r || !R) return <Loading />
  const ms = trace?.steps?.find((s) => s.formula === 'F2.12')?.output
  const w = trace?.steps?.find((s) => s.formula === 'F2.13')?.output
  const a = r.arrays, st = r.stats
  switch (frame) {
    case 'abs':
      return (
        <div className="row2">
          <MapCanvas arr={R.arrays.R} layer={theta} cmap="diverging" range="symmetric" pixel={pl.pixel} onPick={pick}
            title={`R_θ (θ = ${thetaDeg(theta, N)}°)`} note={t('visual.clipped')} />
          {ms ? <OrientationWheel values={ms} N={N} winner={w?.index} title={t('visual.wheel_pixel')} /> : <Loading />}
        </div>
      )
    case 'max':
      return (
        <div className="row2">
          <MapCanvas arr={a.E} cmap="viridis" range="robust" pixel={pl.pixel} onPick={pick} title="E_AGWi = max_θ |R_θ|" note={t('visual.clipped')} />
          {ms ? <OrientationWheel values={ms} N={N} winner={w?.index} title={`E(p) = ${fmt(w?.value)} · θ* = ${w?.theta_deg}°`} /> : <Loading />}
        </div>
      )
    case 'argmax':
      return (
        <div>
          <MapCanvas arr={a.winner} cmap="orientation" value={a.E} N={N} pixel={pl.pixel} onPick={pick}
            title={t('visual.argmax_title')} height={320} />
          <OrientationLegend N={N} />
          <p className="kv"><span className="ref">{t('visual.argmax_note')}</span></p>
        </div>
      )
    default:
      return (
        <div>
          <div className="row2">
            <MapCanvas arr={a.E_norm} cmap="gray" range={[0, 1]} pixel={pl.pixel} onPick={pick} title="E_norm ∈ [0, 1]" />
            <MapCanvas arr={a.E_norm} cmap="viridis" range="robust" pixel={pl.pixel} onPick={pick} title={t('visual.robust_view')} note={t('visual.clipped')} />
          </div>
          <Histogram hist={r.tables.hist_E_norm} labels={['hist E_norm']} axis="E_norm: 0 … 1" height={90} />
          <p className="kv">min E = {fmt(st.E_min, 6)} · max E = {fmt(st.E_max, 4)} · {t('visual.pixel')}: E_norm = {fmt(trace?.steps?.find((s) => s.formula === 'F2.14')?.output)}</p>
        </div>
      )
  }
}

// --------------------------------------------------------------------------- not built yet
function Pending({ stage }) {
  const { t } = useI18n()
  return <p className="notice">{t('visual.pending').replace('{n}', stage.pending)}</p>
}

const VIEWS = { 1: Stage1, 2: Stage2, 3: Stage3, 4: Stage4, 5: Stage5, 6: Stage6 }

export default function StageView(props) {
  const View = props.stage.pending ? Pending : VIEWS[props.stage.n]
  return <View {...props} pick={(x, y) => props.pl.setPixel([x, y])} />
}
