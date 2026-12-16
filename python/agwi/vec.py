"""Vectorized form of ``lga.methods_v2._agwi_svc`` (Stages 3-6, Eqs. 7-13).

Why this exists: ``_agwi_svc`` is a per-pixel loop compiled with Numba. Pyodide has no
Numba, and the same loop in plain Python takes minutes per image. Here the two pixel loops
become array operations over the whole image, and the orientation and 7x7 window loops are
kept, in the same order as the reference.

Every floating-point operation is written in the same order as ``_agwi_svc`` so that each
pixel sees the same sequence of IEEE-754 operations:

  * ``f_sig = 1 / (1 + exp(-k_s * (rho - rho_c)))``, ``f0 = f_min + (f_max - f_min) * f_sig``
  * ``sigma_x = sigma_coef / f0``, ``sigma_y = sigma_x / aspect``  (division, not a reciprocal)
  * ``gauss = exp(-0.5 * (xp**2 / sigma_x**2 + yp**2 / sigma_y**2))``
  * ``kval = gauss * sin(((2 * pi) * f0) * xp)``
  * ``response += I_pad[r + xi, c + yi] * kval``, xi (row offset) outer, yi (column) inner
  * ``max_mag = max(max_mag, |response|)`` over orientations, starting at 0

The remaining source of difference is the ``exp``/``sin``/``cos`` implementation of the
runtime (order 1e-16); tests/test_vec.py measures it against the Numba function.

Axis convention (kept from the reference): ``x`` is the ROW offset and ``y`` the column
offset, so at theta = 0 the sine carrier runs down the rows.
"""
from __future__ import annotations

import math
import time
from typing import Callable, Iterator

import cv2
import numpy as np

from lga import methods_v2 as m


def adaptive_maps(rho_L: np.ndarray, k_s: float, f_min: float, f_max: float,
                  rho_center: float, aspect: float, sigma_coef: float,
                  adapt_freq: bool, adapt_scale: bool,
                  f_static: float, sigma_static: float):
    """Per-pixel (f0, sigma_x, sigma_y) exactly as computed inside ``_agwi_svc``.

    Note: this is not ``methods_v2.compute_f0_sigma_maps`` (which guards f0 with
    ``np.maximum(f0, 1e-9)`` and returns only sigma); it reproduces the kernel loop.
    """
    rho = rho_L
    # [D2.1] begin
    f_sig = 1.0 / (1.0 + np.exp(-k_s * (rho - rho_center)))
    # [D2.1] end
    # [F2.7] begin
    if adapt_freq:
        f0 = f_min + (f_max - f_min) * f_sig
    else:
        f0 = np.full(rho.shape, f_static, dtype=np.float64)
    # [F2.7] end
    # [F2.8] begin
    if adapt_scale:
        f_for_sigma = f_min + (f_max - f_min) * f_sig
        sigma_x = sigma_coef / f_for_sigma
    else:
        sigma_x = np.full(rho.shape, sigma_static, dtype=np.float64)
    # [F2.8] end
    # [F2.9] begin
    sigma_y = sigma_x / aspect
    # [F2.9] end
    return f0, sigma_x, sigma_y


def iter_orientations(image_padded, rho_L, H, W, ksize, n_orient,
                      k_s, f_min, f_max, rho_center, aspect,
                      sigma_coef, adapt_freq, adapt_scale,
                      f_static, sigma_static, l2_normalize
                      ) -> Iterator[tuple[int, float, np.ndarray]]:
    """Yield ``(o, theta, R_o)``: the signed response at each orientation (Eq. 11).

    Same arguments as ``_agwi_svc``. With ``l2_normalize`` the yielded R_o is already
    divided by the per-pixel kernel norm, as in the reference.
    """
    half_k = ksize // 2
    f0, sigma_x, sigma_y = adaptive_maps(rho_L, k_s, f_min, f_max, rho_center, aspect,
                                         sigma_coef, adapt_freq, adapt_scale,
                                         f_static, sigma_static)
    sx2 = sigma_x ** 2
    sy2 = sigma_y ** 2
    two_pi_f0 = 2.0 * np.pi * f0
    step = np.pi / n_orient
    for o in range(n_orient):
        # [D2.2] begin
        theta = o * step
        # [D2.2] end
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)
        response = np.zeros((H, W))
        sq = np.zeros((H, W)) if l2_normalize else None
        for xi in range(ksize):
            for yi in range(ksize):
                # [D2.3] begin
                x = xi - half_k + 0.0
                y = yi - half_k + 0.0
                xp = x * cos_t + y * sin_t
                yp = -x * sin_t + y * cos_t
                # [D2.3] end
                # [F2.10] begin
                gauss = np.exp(-0.5 * ((xp * xp) / sx2 + (yp * yp) / sy2))
                kval = gauss * np.sin(two_pi_f0 * xp)
                # [F2.10] end
                # [F2.11] begin
                response += image_padded[xi:xi + H, yi:yi + W] * kval
                # [F2.11] end
                if sq is not None:
                    sq += kval * kval
        if sq is not None:
            nz = sq > 0.0
            response = np.where(nz, response / np.sqrt(np.where(nz, sq, 1.0)), response)
        yield o, theta, response


def agwi_svc(image_padded, rho_L, H, W, ksize, n_orient,
             k_s, f_min, f_max, rho_center, aspect,
             sigma_coef, adapt_freq, adapt_scale,
             f_static, sigma_static, l2_normalize,
             on_orientation: Callable[[int, float, np.ndarray], None] | None = None):
    """Drop-in replacement for ``methods_v2._agwi_svc`` (Eqs. 12-13: max_o |R_o|)."""
    output = np.zeros((H, W))
    for o, theta, r in iter_orientations(image_padded, rho_L, H, W, ksize, n_orient,
                                         k_s, f_min, f_max, rho_center, aspect,
                                         sigma_coef, adapt_freq, adapt_scale,
                                         f_static, sigma_static, l2_normalize):
        # [F2.13] begin
        np.maximum(output, np.abs(r), out=output)               # F2.12 |R_o|, F2.13 max
        # [F2.13] end
        if on_orientation is not None:
            on_orientation(o, theta, r)
    return output


def svc_args(gray_f: np.ndarray, rho_L: np.ndarray, params: m.AGWiParams):
    """Arguments of ``_agwi_svc`` exactly as ``methods_v2.run_agwi`` builds them."""
    H, W = gray_f.shape
    half_k = params.kernel_size // 2
    padded = cv2.copyMakeBorder(gray_f.astype(np.float64),
                                half_k, half_k, half_k, half_k,
                                cv2.BORDER_REFLECT)
    return (padded, np.ascontiguousarray(rho_L), H, W,
            params.kernel_size, params.n_orientations,
            params.k_steepness, params.f_min, params.f_max,
            params.rho_center, params.aspect,
            m.SIGMA_COEF[params.sigma_relation],
            params.adapt_freq, params.adapt_scale,
            params.f_static, params.sigma_static,
            params.l2_normalize)


def run_agwi(gray_f, params=None, rho_L=None, density_method="sobel",
             rho_transform_mode="none", rng_seed=0, on_orientation=None):
    """``methods_v2.run_agwi`` with the Numba loop replaced by :func:`agwi_svc`.

    Everything before the loop (rho_L estimate, transform, padding) calls the vendored
    functions, so it is identical to the reference by construction.
    """
    if params is None:
        params = m.AGWiParams()
    t0 = time.perf_counter()
    if rho_L is None:
        if density_method == "variance":
            rho_L = m.estimate_density_variance(gray_f, params.sobel_ksize,
                                                params.density_blur)
        else:
            rho_L = m.estimate_density_sobel(gray_f, params.sobel_ksize,
                                             params.density_blur)
    rho_L = m.transform_rho(rho_L, rho_transform_mode, rng_seed)
    mag = agwi_svc(*svc_args(gray_f, rho_L, params), on_orientation=on_orientation)
    return mag, time.perf_counter() - t0
