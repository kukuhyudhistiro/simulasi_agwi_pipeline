import { useEffect, useMemo, useRef } from 'react'
import { diverging, minMax, orientationColor, robustRange, viridis } from './colormaps.js'

// Renders one H x W slice of a raw array to a canvas via ImageData.
//   arr      {data: TypedArray, shape: [H, W] | [N, H, W] | [H, W, 3]}
//   layer    slice index for [N, H, W]
//   cmap     gray | viridis | diverging | rgb | orientation (needs `value` array) | binary
//   range    [lo, hi] | 'robust' | 'minmax' | 'symmetric'
//   overlays [{arr, color: [r,g,b], alpha}] drawn where arr != 0
//   pixel    [x, y] marker; onPick(x, y) on click
export default function MapCanvas({ arr, layer = 0, cmap = 'gray', range = 'minmax', overlays = [],
  value, N = 8, pixel, onPick, title, note, height = 260, markers = [], showRange = true }) {
  const ref = useRef(null)
  const dims = useMemo(() => {
    if (!arr) return null
    const s = arr.shape
    if (cmap === 'rgb') return { H: s[0], W: s[1], off: 0 }
    if (s.length === 3) {
      const l = Number.isFinite(layer) ? Math.max(0, Math.min(s[0] - 1, Math.trunc(layer))) : 0
      return { H: s[1], W: s[2], off: l * s[1] * s[2] }
    }
    return { H: s[0], W: s[1], off: 0 }
  }, [arr, layer, cmap])

  const slice = useMemo(() => {
    if (!arr || !dims) return null
    if (cmap === 'rgb') return arr.data
    return arr.data.subarray(dims.off, dims.off + dims.H * dims.W)
  }, [arr, dims, cmap])

  const rng = useMemo(() => {
    if (!slice || cmap === 'rgb' || cmap === 'binary' || cmap === 'orientation') return null
    if (Array.isArray(range)) return range
    if (range === 'robust') return robustRange(slice)
    if (range === 'symmetric') return robustRange(slice, { symmetric: true })
    return minMax(slice)
  }, [slice, range, cmap])

  const vrng = useMemo(() => (cmap === 'orientation' && value ? robustRange(value.data) : null), [cmap, value])

  useEffect(() => {
    const c = ref.current
    if (!c || !slice || !dims) return
    const { H, W } = dims
    c.width = W
    c.height = H
    const ctx = c.getContext('2d')
    const img = ctx.createImageData(W, H)
    const px = img.data
    const [lo, hi] = rng ?? [0, 1]
    const span = hi - lo || 1
    for (let i = 0; i < H * W; i++) {
      let r, g, b
      if (cmap === 'rgb') { r = slice[3 * i]; g = slice[3 * i + 1]; b = slice[3 * i + 2] }
      else if (cmap === 'binary') { r = g = b = slice[i] ? 20 : 250 }
      else if (cmap === 'orientation') {
        const v = vrng ? Math.min(1, Math.max(0, value.data[i] / (vrng[1] || 1))) : 1;
        [r, g, b] = orientationColor(slice[i], N, Math.sqrt(v))
      } else if (cmap === 'diverging') {
        [r, g, b] = diverging(slice[i] / Math.max(Math.abs(lo), Math.abs(hi), 1e-12))
      } else if (cmap === 'viridis') {
        [r, g, b] = viridis((slice[i] - lo) / span)
      } else {
        r = g = b = 255 * Math.min(1, Math.max(0, (slice[i] - lo) / span))
      }
      for (const o of overlays) {
        if (o.arr?.data[i]) {
          const a = o.alpha ?? 1
          r = r * (1 - a) + o.color[0] * a; g = g * (1 - a) + o.color[1] * a; b = b * (1 - a) + o.color[2] * a
        }
      }
      px[4 * i] = r; px[4 * i + 1] = g; px[4 * i + 2] = b; px[4 * i + 3] = 255
    }
    ctx.putImageData(img, 0, 0)
  }, [slice, dims, rng, cmap, overlays, value, vrng, N])

  if (!arr || !dims) return <div className="map placeholder" style={{ height }}>…</div>
  const { H, W } = dims
  const pick = (e) => {
    if (!onPick) return
    const r = e.currentTarget.getBoundingClientRect()
    onPick(Math.min(W - 1, Math.floor(((e.clientX - r.left) / r.width) * W)),
      Math.min(H - 1, Math.floor(((e.clientY - r.top) / r.height) * H)))
  }
  const fmt = (v) => (!Number.isFinite(v) ? '–' : Math.abs(v) >= 100 || v === 0 ? v.toFixed(0) : Math.abs(v) < 0.01 ? v.toExponential(1) : v.toFixed(3))
  return (
    <figure className="map">
      {title && <figcaption>{title}</figcaption>}
      <div className={`map-box ${cmap === 'binary' || overlays.length ? 'smooth' : ''}`} style={{ aspectRatio: `${W} / ${H}`, width: `min(100%, ${Math.round((height * W) / H)}px)` }} onClick={pick}>
        <canvas ref={ref} />
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none">
          {markers.map((m, i) => (
            <circle key={i} cx={m[0] + 0.5} cy={m[1] + 0.5} r={Math.max(1.5, W / 120)} className={`mk ${m[2] ?? ''}`} />
          ))}
          {pixel && (
            <g className="crosshair">
              <line x1={pixel[0] + 0.5} x2={pixel[0] + 0.5} y1={0} y2={H} />
              <line y1={pixel[1] + 0.5} y2={pixel[1] + 0.5} x1={0} x2={W} />
              <rect x={pixel[0] - 1} y={pixel[1] - 1} width={3} height={3} />
            </g>
          )}
        </svg>
      </div>
      {((showRange && rng) || note) && (
        <div className="map-foot muted">
          {showRange && rng?.length === 2 && cmap !== 'binary' && <span>[{fmt(rng[0])}, {fmt(rng[1])}]</span>}
          {note && <span>{note}</span>}
        </div>
      )}
    </figure>
  )
}
