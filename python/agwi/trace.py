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
    return tr.as_dict()
