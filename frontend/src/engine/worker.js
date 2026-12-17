// Pyodide worker: runs agwi.api.dispatch (the vendored lga/ code) in the browser.
//  1. load Pyodide from the CDN and numpy, pillow, opencv-python (Stages 1-6);
//  2. write public/py/** (lga + agwi, listed in manifest.json) into /app and the
//     the sample manifest into /samples (sample files are fetched when a sample is
//     first requested, so the BSDS500 images cost nothing until chosen);
//  3. handle requests one at a time, normal ones before low-priority ones (background
//     work such as the Stage 7 PR curve parts); scipy, scikit-image and pandas are loaded before
//     the first Stage 7 request, or earlier when the page asks (prefetch 'eval').
export const PYODIDE_VERSION = '314.0.8'
const CDN = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`
const BASE = new URL(import.meta.env.BASE_URL, self.location.origin)
const DTYPES = { float32: Float32Array, float64: Float64Array, int32: Int32Array, uint8: Uint8Array }

let py = null
let handle = null
let evalPromise = null
let evalLoaded = false
let sampleManifest = {}
const sampleLoaded = new Set()
const queues = { normal: [], low: [] }
let pumping = false

const status = (phase, extra = {}) => self.postMessage({ kind: 'status', phase, ...extra })
// Libraries for the status bar: loaded, and being loaded in the background.
const BASE_LIBS = ['numpy', 'Pillow', 'OpenCV']
const EVAL_LIBS = ['SciPy', 'scikit-image', 'pandas']
const libs = (loaded, loading = []) => self.postMessage({ kind: 'libs', loaded, loading })

async function init() {
  const t0 = performance.now()
  status('runtime')
  const { loadPyodide } = await import(/* @vite-ignore */ `${CDN}pyodide.mjs`)
  py = await loadPyodide({ indexURL: CDN })
  status('packages')
  libs([], BASE_LIBS)
  await py.loadPackage(['numpy', 'pillow', 'opencv-python'])
  libs(BASE_LIBS)
  status('code')
  const manifest = await (await fetch(new URL('py/manifest.json', BASE))).json()
  await Promise.all(manifest.files.map(async (f) => {
    const text = await (await fetch(new URL(`py/${f}`, BASE))).text()
    py.FS.mkdirTree('/app/' + f.split('/').slice(0, -1).join('/'))
    py.FS.writeFile(`/app/${f}`, text)
  }))
  py.FS.mkdirTree('/samples')
  const sm = await (await fetch(new URL('samples/manifest.json', BASE))).text()
  py.FS.writeFile('/samples/manifest.json', sm)
  sampleManifest = JSON.parse(sm).samples
  py.runPython("import sys; sys.path.insert(0, '/app'); sys.dont_write_bytecode = True")
  handle = py.pyimport('agwi.webworker').handle
  status('ready', { ms: performance.now() - t0 })
}

const ready = init().catch((e) => { status('error', { message: String(e?.message ?? e) }); throw e })

// scipy + scikit-image + pandas are loaded on first use: Stage 7 (lga/evaluate_v2.py
// imports all three) and the comparison ops (phasepack for PC needs scipy.fftpack).
function needsEval(op, payload) {
  return op === 'final' || (op === 'trace_pixel' && Number(payload?.options?.stage) === 7) || op.startsWith('compare_')
}

// Rebuild typed arrays from {dtype, shape, data: Uint8Array} and collect transferables.
function unpackArrays(result, transfer) {
  if (!result?.arrays) return
  for (const [k, a] of Object.entries(result.arrays)) {
    const T = DTYPES[a.dtype] ?? Uint8Array
    const u8 = a.data
    result.arrays[k] = { dtype: a.dtype, shape: a.shape, data: new T(u8.buffer, u8.byteOffset, u8.byteLength / T.BYTES_PER_ELEMENT) }
    transfer.push(u8.buffer)
  }
}

async function fetchSample(name) {
  const s = sampleManifest[name]
  if (!s || sampleLoaded.has(name)) return
  await Promise.all([s.file, ...s.gt, s.ed, s.compare].filter(Boolean).map(async (f) => {
    const r = await fetch(new URL(`samples/${f}`, BASE))
    if (!r.ok) throw new Error(`sample file ${f}: HTTP ${r.status}`)
    const buf = new Uint8Array(await r.arrayBuffer())
    py.FS.mkdirTree('/samples/' + f.split('/').slice(0, -1).join('/'))
    py.FS.writeFile(`/samples/${f}`, buf)
  }))
  sampleLoaded.add(name)
}

// scipy + scikit-image + pandas, loaded once; `visible` shows the status while a request waits.
async function ensureEval(visible) {
  await ready
  if (evalLoaded) return
  if (!evalPromise) {
    libs(BASE_LIBS, EVAL_LIBS)
    evalPromise = py.loadPackage(['scipy', 'scikit-image', 'pandas']).then(() => { evalLoaded = true; libs([...BASE_LIBS, ...EVAL_LIBS]) })
  }
  if (visible) status('eval_packages')
  try { await evalPromise } finally { if (visible) status('ready') }
}

async function run({ id, op, payload, internal }) {
  await ready
  if (internal === 'warm_eval') {
    // Import the evaluation modules (scipy.sparse/.spatial, skimage.morphology) once in
    // the background: the first import costs ~1.5 s, which Stage 7 would otherwise wait.
    await ensureEval(false)
    py.runPython('import lga.evaluate_v2')
    return
  }
  if (payload?.image?.sample) await fetchSample(payload.image.sample)
  for (const name of payload?.set ?? []) await fetchSample(name)
  if (needsEval(op, payload)) await ensureEval(!evalLoaded)
  const t0 = performance.now()
  const proxy = handle(op, JSON.stringify(payload ?? {}))
  const out = proxy.toJs({ dict_converter: Object.fromEntries })
  proxy.destroy()
  const transfer = []
  if (out.ok) {
    unpackArrays(out.result, transfer)
    out.result.worker_ms = performance.now() - t0
  }
  self.postMessage({ id, ...out }, transfer)
}

// One request at a time, normal ones first. Before a low-priority job the worker waits
// LOW_GRACE ms: messages posted together (a stage view and its background curve) arrive
// as separate events, and a normal one may still be on its way.
const LOW_GRACE = 20
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
function pump() {
  if (pumping) return
  pumping = true
  setTimeout(async () => {
    if (!queues.normal.length && queues.low.length) await sleep(LOW_GRACE)
    const job = queues.normal.shift() ?? queues.low.shift()
    if (job) {
      try {
        await run(job)
      } catch (e) {
        if (job.id != null) self.postMessage({ id: job.id, ok: false, error: { code: 'worker', message: String(e?.message ?? e) } })
      }
    }
    pumping = false
    if (queues.normal.length || queues.low.length) pump()
  }, 0)
}

self.onmessage = ({ data }) => {
  if (data.kind === 'prefetch') {
    if (data.what === 'eval' && !evalPromise) {
      ensureEval(false).then(() => { queues.low.push({ internal: 'warm_eval' }); pump() }).catch(() => {})
    }
    return
  }
  queues[data.priority === 'low' ? 'low' : 'normal'].push(data)
  pump()
}
