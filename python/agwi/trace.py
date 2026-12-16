"""Per-pixel trace logger; output format: docs/trace_example.json.

Each step is one evaluation of a formula at the selected pixel:
    {"formula", "expr", "inputs", "output", "stage", "algo_line", "note", "code", ...}
"""
from __future__ import annotations


class TraceLogger:
    def __init__(self, pixel, stage, params):
        self.out = {"pixel": [int(pixel[0]), int(pixel[1])], "stage": stage,
                    "params": params, "steps": [], "decision": None}

    def step(self, formula, expr, inputs, output, *, stage=None, algo_line=None,
             note=None, code=None, **extra):
        s = dict(formula=formula, expr=expr, inputs=inputs, output=output)
        for k, v in (("stage", stage), ("algo_line", algo_line), ("note", note), ("code", code)):
            if v is not None:
                s[k] = v
        s.update(extra)
        self.out["steps"].append(s)
        return s

    def decide(self, kept: bool, reason: dict):
        self.out["decision"] = {"kept": bool(kept), "reason": reason}

    def as_dict(self):
        return self.out


STAGE_NAMES = {1: "preprocess", 2: "activity", 3: "adaptive", 4: "kernel",
               5: "response", 6: "max_pooling", 7: "final"}
TRACE_PARAMS = ("preset", "he", "sobel_ksize", "density_blur", "f_min", "f_max", "k_steepness",
                "rho_center", "aspect", "sigma_relation", "n_orientations", "kernel_size")


# ----------------------------------------------------------------------------- builder
def build(ctx: dict, pixel, upto: int, p: dict) -> dict:
    """Trace of one pixel through Stages 1..upto, from the cached stage results.

    ctx keys used: rgb, s1, ... (stage ``keep`` dicts). Values are the float64 maps.
    """
    from .codec import r6

    x, y = int(pixel[0]), int(pixel[1])
    tr = TraceLogger((x, y), STAGE_NAMES[upto], {k: p[k] for k in TRACE_PARAMS})
    rgb = ctx["rgb"]
    H, W = rgb.shape[:2]
    if not (0 <= x < W and 0 <= y < H):
        from .errors import ApiError
        raise ApiError("bad_param", f"pixel ({x}, {y}) outside the image {W}x{H}", "pixel")
    s1 = ctx["s1"]
    # [F2.1] begin
    R_, G_, B_ = (int(c) for c in rgb[y, x])
    tr.step("F2.1", "I_gray = 0.299 R + 0.587 G + 0.114 B", {"R": R_, "G": G_, "B": B_},
            r6(s1["gray"][y, x]), stage=1, algo_line=1)
    tr.step("F2.1", "uint8(clip(I_gray, 0, 255))", {"I_gray": r6(s1["gray"][y, x])},
            int(s1["gray_u8"][y, x]), stage=1, algo_line=1,
            note={"id": "dipotong ke uint8 (floor), bukan dibulatkan", "en": "truncated to uint8 (floor), not rounded"})
    # [F2.1] end
    # [F2.2] begin
    if s1["he_u8"] is not None:
        tr.step("F2.2", "HistEq(I_gray)", {"I_gray": int(s1["gray_u8"][y, x])}, int(s1["he_u8"][y, x]),
                stage=1, algo_line=1, note={"id": "cv2.equalizeHist", "en": "cv2.equalizeHist"})
    src = s1["he_u8"] if s1["he_u8"] is not None else s1["gray_u8"]
    tr.step("F2.2", f"I_norm = {'HistEq(I_gray)' if s1['he_u8'] is not None else 'I_gray'} / 255",
            {"value": int(src[y, x])}, r6(s1["I"][y, x]), stage=1, algo_line=1,
            note=None if s1["he_u8"] is not None else {"id": "tanpa HE (ablasi A4)", "en": "without HE (ablation A4)"})
    # [F2.2] end
    if upto >= 2:
        _trace_s2(tr, ctx["s2"], x, y, p, r6)
    if upto >= 3:
        _trace_s3(tr, ctx["s2"]["rho"], ctx["s3"], x, y, p, r6)
    return tr.as_dict()


def _trace_s2(tr, s2, x, y, p, r6):
    """Stage 2 at (x, y). Values are read from the maps the stage computed (whole-image
    operations: Sobel/blur cannot be evaluated from one pixel alone)."""
    if s2["gx"] is not None:
        tr.step("F2.3", f"G_x = Sobel(I_norm, dx=1, ksize={p['sobel_ksize']})", {}, r6(s2["gx"][y, x]),
                stage=2, algo_line=2)
        tr.step("F2.4", f"G_y = Sobel(I_norm, dy=1, ksize={p['sobel_ksize']})", {}, r6(s2["gy"][y, x]),
                stage=2, algo_line=2)
        tr.step("F2.5", "E_grad = sqrt(G_x^2 + G_y^2)",
                {"G_x": r6(s2["gx"][y, x]), "G_y": r6(s2["gy"][y, x])}, r6(s2["energy"][y, x]),
                stage=2, algo_line=2)
    else:
        tr.step("F2.5", "E = var_5x5(I_norm)", {}, r6(s2["energy"][y, x]), stage=2, algo_line=2,
                note={"id": "ablasi A8: variansi lokal, bukan gradien", "en": "ablation A8: local variance, not gradient"})
    e = s2["energy"]
    tr.step("F2.6", "minmax(E_grad) = (E_grad - min) / (max - min)",
            {"E_grad": r6(e[y, x]), "min": r6(e.min()), "max": r6(e.max())}, r6(s2["energy_n"][y, x]),
            stage=2, algo_line=2)
    tr.step("F2.6", f"rho_L = GaussianBlur(minmax(E_grad), {p['density_blur']}x{p['density_blur']})",
            {"minmax(E_grad)": r6(s2["energy_n"][y, x])}, r6(s2["rho_raw"][y, x]), stage=2, algo_line=2,
            note={"id": "rata-rata berbobot tetangga 5x5, sigma = 1.1", "en": "weighted mean of the 5x5 neighbours, sigma = 1.1"})
    if p["rho_transform"] != "none":
        tr.step("F2.6", f"rho_L <- transform_rho(rho_L, '{p['rho_transform']}')",
                {"rho_L": r6(s2["rho_raw"][y, x])}, r6(s2["rho"][y, x]), stage=2, algo_line=2,
                note={"id": "ablasi: " + ("A13 rank/CDF" if p["rho_transform"] == "cdf" else "A7 permutasi acak"),
                      "en": "ablation: " + ("A13 rank/CDF" if p["rho_transform"] == "cdf" else "A7 random permutation")})


def _trace_s3(tr, rho, s3, x, y, p, r6):
    ks, rc, fmin, fmax = p["k_steepness"], p["rho_center"], p["f_min"], p["f_max"]
    r = float(rho[y, x])
    z = ks * (r - rc)
    tr.step("D2.1", "z = k_s (rho_L - rho_c)", {"k_s": ks, "rho_L": r6(r), "rho_c": rc}, r6(z),
            stage=3, algo_line=4)
    tr.step("D2.1", "S = 1 / (1 + exp(-z))", {"z": r6(z)}, float(s3["S"][y, x]), stage=3, algo_line=4,
            note={"id": "S < 0.01 berarti f0 hampir sama dengan f_min", "en": "S < 0.01 means f0 is almost f_min"}
            if s3["S"][y, x] < 0.01 else None)
    tr.step("F2.7", "f0 = f_min + (f_max - f_min) S" if p["adapt_freq"] else "f0 = f_static",
            {"f_min": fmin, "f_max": fmax, "S": float(s3["S"][y, x])} if p["adapt_freq"] else {"f_static": p["f_static"]},
            r6(s3["f0"][y, x]), stage=3, algo_line=4,
            note=None if p["adapt_freq"] else {"id": "ablasi: frekuensi tetap", "en": "ablation: fixed frequency"})
    tr.step("F2.8", "sigma_x = c / f0" if p["adapt_scale"] else "sigma_x = sigma_static",
            {"c": r6(s3["c"]), "f0": r6(fmin + (fmax - fmin) * s3["S"][y, x])} if p["adapt_scale"]
            else {"sigma_static": p["sigma_static"]},
            r6(s3["sigma_x"][y, x]), stage=3, algo_line=5,
            note=None if p["adapt_scale"] else {"id": "ablasi: skala tetap", "en": "ablation: fixed scale"})
    tr.step("F2.9", "sigma_y = sigma_x / gamma", {"sigma_x": r6(s3["sigma_x"][y, x]), "gamma": p["aspect"]},
            r6(s3["sigma_y"][y, x]), stage=3, algo_line=6)
