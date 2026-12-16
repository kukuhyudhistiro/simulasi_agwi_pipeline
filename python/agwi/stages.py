"""One function per pipeline stage (Figure 2 and Algorithm 1 of the A-GWi paper).

Every number comes from the vendored reference script ``lga.methods_v2``. Where the
reference computes a stage inside one function (``preprocess`` reads a file and returns
only the final arrays; ``_agwi_svc`` runs Stages 3-6 in one loop), the same operations are
repeated here step by step so that the intermediate maps can be shown, and a fidelity
check confirms that the step-by-step result equals the reference result exactly.

Blocks tied to a formula carry ``# [<ID>] begin/end`` markers (see codemap.py).
Each function returns a dict:
    arrays    maps for display (encoded by codec.py)
    tables    small JSON tables
    stats     scalars
    fidelity  list of checks (fidelity.py)
    keep      values kept in the cache for later stages and the trace (not sent)
"""
from __future__ import annotations

import os
import tempfile

import cv2
import numpy as np

from lga import methods_v2 as m

from .fidelity import compare, equal


def _reference_preprocess(rgb: np.ndarray, use_he: bool):
    """``methods_v2.preprocess`` itself. It takes a file path (cv2.imread), so the RGB
    pixels are written to a lossless PNG first; reading it back gives the same pixels."""
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        cv2.imwrite(path, np.ascontiguousarray(rgb[:, :, ::-1]))   # RGB -> BGR for imwrite
        return m.preprocess(path, use_he=use_he)
    finally:
        os.remove(path)


# ----------------------------------------------------------------------------- Stage 1
def s1_preprocess(rgb: np.ndarray, p: dict) -> dict:
    """F2.1-F2.2: BT.601 grayscale (float64, then truncated to uint8), cv2.equalizeHist, /255."""
    he_on = bool(p["he"])
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    # [F2.1] begin
    gray = (0.299 * r.astype(np.float64) +
            0.587 * g.astype(np.float64) +
            0.114 * b.astype(np.float64))                    # Eq. (1)
    gray_u8 = np.clip(gray, 0, 255).astype(np.uint8)         # truncated, not rounded
    # [F2.1] end
    # [F2.2] begin
    he_u8 = cv2.equalizeHist(gray_u8) if he_on else None     # HistEq (OpenCV)
    src = he_u8 if he_on else gray_u8
    I = src.astype(np.float64) / 255.0                       # Eq. (2)
    # [F2.2] end
    ref_I, ref_u8 = _reference_preprocess(rgb, he_on)
    hist_gray = np.bincount(gray_u8.ravel(), minlength=256)
    hist_out = np.bincount(src.ravel(), minlength=256)
    lut = np.full(256, -1, np.int64)                         # gray level -> equalized level
    lut[gray_u8.ravel()] = src.ravel()
    checks = [compare("I_norm == methods_v2.preprocess(...)[0]", I, ref_I),
              compare("uint8 image == methods_v2.preprocess(...)[1]", src, ref_u8)]
    if he_on:
        checks.append(equal("HistEq is a point LUT of I_gray (cv2.equalizeHist)",
                            bool(np.array_equal(lut[gray_u8], src)), True))
    return dict(
        arrays=dict(gray_u8=gray_u8, he_u8=he_u8, I_norm=I),
        tables=dict(hist_gray=hist_gray.tolist(), hist_out=hist_out.tolist(),
                    cdf_gray=(np.cumsum(hist_gray) / gray_u8.size).tolist(), lut=lut.tolist()),
        stats=dict(height=int(I.shape[0]), width=int(I.shape[1]), he=he_on,
                   I_min=float(I.min()), I_max=float(I.max()), I_mean=float(I.mean())),
        fidelity=checks,
        keep=dict(gray=gray, gray_u8=gray_u8, he_u8=he_u8, I=I),
    )


# ----------------------------------------------------------------------------- Stage 2
def _hist01(a: np.ndarray, bins: int = 100) -> list:
    return np.histogram(a, bins=bins, range=(0.0, 1.0))[0].tolist()


def _rho_stats(rho: np.ndarray, p: dict) -> dict:
    return dict(rho_min=float(rho.min()), rho_max=float(rho.max()), rho_mean=float(rho.mean()),
                rho_median=float(np.median(rho)), rho_p90=float(np.percentile(rho, 90)),
                rho_p99=float(np.percentile(rho, 99)),
                frac_above_center=float(np.mean(rho > p["rho_center"])))


def s2_activity(I: np.ndarray, p: dict) -> dict:
    """F2.3-F2.6: Sobel 5x5 -> E_grad -> min-max -> GaussianBlur 5x5 = rho_L.

    The same operations as methods_v2.estimate_density_sobel, kept apart so that every
    intermediate map can be shown. Ablation A8 (density='variance') replaces the gradient
    energy with the local variance (estimate_density_variance); A13/A7 transform rho_L
    afterwards (transform_rho: 'cdf' rank normalisation, 'shuffle' spatial permutation).
    """
    ks, bk = int(p["sobel_ksize"]), int(p["density_blur"])
    gx = gy = None
    if p["density"] == "sobel":
        # [F2.3] begin
        gx = cv2.Sobel(I, cv2.CV_64F, 1, 0, ksize=ks)            # Eq. (3)
        # [F2.3] end
        # [F2.4] begin
        gy = cv2.Sobel(I, cv2.CV_64F, 0, 1, ksize=ks)            # Eq. (4)
        # [F2.4] end
        # [F2.5] begin
        energy = np.sqrt(gx ** 2 + gy ** 2)                      # Eq. (5)
        # [F2.5] end
        ref = m.estimate_density_sobel(I, ks, bk)
        ref_name = "estimate_density_sobel"
    else:                                                        # ablation A8
        mean = cv2.boxFilter(I, cv2.CV_64F, (ks, ks))
        mean_sq = cv2.boxFilter(I ** 2, cv2.CV_64F, (ks, ks))
        energy = np.maximum(mean_sq - mean ** 2, 0)
        ref = m.estimate_density_variance(I, ks, bk)
        ref_name = "estimate_density_variance"
    # [F2.6] begin
    e_n = cv2.normalize(energy, None, 0, 1, cv2.NORM_MINMAX)     # minmax(E_grad)
    rho_raw = cv2.GaussianBlur(e_n, (bk, bk), 0).astype(np.float64)   # Eq. (6)
    # [F2.6] end
    rho = m.transform_rho(rho_raw, p["rho_transform"])           # 'none' returns rho_raw
    kx, ky = cv2.getDerivKernels(1, 0, ks, normalize=False, ktype=cv2.CV_64F)
    checks = [compare(f"rho_L == methods_v2.{ref_name}(I_norm)", rho_raw, ref)]
    if p["rho_transform"] != "none":
        checks.append(compare(f"transform_rho(rho_L, {p['rho_transform']!r}) as in run_agwi",
                              rho, m.transform_rho(ref, p["rho_transform"])))
    blur_sigma = 0.3 * ((bk - 1) * 0.5 - 1) + 0.8                # OpenCV rule for sigma = 0
    return dict(
        arrays=dict(gx=gx, gy=gy, energy=energy, energy_n=e_n, rho_raw=rho_raw,
                    rho=rho if p["rho_transform"] != "none" else None),
        tables=dict(hist_rho=_hist01(rho), hist_rho_raw=_hist01(rho_raw),
                    sobel_kx=kx.ravel().tolist(), sobel_ky=ky.ravel().tolist()),
        stats=dict(density=p["density"], rho_transform=p["rho_transform"],
                   energy_min=float(energy.min()), energy_max=float(energy.max()),
                   blur_ksize=bk, blur_sigma=blur_sigma, sobel_ksize=ks,
                   rho_center=p["rho_center"], **_rho_stats(rho, p)),
        fidelity=checks,
        keep=dict(gx=gx, gy=gy, energy=energy, energy_n=e_n, rho_raw=rho_raw, rho=rho),
    )


# ----------------------------------------------------------------------------- Stage 3
def s3_adaptive(rho: np.ndarray, p: dict) -> dict:
    """D2.1, F2.7-F2.9: logistic map of rho_L to f0, sigma_x = c / f0, sigma_y = sigma_x / gamma.

    Computed by agwi.vec.adaptive_maps, which repeats the per-pixel arithmetic of
    methods_v2._agwi_svc; checked against methods_v2.compute_f0_sigma_maps.
    """
    from . import vec
    c = m.SIGMA_COEF[p["sigma_relation"]]
    f0, sx, sy = vec.adaptive_maps(rho, p["k_steepness"], p["f_min"], p["f_max"], p["rho_center"],
                                   p["aspect"], c, p["adapt_freq"], p["adapt_scale"],
                                   p["f_static"], p["sigma_static"])
    S = 1.0 / (1.0 + np.exp(-p["k_steepness"] * (rho - p["rho_center"])))
    ref_f0, ref_sigma = m.compute_f0_sigma_maps(rho, agwi_params_of(p))
    fmin, fmax = p["f_min"], p["f_max"]
    band = 0.01 * (fmax - fmin)                                   # diagnose_adaptation.py
    xs = np.linspace(0.0, 1.0, 201)
    curve = fmin + (fmax - fmin) / (1.0 + np.exp(-p["k_steepness"] * (xs - p["rho_center"])))
    med = float(np.median(rho))
    lo, hi = (min(fmin, fmax), max(fmin, fmax))
    return dict(
        arrays=dict(S=S, f0=f0, sigma_x=sx, sigma_y=sy),
        tables=dict(curve_rho=xs.tolist(), curve_f0=curve.tolist(), hist_rho=_hist01(rho),
                    hist_f0=np.histogram(f0, bins=80, range=(lo, hi if hi > lo else lo + 1e-6))[0].tolist()),
        stats=dict(c=c, f_min=fmin, f_max=fmax, k_s=p["k_steepness"], rho_c=p["rho_center"],
                   gamma=p["aspect"], adapt_freq=p["adapt_freq"], adapt_scale=p["adapt_scale"],
                   rho_median=med, z_at_median=float(p["k_steepness"] * (med - p["rho_center"])),
                   f0_min=float(f0.min()), f0_max=float(f0.max()), f0_median=float(np.median(f0)),
                   f0_p99=float(np.percentile(f0, 99)),
                   frac_f0_at_fmin=float(np.mean(f0 < fmin + band)),
                   frac_f0_above_mid=float(np.mean(f0 > 0.5 * (fmin + fmax))),
                   sigma_min=float(sx.min()), sigma_max=float(sx.max()),
                   sigma_bounds=[c / fmax, c / fmin]),
        fidelity=[compare("f0 == methods_v2.compute_f0_sigma_maps(...)[0]", f0, ref_f0),
                  compare("sigma_x == methods_v2.compute_f0_sigma_maps(...)[1]", sx, ref_sigma)],
        keep=dict(S=S, f0=f0, sigma_x=sx, sigma_y=sy, c=c),
    )


def agwi_params_of(p: dict):
    from .presets import agwi_params
    return agwi_params(p)


# ----------------------------------------------------------------------------- Stage 4
def kernel_bank(f0: float, sx: float, sy: float, n_orient: int, ksize: int):
    """Kernels of one pixel for every orientation, tap by tap as in _agwi_svc.

    Returns dict of [N, k, k] arrays: x (row offset), y (column offset), xr = m', yr = n',
    env (Gaussian), car (sine carrier), psi = env * car. Scalar math (math.exp/sin) is used
    for display; the response maps of Stage 5 come from agwi.vec.
    """
    import math
    half = ksize // 2
    out = {k: np.zeros((n_orient, ksize, ksize)) for k in ("x", "y", "xr", "yr", "env", "car", "psi")}
    step = math.pi / n_orient
    sx2, sy2, tpf = sx ** 2, sy ** 2, 2.0 * math.pi * f0
    for o in range(n_orient):
        th = o * step
        c, s = math.cos(th), math.sin(th)
        for xi in range(ksize):
            for yi in range(ksize):
                x, y = xi - half + 0.0, yi - half + 0.0
                xp, yp = x * c + y * s, -x * s + y * c
                g = math.exp(-0.5 * ((xp * xp) / sx2 + (yp * yp) / sy2))
                sn = math.sin(tpf * xp)
                for key, v in (("x", x), ("y", y), ("xr", xp), ("yr", yp), ("env", g), ("car", sn), ("psi", g * sn)):
                    out[key][o, xi, yi] = v
    return out


def _norm_map(f0, sx, sy, ksize, theta=0.0):
    """Per-pixel L2 norm of the kernel at one orientation (vectorized, same formula)."""
    import math
    half = ksize // 2
    c, s = math.cos(theta), math.sin(theta)
    sq = np.zeros(f0.shape)
    sx2, sy2, tpf = sx ** 2, sy ** 2, 2.0 * np.pi * f0
    for xi in range(ksize):
        for yi in range(ksize):
            x, y = xi - half + 0.0, yi - half + 0.0
            xp, yp = x * c + y * s, -x * s + y * c
            kval = np.exp(-0.5 * ((xp * xp) / sx2 + (yp * yp) / sy2)) * np.sin(tpf * xp)
            sq += kval * kval
    return np.sqrt(sq)


QUANTILES = (0.5, 0.9, 0.99, 0.999, 1.0)


def s4_kernel(rho: np.ndarray, s3: dict, p: dict) -> dict:
    """D2.2, D2.3, F2.10: the kernel changes from pixel to pixel. Pixel-independent part:
    the norm map at theta = 0, sample kernels at rho_L quantiles and at f_min / f_max, and
    the L2 norm per orientation (Section 3.5 reports 3.010 at f_min and 0.030 at f_max)."""
    N, k, g = int(p["n_orientations"]), int(p["kernel_size"]), p["aspect"]
    c = s3["c"]
    f0, sx, sy = s3["f0"], s3["sigma_x"], s3["sigma_y"]
    norm0 = _norm_map(f0, sx, sy, k)
    flat = rho.ravel()
    samples, kernels = [], []
    for q in QUANTILES:
        qv = float(np.quantile(flat, q))
        i = int(np.argmin(np.abs(flat - qv)))
        yy, xx = divmod(i, rho.shape[1])
        b = kernel_bank(float(f0[yy, xx]), float(sx[yy, xx]), float(sy[yy, xx]), N, k)
        kernels.append(b["psi"])
        samples.append(dict(q=q, x=xx, y=yy, rho=float(rho[yy, xx]), f0=float(f0[yy, xx]),
                            sigma_x=float(sx[yy, xx]), sigma_y=float(sy[yy, xx]),
                            norm=[float(np.linalg.norm(b["psi"][o])) for o in range(N)]))
    refs = {}
    for name, f in (("f_min", p["f_min"]), ("f_max", p["f_max"])):
        sxf = c / f
        b = kernel_bank(f, sxf, sxf / g, N, k)
        refs[name] = dict(f0=f, sigma_x=sxf, sigma_y=sxf / g, kernels=b["psi"],
                          norm=[float(np.linalg.norm(b["psi"][o])) for o in range(N)],
                          dc=[float(b["psi"][o].sum()) for o in range(N)])
    return dict(
        arrays=dict(norm0=norm0, sample_kernels=np.stack(kernels),
                    ref_kernels=np.stack([refs["f_min"]["kernels"], refs["f_max"]["kernels"]])),
        tables=dict(samples=samples, theta_deg=[o * 180.0 / N for o in range(N)],
                    refs={n: {k2: v for k2, v in r.items() if k2 != "kernels"} for n, r in refs.items()}),
        stats=dict(N=N, k=k, gamma=g, c=c, norm0_min=float(norm0.min()), norm0_max=float(norm0.max()),
                   norm0_median=float(np.median(norm0)), taps=N * k * k,
                   lam_fmin=1.0 / p["f_min"], lam_fmax=1.0 / p["f_max"]),
        fidelity=[],
        keep=dict(norm0=norm0),
    )


def kernel_at(I: np.ndarray, s3: dict, R: np.ndarray, p: dict, pixel) -> dict:
    """Window tracer at one pixel: the reflect-padded 7x7 patch, the kernel for every
    orientation, the products and their sum, checked against the vectorized R_o."""
    N, k = int(p["n_orientations"]), int(p["kernel_size"])
    x, y = int(pixel[0]), int(pixel[1])
    half = k // 2
    padded = cv2.copyMakeBorder(I.astype(np.float64), half, half, half, half, cv2.BORDER_REFLECT)
    patch = padded[y:y + k, x:x + k].copy()                      # = image_padded[r + xi, c + yi]
    f0, sx, sy = float(s3["f0"][y, x]), float(s3["sigma_x"][y, x]), float(s3["sigma_y"][y, x])
    b = kernel_bank(f0, sx, sy, N, k)
    prod = patch[None] * b["psi"]
    Rseq = np.zeros(N)
    for o in range(N):                                           # tap order of _agwi_svc
        acc, sq = 0.0, 0.0
        for xi in range(k):
            for yi in range(k):
                acc += patch[xi, yi] * b["psi"][o, xi, yi]
                sq += b["psi"][o, xi, yi] ** 2
        Rseq[o] = acc / np.sqrt(sq) if (p["l2_normalize"] and sq > 0) else acc
    Rv = R[:, y, x]
    win = int(np.argmax(np.abs(Rv)))
    return dict(
        arrays=dict(patch=patch, prod=prod, **b),
        tables=dict(R=Rv.tolist(), R_tap=Rseq.tolist(), absR=np.abs(Rv).tolist(),
                    norm=[float(np.linalg.norm(b["psi"][o])) for o in range(N)],
                    dc=[float(b["psi"][o].sum()) for o in range(N)],
                    theta_deg=[o * 180.0 / N for o in range(N)]),
        stats=dict(pixel=[x, y], f0=f0, sigma_x=sx, sigma_y=sy, winner=win,
                   E=float(np.abs(Rv).max()), border=bool(x < half or y < half or
                                                         x >= I.shape[1] - half or y >= I.shape[0] - half)),
        fidelity=[compare("Σ patch·ψ (tap by tap, math.exp/sin) vs R_o of agwi.vec at this pixel", Rseq, Rv, tol=1e-12)],
    )


# ----------------------------------------------------------------------------- Stage 5
def s5_response(I: np.ndarray, rho: np.ndarray, p: dict) -> dict:
    """F2.11: signed response R_o for every orientation (agwi.vec.iter_orientations with the
    arguments methods_v2.run_agwi passes to _agwi_svc, including BORDER_REFLECT padding)."""
    from . import vec
    from .presets import agwi_params
    args = vec.svc_args(I, rho, agwi_params(p))
    R = np.stack([r for _, _, r in vec.iter_orientations(*args)])
    N = R.shape[0]
    absR = np.abs(R)
    return dict(
        arrays=dict(R=R),
        tables=dict(theta_deg=[o * 180.0 / N for o in range(N)],
                    mean_abs=absR.reshape(N, -1).mean(1).tolist(), max_abs=absR.reshape(N, -1).max(1).tolist()),
        stats=dict(N=N, k=int(p["kernel_size"]), border="BORDER_REFLECT", R_min=float(R.min()), R_max=float(R.max()),
                   l2_normalize=bool(p["l2_normalize"])),
        fidelity=[equal("padding = cv2.copyMakeBorder(..., BORDER_REFLECT) as in run_agwi",
                        bool(np.array_equal(args[0], cv2.copyMakeBorder(I, int(p["kernel_size"]) // 2, int(p["kernel_size"]) // 2,
                                                                        int(p["kernel_size"]) // 2, int(p["kernel_size"]) // 2,
                                                                        cv2.BORDER_REFLECT))), True)],
        keep=dict(R=R, args=args),
    )


# ----------------------------------------------------------------------------- Stage 6
CROP = 16


def s6_pool(R: np.ndarray, args: tuple, p: dict) -> dict:
    """F2.12-F2.14: |R_o|, maximum over orientations (E_AGWi), per-image min-max (E_norm).

    Checks: the verbatim _agwi_svc (plain Python, or its .py_func under Numba) on a 16x16
    crop at the image centre must give exactly the same E; natively with Numba, the whole
    image is also compared with the compiled _agwi_svc."""
    # [F2.12] begin
    M = np.abs(R)                                                # Eq. (12)
    # [F2.12] end
    # [F2.13] begin
    E = np.zeros(R.shape[1:])
    for o in range(R.shape[0]):
        np.maximum(E, M[o], out=E)                               # Eq. (13), as agwi.vec.agwi_svc
    winner = np.argmax(M, axis=0).astype(np.uint8)               # first maximum, as `m > max_mag`
    # [F2.13] end
    # [F2.14] begin
    mn, mx = E.min(), E.max()
    E_norm = (E - mn) / (mx - mn) if mx > mn else np.zeros_like(E)   # Eq. (14)
    # [F2.14] end
    H, W = E.shape
    cs = min(CROP, H, W)
    y0, x0 = (H - cs) // 2, (W - cs) // 2
    padded, rho = args[0], args[1]
    kz = int(args[4])
    crop_args = (np.ascontiguousarray(padded[y0:y0 + cs + kz - 1, x0:x0 + cs + kz - 1]),
                 np.ascontiguousarray(rho[y0:y0 + cs, x0:x0 + cs]), cs, cs, *args[4:])
    py_loop = getattr(m._agwi_svc, "py_func", m._agwi_svc)
    # Plain-Python _agwi_svc evaluates exp/sin on scalars; numpy may round them 1 ulp
    # differently from the array kernels, hence the 1e-12 tolerance (max |Δ| is reported).
    checks = [compare(f"E ≈ methods_v2._agwi_svc verbatim (Python), crop {cs}x{cs} at ({x0}, {y0}), tol 1e-12",
                      E[y0:y0 + cs, x0:x0 + cs], py_loop(*crop_args), tol=1e-12)]
    if m.NUMBA_AVAILABLE:
        checks.append(compare("E == methods_v2._agwi_svc (Numba), whole image", E, m._agwi_svc(*args)))
    counts = np.bincount(winner.ravel(), minlength=R.shape[0])
    return dict(
        arrays=dict(E=E, E_norm=E_norm, winner=winner),
        tables=dict(winner_counts=counts.tolist(), hist_E_norm=np.histogram(E_norm, bins=100, range=(0, 1))[0].tolist(),
                    theta_deg=[o * 180.0 / R.shape[0] for o in range(R.shape[0])]),
        stats=dict(E_min=float(mn), E_max=float(mx), E_mean=float(E.mean()), crop=[x0, y0, cs],
                   numba=bool(m.NUMBA_AVAILABLE)),
        fidelity=checks,
        keep=dict(E=E, E_norm=E_norm, winner=winner, M=M),
    )


# ----------------------------------------------------------------------------- Stage 7
def _save_and_load_png(E: np.ndarray):
    """run_experiment.save_magnitude_png then evaluate_v2.load_pred_png, through a real
    PNG file as in the paper's runs. Returns (u8 written, pred read back)."""
    from PIL import Image
    from lga import evaluate_v2 as ev
    mn, mx = E.min(), E.max()
    norm = (E - mn) / (mx - mn) if mx > mn else np.zeros_like(E)
    u8 = (norm * 255).astype(np.uint8)
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        Image.fromarray(u8).save(path)
        return u8, ev.load_pred_png(path)
    finally:
        os.remove(path)


def s7_protocol(E: np.ndarray, E_norm: np.ndarray, gts, p: dict) -> dict:
    """P2.1-P2.3, F2.15-F2.17 (Section 4.2) at the selected threshold t. The 99-threshold
    curve (F2.18-F2.19) is assembled by api.py in parts. scipy, scikit-image and pandas are
    imported only here (evaluate_v2), so the browser loads them only for Stage 7."""
    from lga import evaluate_v2 as ev
    from . import evalfast as fe
    # [P2.1] begin
    u8 = (E_norm * 255).astype(np.uint8)                          # save_magnitude_png: truncation
    pred = u8.astype(np.float32) / 255.0                          # load_pred_png
    # [P2.1] end
    u8_ref, pred_ref = _save_and_load_png(E)
    t = float(p["threshold"])
    # [P2.2] begin
    B = pred >= t
    T = ev.sk_thin(B)
    # [P2.2] end
    checks = [compare("Ê == evaluate_v2.load_pred_png(save_magnitude_png(E_AGWi))", pred, pred_ref)]
    arrays = dict(E_hat=pred, binary=B, thin=T)
    stats = dict(threshold=t, n_binary=int(B.sum()), n_thin=int(T.sum()), n_gt=len(gts),
                 u8_levels=int(len(np.unique(u8))), floor_loss=float((E_norm - pred).max()))
    keep = dict(u8=u8, pred=pred, B=B, T=T)
    if gts:
        h, w = pred.shape
        max_dist = float(p["max_dist_frac"]) * np.sqrt(h * h + w * w)
        cache, total = fe.gt_cache_of(gts)
        # [P2.3] begin
        pts = np.argwhere(T)
        tp = np.zeros(len(pts), bool)
        gt_thin = np.zeros((h, w), bool)
        gt_hit = np.zeros((h, w), bool)
        cnt_r = 0
        for gp, tree in cache:
            if len(gp):
                gt_thin[gp[:, 0], gp[:, 1]] = True
            pm, n, gm = fe.match_single_annotator(pts, gp, tree, max_dist, return_gt=True)
            if len(gp):
                gt_hit[gp[gm, 0], gp[gm, 1]] = True
            tp |= pm
            cnt_r += n
        counts = (cnt_r, total, int(tp.sum()), len(pts))          # cntR, sumR, cntP, sumP
        # [P2.3] end
        # [F2.15] begin
        # [F2.16] begin
        # [F2.17] begin
        P_, R_, F_ = (float(x) for x in ev._prf(np.array(counts, dtype=np.float64)))
        # [F2.17] end
        # [F2.16] end
        # [F2.15] end
        ref = ev.evaluate_threshold(B, cache, total, max_dist)
        checks.append(equal("counts (cntR, sumR, cntP, sumP) == evaluate_v2.evaluate_threshold",
                            list(counts), [int(c) for c in ref]))
        tp_map = np.zeros((h, w), bool)
        fp_map = np.zeros((h, w), bool)
        if len(pts):
            tp_map[pts[tp, 0], pts[tp, 1]] = True
            fp_map[pts[~tp, 0], pts[~tp, 1]] = True
        arrays.update(gt_thin=gt_thin, tp=tp_map, fp=fp_map, fn=gt_thin & ~gt_hit)
        stats.update(max_dist=max_dist, counts=dict(cntR=counts[0], sumR=counts[1], cntP=counts[2], sumP=counts[3]),
                     P=P_, R=R_, F=F_)
        keep.update(tp=tp_map, fp=fp_map, gt_thin=gt_thin, gt_hit=gt_hit, max_dist=max_dist, counts=counts)
    return dict(arrays=arrays, tables={}, stats=stats, fidelity=checks, keep=keep)
