// Default engine: Pyodide in a module Web Worker. Requests are queued in the
// worker; results carry typed arrays (transferred, not copied). `priority: 'low'`
// marks background work (the Stage 7 PR curve parts): the worker runs it only when
// no normal request is waiting, so drawing the stages never waits behind it.
import { createActivity } from './activity.js'

export function createPyodideEngine() {
  const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' })
  const pending = new Map()
  const listeners = new Set()
  let last = { phase: 'runtime' }
  let seq = 0
  const activity = createActivity()
  worker.onmessage = ({ data }) => {
    if (data.kind === 'libs') {
      activity.set({ libs: data.loaded, loading: data.loading })
      return
    }
    if (data.kind === 'status') {
      last = data
      listeners.forEach((fn) => fn(data))
      return
    }
    const p = pending.get(data.id)
    if (!p) return
    pending.delete(data.id)
    if (data.ok) p.resolve(data.result)
    else p.reject(Object.assign(new Error(data.error?.message ?? 'error'), data.error))
  }
  worker.onerror = (e) => {
    last = { phase: 'error', message: e.message }
    listeners.forEach((fn) => fn(last))
  }
  return {
    kind: 'pyodide',
    run(op, payload, { priority = 'normal' } = {}) {
      const id = ++seq
      return activity.track(op, priority, new Promise((resolve, reject) => {
        pending.set(id, { resolve, reject })
        worker.postMessage({ id, op, payload, priority })
      }))
    },
    // Load packages ahead of the first request that needs them (e.g. 'eval': scipy,
    // scikit-image and pandas for Stage 7), without blocking the queue.
    prefetch(what) { worker.postMessage({ kind: 'prefetch', what }) },
    onStatus(fn) { listeners.add(fn); fn(last); return () => listeners.delete(fn) },
    onInfo: activity.onInfo,
    dispose: () => worker.terminate(),
  }
}
