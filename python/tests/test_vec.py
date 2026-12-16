"""agwi.vec against the reference _agwi_svc.

Native (Numba available): whole images, the setting of Table 2 and the ablation switches.
Any runtime (Numba or not): the reference loop in plain Python on a crop, which is what the
browser runs as its runtime check.
"""
from dataclasses import replace

import numpy as np
import pytest

from conftest import SAMPLES
from lga import methods_v2 as m
from agwi import vec

IMAGES = ["jagung3.png", "bsds500/3063.png", "bsds500/29030.png"]
BASE = m.AGWiParams()
VARIANTS = {
    "table2": (BASE, "none"),
    "A2_freq_only": (replace(BASE, adapt_scale=False, sigma_static=2.24), "none"),
    "A3_scale_only": (replace(BASE, adapt_freq=False, f_static=0.25), "none"),
    "A10_octave": (replace(BASE, sigma_relation="octave"), "none"),
    "A11_l2norm": (replace(BASE, l2_normalize=True), "none"),
    "A12_static_fmin": (replace(BASE, adapt_freq=False, adapt_scale=False,
                                f_static=BASE.f_min, sigma_static=0.1873906 / BASE.f_min), "none"),
    "A13_cdf": (BASE, "cdf"),
    "ks5_fmin008": (replace(BASE, k_steepness=5.0, f_min=0.08), "none"),
}
TOL = 1e-12


def to_png_u8(mag):
    """Quantization of run_experiment.save_magnitude_png (truncation, not rounding)."""
    mn, mx = mag.min(), mag.max()
    norm = (mag - mn) / (mx - mn) if mx > mn else np.zeros_like(mag)
    return (norm * 255).astype(np.uint8)


def _inputs(name, mode, params):
    gray_f, _ = m.preprocess(SAMPLES / name)
    rho = m.estimate_density_sobel(gray_f, params.sobel_ksize, params.density_blur)
    rho = m.transform_rho(rho, mode, 0)
    return gray_f, rho


@pytest.mark.skipif(not m.NUMBA_AVAILABLE, reason="needs Numba (native run)")
@pytest.mark.parametrize("variant", list(VARIANTS))
@pytest.mark.parametrize("name", IMAGES)
def test_vec_matches_numba_full_image(name, variant):
    params, mode = VARIANTS[variant]
    gray_f, rho = _inputs(name, mode, params)
    args = vec.svc_args(gray_f, rho, params)
    ref = m._agwi_svc(*args)
    got = vec.agwi_svc(*args)
    d = float(np.abs(got - ref).max())
    flips = int((to_png_u8(got) != to_png_u8(ref)).sum())
    print(f"{name} {variant}: max|d|={d:.3g} png_flips={flips}")
    assert d <= TOL * max(1.0, float(ref.max()))
    assert flips == 0


@pytest.mark.parametrize("name", IMAGES[:2])
def test_vec_matches_python_reference_on_crop(name):
    params, _ = VARIANTS["table2"]
    gray_f, rho = _inputs(name, "none", params)
    g, r = gray_f[60:84, 90:114].copy(), rho[60:84, 90:114].copy()
    args = vec.svc_args(g, r, params)
    py_loop = getattr(m._agwi_svc, "py_func", m._agwi_svc)   # plain-Python reference loop
    ref = py_loop(*args)
    got = vec.agwi_svc(*args)
    assert float(np.abs(got - ref).max()) <= TOL
