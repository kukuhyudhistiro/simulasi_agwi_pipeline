"""Comparison and ablation page (Tables 4, 5, 6 and 8 of the manuscript).

Every edge map is produced as the reference runners produce it:

    preprocess      methods_v2.preprocess (Eq. 1-2), HE unless the entry says otherwise;
                    computed here from the decoded RGB as Stage 1 does (identical)
    method          methods_v2.run_canny_gm / run_canny_soft / run_sobel / run_pc /
                    run_gwc / run_gwi / run_rho_as_edgemap, and run_agwi for A-GWi and its
                    variants (agwi.vec in the browser, the Numba original natively for the
                    precomputation)
    8-bit map       run_experiment.save_magnitude_png then evaluate_v2.load_pred_png:
                    per-image min-max, truncated to uint8, read back as uint8 / 255
    evaluation      evaluate_v2 (99 thresholds, thinning, greedy matching per annotator
                    within 0.0075 x diagonal), counts through agwi.evalfast (identical)

Entries follow the manuscript:

    group "method"    Table 3 / Tables 5-6, in their row order. Canny = run_canny_gm (decision D2).
                      PC minimum wavelength 6, the run_pc default that produced the Table 5
                      numbers (author's decision, 17 Dec 2026; Table 3 prints 3). Extra rows
                      keep run_canny_soft (what the public runner calls) and PC with the
                      wavelength 3 printed in Table 3, so the differences can be seen.
    group "ablation"  Table 8 in its row order, then the other variants of run_ablation.py
    group "grid"      Table 4 (f_min x k_s); the manuscript computed it on the validation
                      split, the app on the chosen image

The 99-threshold counts of every entry on the bundled samples with ground truth are
precomputed natively (tools/precompute_compare.py -> samples/compare/<name>.json) since
all entries take minutes in the browser. The live 8-bit map is checked against the stored
map by SHA-256, and `verify` recomputes one entry's counts in the running runtime.
"""
from __future__ import annotations

import hashlib
import json
import time
import warnings

import numpy as np

from lga import methods_v2 as m

from . import evalfast as fe
from . import images, presets, vec
from .errors import ApiError

PROTOCOL = dict(n_thresholds=presets.PROTOCOL["n_thresholds"], max_dist_frac=presets.PROTOCOL["max_dist_frac"],
                he=True, map="save_magnitude_png -> load_pred_png (min-max, uint8 truncation)")


def _e(id, label, group, kind, **kw):
    return dict(id=id, label=label, group=group, kind=kind, **kw)


ENTRIES = [
    # Table 3 / Tables 5-6, row order of the manuscript
    _e("canny", "Canny (GM, σ = 1.4)", "method", "canny_gm", table="canny"),
    _e("sobel", "Sobel 3×3", "method", "sobel", table="sobel"),
    _e("pc", "Phase Congruency (λ_min 6)", "method", "pc", min_wavelength=6, table="pc"),
    _e("gwc", "GWC (k 7, λ 4)", "method", "gwc", table="gwc"),
    _e("gwi", "GWi (k 7, λ 4)", "method", "gwi", table="gwi"),
    _e("agwi", "A-GWi (Tabel 2)", "method", "agwi", preset="table2", table="agwi"),
    _e("canny_soft", "Canny sapuan histeresis (runner)", "method", "canny_soft", extra=True),
    _e("pc3", "Phase Congruency (λ_min 3, tertulis di Tabel 3)", "method", "pc", min_wavelength=3, extra=True),
    # Table 8, row order of the manuscript
    _e("A0_GWi_static", "GWi statis, λ 4", "ablation", "gwi", table="A0_GWi_static"),
    _e("A13_cdf", "ρ_L dinormalisasi rank (CDF)", "ablation", "agwi", preset="A13_cdf", table="A13_cdf"),
    _e("A9_rho_edgemap", "ρ_L sebagai peta tepi", "ablation", "rho", table="A9_rho_edgemap"),
    _e("A7_rho_shuffle", "ρ_L dipermutasi spasial", "ablation", "agwi", preset="A7_rho_shuffle", table="A7_rho_shuffle"),
    _e("A1_AGWi_full", "A-GWi penuh (acuan)", "ablation", "agwi", preset="table2", table="A1_AGWi_full"),
    _e("A12_static_fmin", "Kernel statis di f_min", "ablation", "agwi", preset="A12_static_fmin", table="A12_static_fmin"),
    _e("A8_rho_variance", "ρ_L dari varians lokal", "ablation", "agwi", preset="A8_rho_variance", table="A8_rho_variance"),
    # other variants of run_ablation.py (not in Table 8)
    *[_e(k, k.split("_", 1)[1].replace("_", " "), "ablation", "agwi", preset=k, extra=True)
      for k in presets.ABLATIONS if k not in ("A7_rho_shuffle", "A8_rho_variance", "A12_static_fmin", "A13_cdf")],
    # Table 4 grid
    *[_e(k, f"f_min {v['f_min']:.2f}, k_s {int(v['k_steepness'])}", "grid", "agwi", preset=k, table=k)
      for k, v in presets.GRID.items()],
]
BY_ID = {e["id"]: e for e in ENTRIES}
GROUPS = ("method", "ablation", "grid")


def entry(eid: str) -> dict:
    if eid not in BY_ID:
        raise ApiError("bad_param", f"unknown entry {eid!r}", "methods")
    return BY_ID[eid]


def ids(group: str | None = None) -> list[str]:
    return [e["id"] for e in ENTRIES if group is None or e["group"] == group]


def _he(e: dict) -> bool:
    return bool(presets.resolve({"preset": e["preset"]})["he"]) if e["kind"] == "agwi" else True


def preprocess(rgb: np.ndarray, he: bool):
    """methods_v2.preprocess on decoded RGB: (gray_f, gray_u8) as the runners receive them."""
    import cv2
    r, g, b = (rgb[:, :, i].astype(np.float64) for i in range(3))
    u8 = np.clip(0.299 * r + 0.587 * g + 0.114 * b, 0, 255).astype(np.uint8)
    if he:
        u8 = cv2.equalizeHist(u8)
    return u8.astype(np.float64) / 255.0, u8


def _ensure_phasepack():
    """methods_v2 imports phasepack once at import time. In the browser that import runs
    before scipy is loaded (scipy is loaded on the first evaluation request), so it fails
    and HAS_PHASEPACK stays False. Import it again now, as the module would have."""
    if not m.HAS_PHASEPACK:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from phasepack import phasecong
        m.phasecong, m.HAS_PHASEPACK = phasecong, True


def raw_map(rgb: np.ndarray, eid: str, cache: dict | None = None, reference: bool = False) -> np.ndarray:
    """The method's magnitude map before saving. reference=True runs methods_v2.run_agwi
    (Numba) for A-GWi; otherwise agwi.vec (bit-identical, also in Pyodide)."""
    e = entry(eid)
    he = _he(e)
    key = ("pre", he)
    if cache is not None and key in cache:
        gray_f, gray_u8 = cache[key]
    else:
        gray_f, gray_u8 = preprocess(rgb, he)
        if cache is not None:
            cache[key] = (gray_f, gray_u8)
    k = e["kind"]
    if k == "canny_gm":
        return m.run_canny_gm(gray_f)[0]
    if k == "canny_soft":
        return m.run_canny_soft(gray_u8)[0]
    if k == "sobel":
        return m.run_sobel(gray_f)[0]
    if k == "pc":
        _ensure_phasepack()
        with warnings.catch_warnings():               # phasepack: "pyfftw not found"
            warnings.simplefilter("ignore")
            return m.run_pc(gray_f, min_wavelength=e["min_wavelength"])[0]
    if k == "gwc":
        return m.run_gwc(gray_f)[0]
    if k == "gwi":
        return m.run_gwi(gray_f)[0]
    if k == "rho":
        return m.run_rho_as_edgemap(gray_f)[0]
    p = presets.resolve({"preset": e["preset"]})
    run = m.run_agwi if reference else vec.run_agwi
    return run(gray_f, presets.agwi_params(p), density_method=p["density"],
               rho_transform_mode=p["rho_transform"])[0]


def to_u8(mag: np.ndarray) -> np.ndarray:
    """run_experiment.save_magnitude_png (and run_ablation.save_png): min-max, truncation."""
    mn, mx = mag.min(), mag.max()
    norm = (mag - mn) / (mx - mn) if mx > mn else np.zeros_like(mag)
    return (norm * 255).astype(np.uint8)


def sha(u8: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(u8).tobytes()).hexdigest()


def config_key(eid: str) -> tuple:
    """Entries with the same configuration give the same map (A0 = GWi, A1 = A-GWi =
    grid f_min 0.05 / k_s 25, A5 k_s 5 = grid f_min 0.05 / k_s 5): computed once."""
    e = entry(eid)
    if e["kind"] == "agwi":
        return ("agwi",) + presets.stage_key(presets.resolve({"preset": e["preset"]}), 6)
    return (e["kind"], e.get("min_wavelength"))


def same_as(eid: str) -> str | None:
    k = config_key(eid)
    first = next(x["id"] for x in ENTRIES if config_key(x["id"]) == k)
    return None if first == eid else first


def edge_map(img: dict, eid: str, cache: dict | None = None, reference: bool = False) -> dict:
    key = ("map", reference, config_key(eid))
    if cache is not None and key in cache:
        return dict(cache[key], ms=0.0, cached=True)
    t0 = time.perf_counter()
    u8 = to_u8(raw_map(img["rgb"], eid, cache, reference))
    r = dict(u8=u8, v=u8.astype(np.float32) / 255.0, map_sha256=sha(u8),
             ms=(time.perf_counter() - t0) * 1000.0)
    if cache is not None:
        cache[key] = r
    return r


def thresholds() -> np.ndarray:
    return fe.thresholds(PROTOCOL["n_thresholds"])


def _max_dist(shape) -> float:
    h, w = shape
    return PROTOCOL["max_dist_frac"] * np.sqrt(h * h + w * w)


def counts(v: np.ndarray, gts, idx=None) -> np.ndarray:
    """(n, 4) counts (cntR, sumR, cntP, sumP) = evaluate_v2.evaluate_image at the 99
    thresholds (or the indices `idx` of them)."""
    thr = thresholds()
    cache, total = fe.gt_cache_of(gts)
    md = _max_dist(v.shape)
    sel = range(len(thr)) if idx is None else idx
    return np.array([fe.evaluate_threshold(v >= thr[i], cache, total, md) for i in sel], dtype=np.int64)


def counts_at(v: np.ndarray, gts, t: float):
    """Counts and TP/FP/FN maps at one threshold, drawn as in Stage 7."""
    from lga.evaluate_v2 import sk_thin
    h, w = v.shape
    md = _max_dist(v.shape)
    cache, total = fe.gt_cache_of(gts)
    T = sk_thin(v >= t)
    pts = np.argwhere(T)
    tp = np.zeros(len(pts), bool)
    hit = np.zeros((h, w), bool)
    gt_thin = np.zeros((h, w), bool)
    cnt_r = 0
    for gp, tree in cache:
        if len(gp):
            gt_thin[gp[:, 0], gp[:, 1]] = True
        pm, n, gm = fe.match_single_annotator(pts, gp, tree, md, return_gt=True)
        if len(gp):
            hit[gp[gm, 0], gp[gm, 1]] = True
        tp |= pm
        cnt_r += n
    tp_map = np.zeros((h, w), bool)
    fp_map = np.zeros((h, w), bool)
    if len(pts):
        tp_map[pts[tp, 0], pts[tp, 1]] = True
        fp_map[pts[~tp, 0], pts[~tp, 1]] = True
    return [cnt_r, total, int(tp.sum()), len(pts)], dict(tp=tp_map, fp=fp_map, fn=gt_thin & ~hit)


def summary(per_image: list) -> dict:
    """evaluate_v2.aggregate over the images given, plus the pooled PR curve."""
    from lga import evaluate_v2 as ev
    thr = thresholds()
    score, _, arr = ev.aggregate([np.asarray(c).tolist() for c in per_image], thr, "set", "x")
    P, R, F = ev._prf(arr.sum(axis=0))
    return dict(ods=score.ods_f, ods_t=score.ods_threshold, ods_p=score.ods_precision, ods_r=score.ods_recall,
                ois=score.ois_f, ap=score.ap, n_images=score.n_images,
                P=P.tolist(), R=R.tolist(), F=F.tolist())


def stored(name: str) -> dict | None:
    """Precomputed counts of a bundled sample (tools/precompute_compare.py)."""
    rel = images.samples().get(name, {}).get("compare")
    if not rel:
        return None
    return json.loads(images._find(rel).read_text(encoding="utf-8"))
