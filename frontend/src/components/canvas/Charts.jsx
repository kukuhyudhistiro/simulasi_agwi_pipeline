import { cssRgb, diverging, orientationColor } from './colormaps.js'

// Small SVG charts used by the stage views.

export function Histogram({ hist, hist2, cdf, labels = ['', ''], height = 150, axis = '0 … 255', vlines = [] }) {
  // vlines: [{at: 0..1 (fraction of the x range), cls, label}]
  const W = 512, H = height
  const n = hist.length
  const bw = W / n
  const max = Math.max(...hist, ...(hist2 ?? [0])) || 1
  const bar = (h, cls) => h.map((v, i) => (
    <rect key={i} x={i * bw} width={bw} y={H - (v / max) * (H - 10)} height={(v / max) * (H - 10)} className={cls} />
  ))
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" style={{ height }}>
        {bar(hist, 'h1')}
        {hist2 && bar(hist2, 'h2')}
        {cdf && <polyline className="cdf" points={cdf.map((c, i) => `${i * bw + bw / 2},${H - c * (H - 10)}`).join(' ')} />}
        {vlines.map((l, i) => <line key={i} x1={l.at * W} x2={l.at * W} y1={0} y2={H} className={`vline ${l.cls ?? ''}`} />)}
      </svg>
      <figcaption className="legendline">
        <span className="sw h1" /> {labels[0]} {hist2 && (<><span className="sw h2" /> {labels[1]}</>)}
        {cdf && (<><span className="sw cdf" /> CDF</>)}
        {vlines.map((l, i) => <span key={i}><span className={`sw vl ${l.cls ?? ''}`} /> {l.label} </span>)}
        <span className="muted">{axis}</span>
      </figcaption>
    </figure>
  )
}

// f0 as a function of rho_L (Eq. 7) over the histogram of rho_L of this image.
// curve: {rho: [...], f0: [...]}; marks: median and rho_c lines; point: [rho, f0] of the pixel.
export function SigmoidChart({ curve, hist, fmin, fmax, rhoC, median, point, band, height = 230 }) {
  const W = 520, H = height, L = 46, B = 26, T = 10, R = 10
  const pw = W - L - R, ph = H - T - B
  const X = (r) => L + r * pw
  const lo = Math.min(fmin, fmax), hi = Math.max(fmin, fmax) || 1
  const Y = (f) => T + ph - ((f - lo) / (hi - lo || 1)) * ph
  const hmax = Math.max(...hist) || 1
  const bw = pw / hist.length
  return (
    <figure className="chart sigmoid">
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', maxWidth: W }}>
        {hist.map((v, i) => (
          <rect key={i} x={L + i * bw} width={bw} y={T + ph - (Math.sqrt(v / hmax)) * ph} height={Math.sqrt(v / hmax) * ph} className="h1 soft" />
        ))}
        {band > 0 && <rect x={L} width={pw} y={Y(lo + band)} height={Y(lo) - Y(lo + band)} className="band" />}
        <line x1={L} x2={L + pw} y1={T + ph} y2={T + ph} className="axis" />
        <line x1={L} x2={L} y1={T} y2={T + ph} className="axis" />
        {[0, 0.25, 0.5, 0.75, 1].map((r) => <text key={r} x={X(r)} y={H - 8} textAnchor="middle" className="tick">{r}</text>)}
        {[lo, (lo + hi) / 2, hi].map((f) => <text key={f} x={L - 4} y={Y(f) + 3} textAnchor="end" className="tick">{+f.toFixed(3)}</text>)}
        <polyline className="curve" points={curve.rho.map((r, i) => `${X(r)},${Y(curve.f0[i])}`).join(' ')} />
        <line x1={X(rhoC)} x2={X(rhoC)} y1={T} y2={T + ph} className="vline rc" />
        <line x1={X(median)} x2={X(median)} y1={T} y2={T + ph} className="vline med" />
        {point && <circle cx={X(point[0])} cy={Y(point[1])} r={5} className="pt" />}
      </svg>
      <figcaption className="legendline">
        <span className="sw curve" /> f₀(ρ_L) <span className="sw h1" /> hist ρ_L (√)
        <span className="sw vl rc" /> ρ_c <span className="sw vl med" /> median ρ_L
        {point && <><span className="sw pt" /> piksel / pixel</>}
        <span className="muted">x: ρ_L, y: f₀ (siklus/piksel, cycles/pixel)</span>
      </figcaption>
    </figure>
  )
}

// Gaussian envelope of the kernel at theta = 0 around the k x k window (bold square):
// ellipses at 1 and 2 sigma, sigma_x along the rows (carrier direction in _agwi_svc) and
// sigma_y = sigma_x / gamma along the columns; blue dashes = zero crossings of
// sin(2 pi f0 x). The view is widened so that the 1-sigma ellipse is always whole.
export function EnvelopeDiagram({ k = 7, sx, sy, f0, title, size = 190 }) {
  if (!(sx > 0 && sy > 0)) return null
  const half = (k - 1) / 2
  const E = Math.min(12, Math.max(half + 0.5, Math.ceil(Math.max(sx, sy)) + 0.5))   // half-extent in px
  const c = size / (2 * E)
  const C = size / 2
  const zeros = []
  if (f0 > 0) for (let n = -40; n <= 40; n++) { const x = n / (2 * f0); if (n !== 0 && Math.abs(x) <= E) zeros.push(x) }
  const cells = []
  for (let r = -Math.floor(E); r <= Math.floor(E); r++) for (let q = -Math.floor(E); q <= Math.floor(E); q++) {
    const inside = Math.abs(r) <= half && Math.abs(q) <= half
    cells.push(<rect key={`${r},${q}`} x={C + (q - 0.5) * c} y={C + (r - 0.5) * c} width={c} height={c} className={`cell grid ${inside ? '' : 'out'}`} />)
  }
  const id = `env${Math.round(sx * 1e4)}-${size}`
  return (
    <figure className="matrix envelope">
      {title && <figcaption>{title}</figcaption>}
      <svg viewBox={`0 0 ${size} ${size}`} style={{ width: size, maxWidth: '100%' }}>
        <defs><clipPath id={id}><rect x={0} y={0} width={size} height={size} /></clipPath></defs>
        {cells}
        <g clipPath={`url(#${id})`}>
          <ellipse cx={C} cy={C} rx={2 * sy * c} ry={2 * sx * c} className="env2" />
          <ellipse cx={C} cy={C} rx={sy * c} ry={sx * c} className="env1" />
          {zeros.map((x) => <line key={x} x1={0} x2={size} y1={C + x * c} y2={C + x * c} className="zero" />)}
        </g>
        <rect x={C - (half + 0.5) * c} y={C - (half + 0.5) * c} width={k * c} height={k * c} className="window" />
        <circle cx={C} cy={C} r={2.5} className="pt" />
      </svg>
    </figure>
  )
}

// k x k matrix as colored cells; diverging by default, optional numbers.
export function Matrix({ data, k, off = 0, title, signed = true, digits = 2, size = 220, highlight, progressCells, marks = {} }) {
  if (!data) return null
  const vals = Array.from(data.subarray(off, off + k * k))
  const m = Math.max(...vals.map(Math.abs)) || 1
  const lo = Math.min(...vals), hi = Math.max(...vals)
  const c = size / k
  return (
    <figure className="matrix">
      {title && <figcaption>{title}</figcaption>}
      <svg viewBox={`0 0 ${size} ${size}`} style={{ width: size, maxWidth: '100%' }}>
        {vals.map((v, i) => {
          const r = Math.floor(i / k), q = i % k
          const fill = signed ? cssRgb(diverging(v / m)) : `rgb(${Array(3).fill(Math.round(255 * (v - lo) / (hi - lo || 1))).join(',')})`
          const dim = progressCells != null && i >= progressCells
          return (
            <g key={i} opacity={dim ? 0.25 : 1}>
              <rect x={q * c} y={r * c} width={c} height={c} fill={fill} className={`cell ${highlight === i ? 'hl' : ''} ${marks[i] ?? ''}`} />
              {c >= 22 && (
                <text x={q * c + c / 2} y={r * c + c / 2 + 3} textAnchor="middle" className="cellnum"
                  fill={signed ? (Math.abs(v / m) > 0.6 ? '#fff' : '#222') : ((v - lo) / (hi - lo || 1) > 0.5 ? '#222' : '#fff')}>
                  {v.toFixed(digits)}
                </text>
              )}
            </g>
          )
        })}
      </svg>
    </figure>
  )
}

// Polar bars of M_theta at one pixel (orientation wheel; theta and theta + 180 drawn).
export function OrientationWheel({ values, N, winner, size = 200, title }) {
  if (!values) return null
  const R = size / 2 - 12, cx = size / 2, cy = size / 2
  const m = Math.max(...values) || 1
  const w = Math.PI / N * 0.8
  const wedge = (a, r) => {
    const p = (t) => `${cx + r * Math.cos(t)},${cy + r * Math.sin(t)}`
    return `M${cx},${cy} L${p(a - w / 2)} A${r},${r} 0 0 1 ${p(a + w / 2)} Z`
  }
  return (
    <figure className="wheel">
      {title && <figcaption>{title}</figcaption>}
      <svg viewBox={`0 0 ${size} ${size}`} style={{ width: size }}>
        <circle cx={cx} cy={cy} r={R} className="ring" />
        {values.map((v, i) => {
          const a = (i * Math.PI) / N
          const r = (v / m) * R
          const col = cssRgb(orientationColor(i, N))
          return (
            <g key={i} className={i === winner ? 'win' : ''}>
              <path d={wedge(a, r)} fill={col} />
              <path d={wedge(a + Math.PI, r)} fill={col} opacity={0.35} />
              <text x={cx + (R + 6) * Math.cos(a)} y={cy + (R + 6) * Math.sin(a) + 3} textAnchor="middle" className="tick">
                {((i * 180) / N).toFixed(N > 8 ? 0 : 1).replace('.0', '')}°
              </text>
            </g>
          )
        })}
      </svg>
    </figure>
  )
}

export function OrientationLegend({ N }) {
  return (
    <div className="olegend">
      {Array.from({ length: N }, (_, i) => (
        <span key={i}><span className="sw" style={{ background: cssRgb(orientationColor(i, N)) }} />{((i * 180) / N).toFixed(1).replace('.0', '')}°</span>
      ))}
    </div>
  )
}

export function PRCurve({ curve, size = 220, mark }) {
  if (!curve) return null
  const p = (r, q) => `${12 + r * (size - 20)},${size - 12 - q * (size - 20)}`
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${size} ${size}`} style={{ width: size }}>
        <rect x={12} y={8} width={size - 20} height={size - 20} className="frame" />
        {[0.2, 0.4, 0.6, 0.8].map((f) => (
          <polyline key={f} className="iso" points={Array.from({ length: 40 }, (_, i) => {
            const r = f / 2 + (i / 39) * (1 - f / 2); const q = (f * r) / (2 * r - f); return q >= 0 && q <= 1 ? p(r, q) : null
          }).filter(Boolean).join(' ')} />
        ))}
        <polyline className="pr" points={curve.R.map((r, i) => p(r, curve.P[i])).join(' ')} />
        {mark && <circle cx={p(mark[0], mark[1]).split(',')[0]} cy={p(mark[0], mark[1]).split(',')[1]} r={4} className="prmark" />}
        <text x={size / 2} y={size - 1} textAnchor="middle" className="tick">Recall</text>
        <text x={3} y={size / 2} className="tick" transform={`rotate(-90 6 ${size / 2})`}>Precision</text>
      </svg>
    </figure>
  )
}
