import { useCallback, useEffect, useRef, useState } from 'react'
import { createEngine } from '../engine/Engine.js'

// Pipeline state: engine status, input image, parameters, selected pixel, and the
// results of the engine operations needed by the active stage. Results are cached
// by (op, image, params, options); the worker caches the computation itself, so
// switching stages back and forth costs only the transfer of the arrays.
// While a new parameter set is computing, `get` keeps returning the latest result of
// the same op, image and options (`isStale` tells), so the views stay on screen and
// update in place instead of blanking to "Computing…" at every change.
let ENGINE = null
const getEngine = () => (ENGINE ??= createEngine())
const MAX_RESULTS = 40

const keyOf = (op, imageKey, params, options) =>
  `${op}|${imageKey}|${JSON.stringify(params)}|${JSON.stringify(options ?? {})}`
const latestOf = (op, imageKey, options) => `${op}|${imageKey}|${JSON.stringify(options ?? {})}`


export function usePipeline() {
  const engine = getEngine()
  const [status, setStatus] = useState({ phase: 'runtime' })
  const [meta, setMeta] = useState(null)
  const [imageSpec, setImageSpec] = useState({ sample: 'jagung3' })
  const [image, setImage] = useState(null)
  const [params, setParams] = useState({ preset: 'table2' })
  const [pixel, setPixel] = useState(null)
  const [results, setResults] = useState({})
  const [error, setError] = useState(null)
  const [pending, setPending] = useState(0)
  const inflight = useRef(new Set())
  const latest = useRef(new Map())         // latestOf(...) -> last result that arrived

  useEffect(() => engine.onStatus(setStatus), [engine])
  useEffect(() => { engine.run('meta').then(setMeta).catch((e) => setError(e.message)) }, [engine])

  // Load the image (sample, synthetic or upload) once; later calls use its key.
  useEffect(() => {
    let alive = true
    setPending((n) => n + 1)
    engine.run('load_image', { image: imageSpec })
      .then((r) => {
        if (!alive) return
        setImage(r)
        setError(null)
        const { height, width } = r.image
        setPixel(r.image.default_pixel ?? r.image.synthetic?.default_pixel ?? [Math.floor(width / 2), Math.floor(height / 2)])
      })
      .catch((e) => alive && setError(e.message))
      .finally(() => setPending((n) => n - 1))
    return () => { alive = false }
  }, [engine, imageSpec])

  const imageKey = image?.image_key

  const request = useCallback((op, options) => {
    if (!imageKey) return
    const key = keyOf(op, imageKey, params, options)
    if (inflight.current.has(key)) return
    inflight.current.add(key)
    setPending((n) => n + 1)
    engine.run(op, { image: { image_key: imageKey }, params, options })
      .then((r) => {
        setError(null)
        latest.current.set(latestOf(op, imageKey, options), r)
        if (latest.current.size > MAX_RESULTS) latest.current.delete(latest.current.keys().next().value)
        setResults((old) => {
          const next = { ...old, [key]: r }
          const keys = Object.keys(next)
          if (keys.length > MAX_RESULTS) delete next[keys[0]]
          return next
        })
      })
      .catch((e) => setError(e.message))
      .finally(() => { inflight.current.delete(key); setPending((n) => n - 1) })
  }, [engine, imageKey, params])

  const get = useCallback(
    (op, options) => (imageKey
      ? results[keyOf(op, imageKey, params, options)] ?? latest.current.get(latestOf(op, imageKey, options))
      : undefined),
    [results, imageKey, params],
  )
  const has = useCallback(
    (op, options) => !!imageKey && keyOf(op, imageKey, params, options) in results,
    [results, imageKey, params],
  )
  const isStale = useCallback((op, options) => !has(op, options) && !!get(op, options), [has, get])

  return {
    engine, status, meta, error, busy: pending > 0,
    imageSpec, setImageSpec, image, params, setParams, pixel, setPixel,
    request, get, has, isStale,
  }
}

// Fetch the ops a stage needs (and E_norm for the side-by-side final result).
export function useStageData(pl, stage, extra = []) {
  const { request, has, image, params } = pl
  useEffect(() => {
    if (!image) return
    for (const op of [...stage.ops, ...extra]) if (!has(op)) request(op)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage, image, params, has, request, extra.join(',')])
}

// Trace of the selected pixel up to the active stage.
export function useTrace(pl, n) {
  const { request, get, has, image, pixel } = pl
  const options = pixel ? { pixel, stage: n } : null
  useEffect(() => {
    if (image && options && !has('trace_pixel', options)) request('trace_pixel', options)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [image, pixel?.[0], pixel?.[1], n, request, has])
  return options ? get('trace_pixel', options)?.trace : undefined
}

// A pixel-dependent op (e.g. kernel_at: window tracer of the selected pixel).
export function usePixelOp(pl, op, enabled = true) {
  const { request, get, has, image, pixel } = pl
  const options = pixel ? { pixel } : null
  useEffect(() => {
    if (enabled && image && options && !has(op, options)) request(op, options)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, image, pixel?.[0], pixel?.[1], op, request, has])
  return options ? get(op, options) : undefined
}
