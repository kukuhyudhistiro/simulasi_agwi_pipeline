"""Same numbers in every runtime: this run against the native CPython run stored in
fixtures/native_samples.json (tools/make_native_fixture.py). Run under Pyodide by
frontend/scripts/pyodide-check.mjs.

Stage 1 is integer arithmetic and must match exactly. rho_L and E_AGWi go through
OpenCV filters and exp/sin, whose last bits can differ between builds (native OpenCV 4.13
vs OpenCV 4.11 in Pyodide, native libm vs WebAssembly libm), so they are compared with a
relative tolerance of 1e-12; the 8-bit map that the evaluation reads must be identical.
"""
import hashlib
import json
import pathlib

import numpy as np
import pytest

from lga import methods_v2 as m
from agwi import images, vec

FIX = json.loads((pathlib.Path(__file__).parent / "fixtures" / "native_samples.json").read_text())
REL = 1e-12


def sha(a) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


@pytest.mark.parametrize("case", FIX["cases"], ids=lambda c: c["name"])
def test_matches_native(case):
    p = m.AGWiParams()
    rgb = images.load(case["image"])["rgb"]
    assert sha(rgb) == case["sha_rgb"]
    gray_f, gray_u8 = m.preprocess(images._find(images.samples()[case["name"]]["file"]))
    assert sha(gray_f) == case["sha_I_norm"] and sha(gray_u8) == case["sha_u8"]
    rho = m.estimate_density_sobel(gray_f, p.sobel_ksize, p.density_blur)
    f0, _ = m.compute_f0_sigma_maps(rho, p)
    E, _ = vec.run_agwi(gray_f, p, rho_L=rho)
    for j, (x, y) in enumerate(case["pixels"]):
        assert rho[y, x] == pytest.approx(case["rho"][j], rel=REL, abs=1e-15), ("rho", x, y)
        assert f0[y, x] == pytest.approx(case["f0"][j], rel=REL), ("f0", x, y)
        assert E[y, x] == pytest.approx(case["E"][j], rel=REL, abs=1e-15), ("E", x, y)
    assert rho.sum() == pytest.approx(case["rho_sum"], rel=REL)
    assert E.sum() == pytest.approx(case["E_sum"], rel=REL)
    mn, mx = E.min(), E.max()
    assert sha(((E - mn) / (mx - mn) * 255).astype(np.uint8)) == case["sha_png_u8"]
