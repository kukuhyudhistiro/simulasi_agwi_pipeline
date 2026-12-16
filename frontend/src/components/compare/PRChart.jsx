import { useMemo, useRef, useState } from 'react'
import { SERIES } from '../../content/paperTables.js'

// Precision-recall curves of the compared entries (as Fig. 4 of the manuscript):
// one line per entry over the 99 thresholds, its ODS point filled, iso-F contours in
// the background, and a ring on each curve at the current threshold. Hovering shows
// the nearest point (entry, t, P, R, F); clicking focuses that entry.
const W = 440, H = 400, M = { l: 44, r: 14, t: 12, b: 38 }
const pw = W - M.l - M.r, ph = H - M.t - M.b
const sx = (r) => M.l + r * pw
const sy = (p) => M.t + (1 - p) * ph
const color = (id) => `var(--s${SERIES[id]?.slot ?? 0})`

function isoF(f) {
  const pts = []
  for (let r = f / (2 - f) + 1e-3; r <= 1.0001; r += 0.01) {
    const p = (f * r) / (2 * r - f)
    if (p <= 1) pts.push(`${sx(r).toFixed(1)},${sy(p).toFixed(1)}`)
  }
  return pts.join(' ')
}

export default function PRChart({ methods, summaries, shown, tIndex, labels, focus, onFocus, t }) {
  const svg = useRef(null)
  const [hover, setHover] = useState(null)
  const series = useMemo(() => methods.filter((m) => shown.includes(m.id) && summaries?.[m.id]), [methods, shown, summaries])
  const pts = useMemo(() => series.flatMap((m) => {
    const s = summaries[m.id]
    return s.R.map((R, i) => ({ id: m.id, i, R, P: s.P[i], F: s.F[i] })).filter((p) => p.R > 0 || p.P > 0)
  }), [series, summaries])

  const move = (e) => {
    const box = svg.current.getBoundingClientRect()
    const x = ((e.clientX - box.left) / box.width) * W, y = ((e.clientY - box.top) / box.height) * H
    let best = null, bd = 18 * 18
    for (const p of pts) {
      const d = (sx(p.R) - x) ** 2 + (sy(p.P) - y) ** 2
      if (d < bd) { bd = d; best = p }
    }
    setHover(best)
  }
  const ticks = [0, 0.2, 0.4, 0.6, 0.8, 1]
  return (
    <div className="prchart">
      <svg ref={svg} viewBox={`0 0 ${W} ${H}`} onMouseMove={move} onMouseLeave={() => setHover(null)}
        onClick={() => hover && onFocus?.(hover.id)} role="img" aria-label={t('cmp.pr_aria')}>
        {ticks.map((v) => (
          <g key={v} className="grid">
            <line x1={sx(v)} x2={sx(v)} y1={M.t} y2={M.t + ph} />
            <line y1={sy(v)} y2={sy(v)} x1={M.l} x2={M.l + pw} />
            <text x={sx(v)} y={M.t + ph + 14} textAnchor="middle">{v}</text>
            <text x={M.l - 6} y={sy(v) + 4} textAnchor="end">{v}</text>
          </g>
        ))}
        {[0.2, 0.4, 0.6, 0.8].map((f) => (
          <g key={f} className="iso">
            <polyline points={isoF(f)} />
            <text x={sx(1) - 2} y={sy((f * 1) / (2 - f)) - 3} textAnchor="end">F={f}</text>
          </g>
        ))}
        <text className="axis" x={M.l + pw / 2} y={H - 4} textAnchor="middle">Recall</text>
        <text className="axis" transform={`translate(12 ${M.t + ph / 2}) rotate(-90)`} textAnchor="middle">Precision</text>
        {series.map((m) => {
          const s = summaries[m.id]
          const d = s.R.map((R, i) => [R, s.P[i]]).filter(([R, P]) => R > 0 || P > 0)
            .map(([R, P], i) => `${i ? 'L' : 'M'}${sx(R).toFixed(1)},${sy(P).toFixed(1)}`).join('')
          const io = s.F.indexOf(Math.max(...s.F))
          const it = Math.min(tIndex, s.R.length - 1)
          return (
            <g key={m.id} className={`series ${focus === m.id ? 'focus' : ''}`} style={{ color: color(m.id) }}>
              <path d={d} strokeDasharray={SERIES[m.id]?.dash || undefined} />
              <circle className="ods" cx={sx(s.R[io])} cy={sy(s.P[io])} r={5} />
              {(s.R[it] > 0 || s.P[it] > 0) && <circle className="cur" cx={sx(s.R[it])} cy={sy(s.P[it])} r={3} />}
            </g>
          )
        })}
        {hover && (
          <g className="hover">
            <circle cx={sx(hover.R)} cy={sy(hover.P)} r={7} />
          </g>
        )}
      </svg>
      {hover && (
        <div className="tip" style={{ left: `${(sx(hover.R) / W) * 100}%`, top: `${(sy(hover.P) / H) * 100}%` }}>
          <strong>{labels[hover.id]}</strong>
          <span>t = {((hover.i + 1) / 100).toFixed(2)}</span>
          <span>P {hover.P.toFixed(4)} · R {hover.R.toFixed(4)} · F {hover.F.toFixed(4)}</span>
        </div>
      )}
    </div>
  )
}
