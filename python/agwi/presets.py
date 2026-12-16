"""Parameters of the manuscript (Table 2), its ablation variants (Table 8) and the
parameter-verification grid (Table 4), resolved into one flat dict.

Field names follow ``lga.methods_v2.AGWiParams`` so that :func:`agwi_params` is a plain
copy. ``he``, ``density`` and ``rho_transform`` are the arguments of ``preprocess`` and
``run_agwi`` that the ablation runner (run_ablation.py) varies.
"""
from __future__ import annotations

from dataclasses import fields

from lga import methods_v2 as m

# Table 2 = AGWiParams() defaults of methods_v2.py @ed5ce90.
TABLE2 = {f.name: f.default for f in fields(m.AGWiParams)}
TABLE2.update(he=True, density="sobel", rho_transform="none")

# Section 4.2: 99 thresholds, tolerance 0.0075 x diagonal (evaluate_v2.py defaults).
PROTOCOL = dict(n_thresholds=99, max_dist_frac=0.0075, threshold=0.5)

# Variants of run_ablation.build_variants(); key = variant name of the reference runner.
# Only the fields that differ from Table 2 are listed.
_C = m.SIGMA_COEF["paper"]
ABLATIONS = {
    "A2_freq_only": dict(adapt_scale=False, sigma_static=2.24),
    "A3_scale_only": dict(adapt_freq=False, f_static=0.25),
    "A4_noHE": dict(he=False),
    "A5_ks_5": dict(k_steepness=5.0),
    "A5_ks_10": dict(k_steepness=10.0),
    "A5_ks_40": dict(k_steepness=40.0),
    "A6_ksize_5": dict(kernel_size=5),
    "A6_ksize_9": dict(kernel_size=9),
    "A7_rho_shuffle": dict(rho_transform="shuffle"),
    "A8_rho_variance": dict(density="variance"),
    "A10_octave": dict(sigma_relation="octave"),
    "A11_l2norm": dict(l2_normalize=True),
    # run_ablation.py writes sigma_static = 0.1873906 / f_min (c rounded to 7 digits).
    "A12_static_fmin": dict(adapt_freq=False, adapt_scale=False, f_static=TABLE2["f_min"],
                            sigma_static=0.1873906 / TABLE2["f_min"]),
    "A13_cdf": dict(rho_transform="cdf"),
    "A14_center_med": dict(rho_center=0.0906, k_steepness=8.0),
}
# Table 4 grid (BSDS500 validation split): f_min x k_s.
GRID = {f"G_fmin{fm:.2f}_ks{int(ks)}".replace(".", ""): dict(f_min=fm, k_steepness=ks)
        for fm in (0.03, 0.05, 0.08, 0.12) for ks in (5.0, 25.0)}

PRESETS = {"table2": {}, **{k: v for k, v in ABLATIONS.items()}, **GRID}

CHOICES = dict(
    sigma_relation=tuple(m.SIGMA_COEF),          # 'paper', 'octave'
    density=("sobel", "variance"),
    rho_transform=("none", "cdf", "shuffle"),
)
_NUM = dict(
    f_min=(float, 0.001, 0.5), f_max=(float, 0.001, 0.5), k_steepness=(float, 0.0, 200.0),
    rho_center=(float, 0.0, 1.0), n_orientations=(int, 1, 32), aspect=(float, 0.05, 4.0),
    kernel_size=(int, 3, 31), sobel_ksize=(int, 1, 7), density_blur=(int, 1, 31),
    f_static=(float, 0.001, 0.5), sigma_static=(float, 0.05, 50.0),
    threshold=(float, 0.0, 1.0),
)
_BOOL = ("he", "adapt_freq", "adapt_scale", "l2_normalize")


def resolve(params: dict | None) -> dict:
    """Preset + Table 2 + protocol defaults + user overrides -> validated flat dict.

    Adds ``preset`` and ``changed``: the fields that differ from Table 2 (the UI marks
    them with a badge: an ablation or a setting outside the manuscript).
    """
    from .errors import ApiError
    params = dict(params or {})
    name = params.pop("preset", "table2") or "table2"
    if name not in PRESETS:
        raise ApiError("bad_param", f"unknown preset {name!r}", "preset")
    p = {**TABLE2, **PROTOCOL, **PRESETS[name]}
    for key, val in params.items():
        if key not in p:
            raise ApiError("bad_param", f"unknown parameter {key!r}", key)
        if val is None:
            continue
        if key in _NUM:
            typ, lo, hi = _NUM[key]
            try:
                val = typ(val)
            except (TypeError, ValueError):
                raise ApiError("bad_param", f"{key} must be a number", key) from None
            if not lo <= val <= hi:
                raise ApiError("bad_param", f"{key} must be in [{lo}, {hi}]", key)
        elif key in CHOICES:
            if val not in CHOICES[key]:
                raise ApiError("bad_param", f"{key} must be one of {CHOICES[key]}", key)
        elif key in _BOOL:
            val = bool(val)
        p[key] = val
    for k in ("kernel_size", "sobel_ksize", "density_blur"):
        if p[k] % 2 == 0:
            raise ApiError("bad_param", f"{k} must be odd", k)
    if p["f_min"] > p["f_max"]:
        raise ApiError("bad_param", "f_min must not exceed f_max", "f_min")
    p["preset"] = name
    p["changed"] = [k for k in TABLE2 if p[k] != TABLE2[k]]
    return p


def agwi_params(p: dict) -> m.AGWiParams:
    """The reference parameter object for a resolved dict."""
    return m.AGWiParams(**{f.name: p[f.name] for f in fields(m.AGWiParams)})


# Parameters each stage depends on (cache keys of api.py).
_S1 = ("he",)
_S2 = _S1 + ("sobel_ksize", "density_blur", "density", "rho_transform")
_S3 = _S2 + ("f_min", "f_max", "k_steepness", "rho_center", "aspect", "sigma_relation",
             "adapt_freq", "adapt_scale", "f_static", "sigma_static")
_S5 = _S3 + ("n_orientations", "kernel_size", "l2_normalize")
STAGE_KEYS = {1: _S1, 2: _S2, 3: _S3, 4: _S5, 5: _S5, 6: _S5,
              7: _S5 + ("n_thresholds", "max_dist_frac", "threshold")}


def stage_key(p: dict, stage: int) -> tuple:
    return tuple(p[f] for f in STAGE_KEYS[stage])
