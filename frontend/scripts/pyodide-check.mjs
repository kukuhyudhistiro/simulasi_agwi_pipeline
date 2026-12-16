// Runs the Python test suite (python/tests) inside Pyodide under Node, with the
// same Pyodide version and packages as the browser worker. This checks that the
// vendored lga/ code and agwi give the native numbers in WebAssembly
// (tests/test_cross_runtime.py) and pass every runtime fidelity check.
//
//   npm run check:pyodide [-- pytest args]  (needs network: packages from the Pyodide CDN, pytest from PyPI)
import { loadPyodide, version } from 'pyodide'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const t0 = performance.now()
// Downloaded wheels are cached in node_modules/.cache/pyodide (git-ignored); the default
// would be a relative "https:/cdn.jsdelivr.net/..." folder in the working directory.
const packageCacheDir = join(root, 'frontend', 'node_modules', '.cache', 'pyodide')
const py = await loadPyodide({ packageBaseUrl: `https://cdn.jsdelivr.net/pyodide/v${version}/full/`, packageCacheDir })
await py.loadPackage(['numpy', 'pillow', 'opencv-python', 'scipy', 'scikit-image', 'pandas', 'micropip'])
const tLoad = performance.now()
py.FS.mkdirTree('/repo')
py.FS.mount(py.FS.filesystems.NODEFS, { root }, '/repo')
await py.runPythonAsync(`
import micropip
await micropip.install("pytest")
`)
// Extra arguments go to pytest, e.g. npm run check:pyodide -- python/tests/test_stage7.py -x
const extra = process.argv.slice(2).map((x) => (x.startsWith('python/') ? `/repo/${x}` : x))
py.globals.set('ARGV_EXTRA', py.toPy(extra.length ? extra : ['/repo/python/tests']))
const code = await py.runPythonAsync(`
import os, sys, pytest
os.environ["AGWI_SAMPLES"] = "/repo/frontend/public/samples"
sys.dont_write_bytecode = True
pytest.main(["-q", "-p", "no:cacheprovider", "-p", "no:warnings", *ARGV_EXTRA])
`)
const tRun = performance.now()
console.log(`pyodide ${version}: packages ${((tLoad - t0) / 1000).toFixed(1)} s, tests ${((tRun - tLoad) / 1000).toFixed(1)} s`)
process.exit(Number(code) === 0 ? 0 : 1)
