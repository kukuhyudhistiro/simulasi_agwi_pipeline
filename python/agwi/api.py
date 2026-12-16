"""Single entry point for both transports (Pyodide worker and FastAPI).

    dispatch(op, payload, transport="b64") -> result dict   (docs/03_API_CONTRACT.md)

transport: "raw" (worker: array data as bytes), "b64" (HTTP JSON), "none" (tests: numpy
arrays). Stage ops compute any missing upstream stage and cache results by (image key,
stage, parameters the stage depends on), so moving through the stages does not recompute
the per-pixel convolution.
"""
from __future__ import annotations

import json
import pathlib
import platform
import sys
import time
from collections import OrderedDict

import numpy as np

from . import __version__, codemap, images, presets, stages, synthetic
from . import trace as trace_mod
from .codec import encode, encode_all
from .errors import ApiError

# Figure 2: six method stages, plus the Section 4.2 protocol (7).
STAGE_OF = {"preprocess": 1, "activity": 2, "adaptive": 3, "kernel": 4,
            "response": 5, "max_pooling": 6, "final": 7}
OPS = ("meta", "load_image", *STAGE_OF, "trace_pixel", "kernel_at")
IMPLEMENTED = {1, 2, 3, 4, 5, 6, 7}          # grows with Langkah 3-5 of docs/00_RENCANA_KERJA.md

FORMULAS = {1: ["F2.1", "F2.2"],
            2: ["F2.3", "F2.4", "F2.5", "F2.6"],
            3: ["D2.1", "F2.7", "F2.8", "F2.9"],
            4: ["D2.2", "D2.3", "F2.10"],
            5: ["F2.11"],
            6: ["F2.12", "F2.13", "F2.14"],
            7: ["P2.1", "P2.2", "P2.3", "F2.15", "F2.16", "F2.17", "F2.18", "F2.19"]}
# Algorithm 1 line numbers of the paper (1-16).
ALGO_LINES = {1: [1], 2: [2], 3: [3, 4, 5, 6], 4: [7, 8, 9], 5: [10],
              6: [11, 12, 13, 14, 15, 16], 7: []}

_VENDOR = json.loads((pathlib.Path(__file__).resolve().parents[1] / "lga" / "VENDOR.json").read_text())

_IMAGES: OrderedDict = OrderedDict()
_CACHE: OrderedDict = OrderedDict()
MAX_IMAGES, MAX_CACHE = 6, 32
_CURVES: OrderedDict = OrderedDict()   # (image key, Stage 7 params without t) -> 99-threshold counts
MAX_CURVES = 16


def _lru_put(store, key, value, limit):
    store[key] = value
    store.move_to_end(key)
    while len(store) > limit:
        store.popitem(last=False)


def clear_cache():
    _IMAGES.clear()
    _CACHE.clear()
    _CURVES.clear()


# ----------------------------------------------------------------------------- inputs
def _image(spec) -> dict:
    if isinstance(spec, dict) and set(spec) == {"image_key"}:
        img = _IMAGES.get(spec["image_key"])
        if img is None:
            raise ApiError("unknown_image_key", "image_key not in cache; send the image again", "image.image_key")
        _IMAGES.move_to_end(spec["image_key"])
        return img
    img = images.load(spec)
    _lru_put(_IMAGES, img["key"], img, MAX_IMAGES)
    return img


def _options(payload) -> dict:
    o = dict(payload.get("options") or {})
    o.setdefault("fidelity", "full")
    if o["fidelity"] not in ("full", "light"):
        raise ApiError("bad_param", "options.fidelity must be 'full' or 'light'", "options.fidelity")
    o.setdefault("include_trace", False)
    o.setdefault("curve", False)
    if o["curve"] not in (False, True, "cached"):
        raise ApiError("bad_param", "options.curve must be false, true or 'cached'", "options.curve")
    part = o.get("curve_part")
    if part is not None and not (isinstance(part, (list, tuple)) and len(part) == 2 and 0 <= part[0] <= part[1]):
        raise ApiError("bad_param", "options.curve_part must be [start, stop) threshold indices", "options.curve_part")
    return o


# ----------------------------------------------------------------------------- stage runner
def _run(img: dict, p: dict, n: int, o: dict) -> dict:
    """Result of stage n, cached by (image, stage, parameters the stage depends on)."""
    if n not in IMPLEMENTED:
        raise ApiError("not_implemented", f"stage {n} is not implemented yet", "op")
    key = (img["key"], n, presets.stage_key(p, n))
    hit = _CACHE.get(key)
    if hit is not None:
        _CACHE.move_to_end(key)
        return hit
    t0 = time.perf_counter()
    if n == 1:
        res = stages.s1_preprocess(img["rgb"], p)
    elif n == 2:
        res = stages.s2_activity(_run(img, p, 1, o)["keep"]["I"], p)
    elif n == 3:
        res = stages.s3_adaptive(_run(img, p, 2, o)["keep"]["rho"], p)
    elif n == 4:
        res = stages.s4_kernel(_run(img, p, 2, o)["keep"]["rho"], _run(img, p, 3, o)["keep"], p)
    elif n == 5:
        res = stages.s5_response(_run(img, p, 1, o)["keep"]["I"], _run(img, p, 2, o)["keep"]["rho"], p)
    elif n == 6:
        s5 = _run(img, p, 5, o)["keep"]
        res = stages.s6_pool(s5["R"], s5["args"], p)
    elif n == 7:
        s6 = _run(img, p, 6, o)["keep"]
        res = stages.s7_protocol(s6["E"], s6["E_norm"], img["gts"], p)
    else:  # pragma: no cover
        raise ValueError(n)
    res["compute_ms"] = (time.perf_counter() - t0) * 1000.0
    _lru_put(_CACHE, key, res, MAX_CACHE)
    return res


# ----------------------------------------------------------------------------- Stage 7 PR curve
# The 99-threshold curve takes ~6 s natively (agwi.evalfast; ~16 s with the reference
# matcher) and longer in Pyodide, and the browser runs one request at a time. So the page
# asks for it in parts (options.curve_part) at low priority between the requests that draw
# the stages, and the parts are assembled here.
def _curve(img, p, pred, o) -> tuple[dict, dict]:
    from lga import evaluate_v2 as ev
    from . import evalfast as fe
    thr = fe.thresholds(int(p["n_thresholds"]))
    key = (img["key"], tuple(p[f] for f in presets.STAGE_KEYS[7] if f != "threshold"))
    e = _CURVES.get(key)
    if e is None:
        cache, total = fe.gt_cache_of(img["gts"])
        e = dict(counts=np.full((len(thr), 4), -1, np.int64), cache=cache, total=total)
        _lru_put(_CURVES, key, e, MAX_CURVES)
    else:
        _CURVES.move_to_end(key)
    c = e["counts"]
    want = range(len(thr)) if o["curve"] is True else range(*o["curve_part"]) if o.get("curve_part") else ()
    h, w = pred.shape
    md = float(p["max_dist_frac"]) * np.sqrt(h * h + w * w)
    for i in want:
        if i < len(thr) and c[i, 0] < 0:
            # [P2.2] begin
            c[i] = fe.evaluate_threshold(pred >= thr[i], e["cache"], e["total"], md)
            # [P2.2] end
    missing = int((c[:, 0] < 0).sum())
    stats = dict(curve_missing=missing, n_thresholds=len(thr))
    if missing:
        return {}, stats
    # [F2.18] begin
    # [F2.19] begin
    score, _, _ = ev.aggregate([c.tolist()], thr, img["meta"].get("sample") or "image", "A-GWi")
    # [F2.19] end
    # [F2.18] end
    Pc, Rc, Fc = ev._prf(c.astype(np.float64))
    stats.update(best_t=score.ods_threshold, best_F=score.ods_f, best_P=score.ods_precision,
                 best_R=score.ods_recall, ois_f=score.ois_f, ap=score.ap)
    return dict(curve=dict(t=thr.tolist(), P=Pc.tolist(), R=Rc.tolist(), F=Fc.tolist(), counts=c.tolist())), stats


def _ctx(img, p, upto, o) -> dict:
    ctx = {"rgb": img["rgb"]}
    for n in range(1, upto + 1):
        ctx[f"s{n}"] = _run(img, p, n, o)["keep"]
    return ctx


def _provenance(img) -> dict:
    return {"reference": f"{_VENDOR['repo']}@{_VENDOR['commit'][:7]} {_VENDOR['path']}",
            "commit": _VENDOR["commit"],
            "simplified": bool(img["meta"].get("downscaled")),
            "simplified_reason": "downscaled for visualization" if img["meta"].get("downscaled") else None}


def _pixel(o):
    px = o.get("pixel")
    if px is None:
        raise ApiError("bad_param", "options.pixel [x, y] is required", "options.pixel")
    return px


# ----------------------------------------------------------------------------- ops
def _meta() -> dict:
    import cv2
    import PIL
    return dict(
        version=__version__, reference=_VENDOR,
        table2=presets.TABLE2, protocol=presets.PROTOCOL,
        presets={k: v for k, v in presets.PRESETS.items()},
        choices={k: list(v) for k, v in presets.CHOICES.items()},
        samples={k: dict(note=v["note"], has_gt=bool(v["gt"]), n_gt=len(v["gt"]), label=v.get("label", k),
                         group=v.get("group"), default_pixel=v.get("default_pixel"))
                 for k, v in images.samples().items()},
        synthetic_kinds=list(synthetic.KINDS),
        stages=[dict(n=n, op=op, formula_ids=FORMULAS[n], algorithm_lines=ALGO_LINES[n],
                     implemented=n in IMPLEMENTED)
                for op, n in STAGE_OF.items()],
        runtime=dict(python=sys.version.split()[0], platform=sys.platform, machine=platform.machine(),
                     numpy=np.__version__, opencv=cv2.__version__, pillow=PIL.__version__),
    )


def dispatch(op: str, payload: dict | None = None, transport: str = "b64") -> dict:
    if op not in OPS:
        raise ApiError("unknown_op", f"unknown op {op!r}", "op")
    if transport not in ("raw", "b64", "none"):
        raise ApiError("bad_param", "transport must be raw, b64 or none", "transport")
    payload = payload or {}
    if op == "meta":
        return _meta()
    t0 = time.perf_counter()
    img = _image(payload.get("image"))
    if op == "load_image":
        arrays = {"rgb": img["rgb"]}
        arrays.update({f"gt{i}": g for i, g in enumerate(img["gts"])})
        return dict(op=op, image_key=img["key"], image=img["meta"],
                    arrays=encode_all(arrays, transport), provenance=_provenance(img))
    p = presets.resolve(payload.get("params"))
    o = _options(payload)
    if op == "kernel_at":
        x, y = (int(v) for v in _pixel(o))
        H, W = img["rgb"].shape[:2]
        if not (0 <= x < W and 0 <= y < H):
            raise ApiError("bad_param", f"pixel ({x}, {y}) outside the image {W}x{H}", "options.pixel")
        res = stages.kernel_at(_run(img, p, 1, o)["keep"]["I"], _run(img, p, 3, o)["keep"],
                               _run(img, p, 5, o)["keep"]["R"], p, (x, y))
        return dict(op=op, image_key=img["key"], params_resolved=p, arrays=encode_all(res["arrays"], transport),
                    tables=res["tables"], stats=res["stats"], fidelity=res["fidelity"],
                    code=codemap.refs(["F2.10", "F2.11"]), provenance=_provenance(img),
                    timing_ms={"total": (time.perf_counter() - t0) * 1000.0})
    if op == "trace_pixel":
        upto = min(int(o.get("stage", 1)), max(IMPLEMENTED))
        if not 1 <= upto <= 7:
            raise ApiError("bad_param", "options.stage must be 1..7", "options.stage")
        tr = trace_mod.build(_ctx(img, p, upto, o), _pixel(o), upto, p)
        return dict(op=op, stage=upto, image_key=img["key"], params_resolved=p,
                    trace=tr, provenance=_provenance(img),
                    timing_ms={"total": (time.perf_counter() - t0) * 1000.0})
    n = STAGE_OF[op]
    res = _run(img, p, n, o)
    trace = None
    if o["include_trace"]:
        trace = trace_mod.build(_ctx(img, p, n, o), _pixel(o), n, p)
    wanted = o.get("arrays")
    arrays = {k: v for k, v in res["arrays"].items() if wanted is None or k in wanted}
    tables, stats = dict(res["tables"]), dict(res["stats"])
    if n == 7 and img["gts"] and (o["curve"] or o.get("curve_part")):
        ct, cs = _curve(img, p, res["keep"]["pred"], o)
        tables.update(ct)
        stats.update(cs)
    return dict(
        op=op, stage=n, image_key=img["key"], image=img["meta"],
        formula_ids=FORMULAS[n], algorithm_lines=ALGO_LINES[n],
        params_resolved=p,
        arrays=encode_all(arrays, transport),
        tables=tables, stats=stats, fidelity=res["fidelity"],
        code=codemap.refs(FORMULAS[n]),
        provenance=_provenance(img), trace=trace,
        timing_ms={"compute": res.get("compute_ms"), "total": (time.perf_counter() - t0) * 1000.0},
    )


__all__ = ["dispatch", "OPS", "STAGE_OF", "ApiError", "clear_cache", "encode"]
