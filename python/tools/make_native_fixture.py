"""Write tests/fixtures/native_samples.json: native CPython numbers that every runtime
(Pyodide included, via frontend/scripts/pyodide-check.mjs) must reproduce.

Per bundled sample at the Table 2 setting: SHA-256 of the Stage 1 arrays (integer and
exact), rho_L / f0 / E_AGWi at a grid of pixels, the sum of E_AGWi, and the SHA-256 of the
8-bit map that run_experiment.save_magnitude_png writes (what evaluate_v2 reads).
E_AGWi is computed with the reference _agwi_svc (Numba) when available.

Usage (from python/):  .venv/bin/python tools/make_native_fixture.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import platform
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402

from lga import methods_v2 as m  # noqa: E402
from agwi import images, vec  # noqa: E402

OUT = ROOT / "tests" / "fixtures" / "native_samples.json"


def sha(a) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def png_u8(mag):
    mn, mx = mag.min(), mag.max()
    norm = (mag - mn) / (mx - mn) if mx > mn else np.zeros_like(mag)
    return (norm * 255).astype(np.uint8)


def main():
    p = m.AGWiParams()
    cases = []
    for name in images.samples():
        rgb = images.load({"sample": name})["rgb"]
        gray_f, gray_u8 = m.preprocess(images._find(images.samples()[name]["file"]))
        rho = m.estimate_density_sobel(gray_f, p.sobel_ksize, p.density_blur)
        f0, sigma = m.compute_f0_sigma_maps(rho, p)
        args = vec.svc_args(gray_f, rho, p)
        E = m._agwi_svc(*args)
        H, W = gray_f.shape
        ys, xs = np.meshgrid(np.linspace(3, H - 4, 7).astype(int), np.linspace(3, W - 4, 7).astype(int), indexing="ij")
        pix = [[int(x), int(y)] for x, y in zip(xs.ravel(), ys.ravel())]
        cases.append(dict(
            name=name, image={"sample": name}, shape=[H, W],
            sha_rgb=sha(rgb), sha_I_norm=sha(gray_f), sha_u8=sha(gray_u8),
            pixels=pix,
            rho=[float(rho[y, x]) for x, y in pix],
            f0=[float(f0[y, x]) for x, y in pix],
            E=[float(E[y, x]) for x, y in pix],
            rho_sum=float(rho.sum()), E_sum=float(E.sum()), E_max=float(E.max()),
            sha_png_u8=sha(png_u8(E)),
        ))
        print(f"{name}: {H}x{W}, E max {E.max():.6f}")
    meta = dict(python=sys.version.split()[0], machine=platform.machine(), numpy=np.__version__,
                opencv=cv2.__version__, numba=m.NUMBA_AVAILABLE)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dict(runtime=meta, cases=cases), indent=1) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
