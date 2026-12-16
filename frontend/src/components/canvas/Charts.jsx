import { cssRgb, diverging, orientationColor } from './colormaps.js'

// Small SVG charts used by the stage views.

export function Histogram({ hist, hist2, cdf, labels = ['', ''], height = 150 }) {
  const W = 512, H = height
  const max = Math.max(...hist, ...(hist2 ?? [0]))
  const bar = (h, cls) => h.map((v, i) => (
    <rect key={i} x={i * 2} width={2} y={H - (v / max) * (H - 10)} height={(v / max) * (H - 10)} className={cls} />
  ))
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" style={{ height }}>
        {bar(hist, 'h1')}
        {hist2 && bar(hist2, 'h2')}
        {cdf && <polyline className="cdf" points={cdf.map((c, i) => `${i * 2 + 1},${H - c * (H - 10)}`).join(' ')} />}
      </svg>
      <figcaption className="legendline">
        <span className="sw h1" /> {labels[0]} {hist2 && (<><span className="sw h2" /> {labels[1]}</>)}
        {cdf && (<><span className="sw cdf" /> CDF</>)} <span className="muted">0 … 255</span>
      </figcaption>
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
