// What the engine is doing, for the status bar: libraries loaded / being loaded,
// requests in flight (normal and background), and the last finished normal request.
// The worker runs normal requests first and in arrival order, so the oldest normal
// request still in flight is the one being computed (`op`).
export function createActivity(initial = {}) {
  let info = { libs: [], loading: [], normal: 0, low: 0, op: null, last: null, ...initial }
  const listeners = new Set()
  const inflight = []          // normal requests, oldest first: { op }
  let low = 0
  const set = (patch) => {
    info = { ...info, ...patch }
    listeners.forEach((fn) => fn(info))
  }
  const counts = () => ({ normal: inflight.length, low, op: inflight[0]?.op ?? null })
  return {
    set,
    // Wrap one request: counts it while it runs and records its duration.
    track(op, priority, promise) {
      const t0 = performance.now()
      const item = { op }
      if (priority === 'low') low += 1
      else inflight.push(item)
      set(counts())
      const done = (ok) => {
        if (priority === 'low') { low = Math.max(0, low - 1); set(counts()); return }
        inflight.splice(inflight.indexOf(item), 1)
        set({ ...counts(), last: { op, ms: performance.now() - t0, ok } })
      }
      return promise.then((r) => { done(true); return r }, (e) => { done(false); throw e })
    },
    onInfo(fn) { listeners.add(fn); fn(info); return () => listeners.delete(fn) },
  }
}
