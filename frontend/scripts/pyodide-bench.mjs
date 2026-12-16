// Times the A-GWi kernel loop in Pyodide (the browser runtime) under Node:
//   - agwi.vec.run_agwi on whole sample images (what the app runs),
//   - the verbatim lga.methods_v2._agwi_svc in plain Python on a crop (the runtime check),
// and, when NATIVE_DIR holds native_<image>.npy maps, the largest difference to native.
//
//   node scripts/pyodide-bench.mjs            (needs network for the Pyodide packages)
import { loadPyodide, version } from 'pyodide'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const packageCacheDir = join(root, 'frontend', 'node_modules', '.cache', 'pyodide')
const t0 = performance.now()
const py = await loadPyodide({ packageBaseUrl: `https://cdn.jsdelivr.net/pyodide/v${version}/full/`, packageCacheDir })
await py.loadPackage(['numpy', 'opencv-python', 'pillow'])
console.log(`pyodide ${version}: runtime + numpy/opencv/pillow ${((performance.now() - t0) / 1000).toFixed(1)} s`)
py.FS.mkdirTree('/repo')
py.FS.mount(py.FS.filesystems.NODEFS, { root }, '/repo')
if (process.env.NATIVE_DIR) {
  py.FS.mkdirTree('/native')
  py.FS.mount(py.FS.filesystems.NODEFS, { root: process.env.NATIVE_DIR }, '/native')
}
await py.runPythonAsync(`
import os, sys, time
import numpy as np
sys.path.insert(0, "/repo/python")
sys.dont_write_bytecode = True
from lga import methods_v2 as m
from agwi import vec
print("numba available:", m.NUMBA_AVAILABLE)
S = "/repo/frontend/public/samples/"
for name in ["bsds500/3063.png", "jagung3.png"]:
    g, _ = m.preprocess(S + name)
    times, per_o = [], []
    for _ in range(3):
        marks = [time.perf_counter()]
        t = time.perf_counter()
        e, _ = vec.run_agwi(g, on_orientation=lambda o, th, r: marks.append(time.perf_counter()))
        times.append(time.perf_counter() - t)
        per_o.append(np.diff(marks[1:]).mean() if len(marks) > 2 else float("nan"))
    msg = f"{name} {g.shape}: vec min {min(times):.2f} s (runs {', '.join(f'{x:.2f}' for x in times)}), ~{np.mean(per_o):.2f} s per orientation"
    ref = "/native/native_" + name.replace("/", "_") + ".npy"
    if os.path.exists(ref):
        n = np.load(ref)
        d = np.abs(e - n)
        u8 = lambda a: ((a - a.min()) / (a.max() - a.min()) * 255).astype(np.uint8)
        msg += f"; vs native: max|d| {d.max():.3g}, pixels != {int((d > 0).sum())}, png flips {int((u8(e) != u8(n)).sum())}"
    print(msg)
    rho = m.estimate_density_sobel(g)
    for size in (16, 32):
        gc, rc = g[60:60 + size, 90:90 + size].copy(), rho[60:60 + size, 90:90 + size].copy()
        args = vec.svc_args(gc, rc, m.AGWiParams())
        t = time.perf_counter(); ref_loop = m._agwi_svc(*args); dt = time.perf_counter() - t
        d = float(np.abs(vec.agwi_svc(*args) - ref_loop).max())
        print(f"   verbatim _agwi_svc (plain Python) {size}x{size}: {dt:.2f} s, max|vec - verbatim| = {d:.3g}")
`)
