// Colormaps for raw arrays (display only; values are never changed).
//   gray        sequential gray
//   viridis     perceptual sequential (magnitudes E, M)
//   diverging   blue - white - red around 0 (signed R, kernels)
//   orientation hue = theta* (cyclic over 180 deg), value = magnitude
const VIRIDIS = [[68, 1, 84], [72, 40, 120], [62, 74, 137], [49, 104, 142], [38, 130, 142],
  [31, 158, 137], [53, 183, 121], [109, 205, 89], [180, 222, 44], [253, 231, 37]]
const NEG = [33, 102, 172]
const POS = [178, 24, 43]

const lerp = (a, b, t) => a + (b - a) * t

export function viridis(t) {
  const x = Math.max(0, Math.min(1, t)) * (VIRIDIS.length - 1)
  const i = Math.min(VIRIDIS.length - 2, Math.floor(x))
  const f = x - i
  return [0, 1, 2].map((c) => lerp(VIRIDIS[i][c], VIRIDIS[i + 1][c], f))
}

export function diverging(t) { // t in [-1, 1]
  const u = Math.max(-1, Math.min(1, t))
  const end = u < 0 ? NEG : POS
  const a = Math.abs(u)
  return [0, 1, 2].map((c) => lerp(247, end[c], a))
}

export function hsv(h, s, v) {
  const f = (n) => { const k = (n + h / 60) % 6; return v - v * s * Math.max(0, Math.min(k, 4 - k, 1)) }
  return [f(5) * 255, f(3) * 255, f(1) * 255]
}

export const orientationColor = (i, N, v = 1) => hsv((i / N) * 360, 0.85, v)
export const cssRgb = (c) => `rgb(${c.map((x) => Math.round(x)).join(',')})`

// Robust display range: [min, q-quantile] from a sample of the values (Fig. 1 of the
// manuscript clips panels at the 99.5th percentile for display).
export function robustRange(data, { q = 0.995, symmetric = false } = {}) {
  const n = data?.length ?? 0
  if (!n) return symmetric ? [-1e-12, 1e-12] : [0, 1e-12]
  const step = Math.max(1, Math.floor(n / 40000))
  const s = []
  for (let i = 0; i < n; i += step) s.push(symmetric ? Math.abs(data[i]) : data[i])
  s.sort((a, b) => a - b)
  const hi = s[Math.min(s.length - 1, Math.floor(q * (s.length - 1)))] || 1e-12
  if (symmetric) return [-hi, hi]
  return [s[0], hi > s[0] ? hi : s[0] + 1e-12]
}

export function minMax(data) {
  let lo = Infinity, hi = -Infinity
  for (let i = 0; i < data.length; i++) { const v = data[i]; if (v < lo) lo = v; if (v > hi) hi = v }
  return [lo, hi]
}
