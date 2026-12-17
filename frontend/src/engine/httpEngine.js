import { createActivity } from './activity.js'

// Optional engine: FastAPI backend (backend/main.py), same ops and result shape.
// Arrays arrive base64-encoded and are decoded to typed arrays here.
const ROUTE = { meta: ['GET', '/api/meta'], trace_pixel: ['POST', '/api/trace/pixel'] }
const DTYPES = { float32: Float32Array, float64: Float64Array, int32: Int32Array, uint8: Uint8Array }

function decode(a) {
  const bin = atob(a.data)
  const u8 = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i)
  const T = DTYPES[a.dtype] ?? Uint8Array
  return { dtype: a.dtype, shape: a.shape, data: new T(u8.buffer) }
}

export function createHttpEngine(base) {
  const activity = createActivity({ libs: ['FastAPI'] })
  async function request(op, payload) {
    const [method, path] = ROUTE[op] ?? ['POST', `/api/agwi/${op}`]
    const res = await fetch(base + path, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: method === 'POST' ? JSON.stringify(payload ?? {}) : undefined,
    })
    const body = await res.json()
    if (!res.ok) throw Object.assign(new Error(body.detail?.message ?? res.statusText), body.detail)
    if (body.arrays) for (const k of Object.keys(body.arrays)) body.arrays[k] = decode(body.arrays[k])
    return body
  }
  return {
    kind: 'http',
    base,
    run(op, payload, { priority = 'normal' } = {}) {
      return activity.track(op, priority, request(op, payload))
    },
    prefetch() {},
    onStatus(fn) { fn({ phase: 'ready' }); return () => {} },
    onInfo: activity.onInfo,
    dispose() {},
  }
}
