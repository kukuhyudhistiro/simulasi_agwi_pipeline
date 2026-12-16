"""Formula ID -> source location of the code that runs.

lga/ stays byte-identical to the reference commit, so it has no markers: its line ranges
come from inspect.getsourcelines at runtime. agwi files mark the blocks tied to a formula
with ``# [<ID>] begin`` / ``# [<ID>] end``.
Lines are 1-based and inclusive; files are relative to python/ (= public/py/).

IDs: F2.n = Eq. (n) of the A-GWi paper; D2.x = definitions in the text and Algorithm 1;
P2.x = protocol steps of Section 4.2 without an equation number.
"""
from __future__ import annotations

import importlib
import inspect
import pathlib
import re
from functools import lru_cache

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Reference functions per formula (module, function).
FORMULA_CODE = {
    "F2.1": [("lga.methods_v2", "preprocess")],
    "F2.2": [("lga.methods_v2", "preprocess")],
    "F2.3": [("lga.methods_v2", "estimate_density_sobel")],
    "F2.4": [("lga.methods_v2", "estimate_density_sobel")],
    "F2.5": [("lga.methods_v2", "estimate_density_sobel")],
    "F2.6": [("lga.methods_v2", "estimate_density_sobel"), ("lga.methods_v2", "transform_rho")],
    "D2.1": [("lga.methods_v2", "_agwi_svc"), ("lga.methods_v2", "compute_f0_sigma_maps")],
    "F2.7": [("lga.methods_v2", "_agwi_svc"), ("lga.methods_v2", "compute_f0_sigma_maps")],
    "F2.8": [("lga.methods_v2", "_agwi_svc")],
    "F2.9": [("lga.methods_v2", "_agwi_svc")],
    "D2.2": [("lga.methods_v2", "_agwi_svc")],
    "D2.3": [("lga.methods_v2", "_agwi_svc")],
    "F2.10": [("lga.methods_v2", "_agwi_svc")],
    "F2.11": [("lga.methods_v2", "_agwi_svc"), ("lga.methods_v2", "run_agwi")],
    "F2.12": [("lga.methods_v2", "_agwi_svc")],
    "F2.13": [("lga.methods_v2", "_agwi_svc")],
    "P2.1": [("lga.evaluate_v2", "load_pred_png")],
    "P2.2": [("lga.evaluate_v2", "evaluate_threshold"), ("lga.evaluate_v2", "evaluate_method_dataset")],
    "P2.3": [("lga.evaluate_v2", "match_single_annotator"), ("lga.evaluate_v2", "evaluate_image")],
    "F2.15": [("lga.evaluate_v2", "_prf")],
    "F2.16": [("lga.evaluate_v2", "_prf")],
    "F2.17": [("lga.evaluate_v2", "_prf")],
    "F2.18": [("lga.evaluate_v2", "aggregate")],
    "F2.19": [("lga.evaluate_v2", "aggregate"), ("lga.evaluate_v2", "interpolated_ap")],
}

_MARK = re.compile(r"#\s*\[(?P<id>[A-Z]\d\.\d+)\]\s*(?P<edge>begin|end)")


def _unwrap(obj):
    # Numba dispatchers keep the Python function in .py_func
    return getattr(obj, "py_func", obj)


@lru_cache(maxsize=None)
def _func_ref(module: str, name: str) -> dict:
    obj = _unwrap(getattr(importlib.import_module(module), name))
    lines, start = inspect.getsourcelines(obj)
    return dict(file=module.replace(".", "/") + ".py", function=name,
                lines=[start, start + len(lines) - 1], verbatim=module.startswith("lga."))


@lru_cache(maxsize=None)
def _markers(rel: str) -> dict:
    out, open_ = {}, {}
    for n, line in enumerate((ROOT / rel).read_text().splitlines(), 1):
        mk = _MARK.search(line)
        if mk:
            if mk["edge"] == "begin":
                open_[mk["id"]] = n
            elif mk["id"] in open_:
                out.setdefault(mk["id"], []).append([open_.pop(mk["id"]), n])
    return out


MARKED_FILES = ("agwi/stages.py", "agwi/vec.py", "agwi/trace.py", "agwi/api.py", "agwi/evalfast.py")


def refs(formula_ids) -> list:
    """Code references for the given formulas: reference functions first, then the
    marked agwi blocks. De-duplicated, in formula order."""
    out, seen = [], set()
    for fid in formula_ids:
        for mod, fn in FORMULA_CODE.get(fid, []):
            r = _func_ref(mod, fn)
            key = (r["file"], r["function"])
            if key not in seen:
                seen.add(key)
                out.append(dict(r, formulas=[fid]))
            else:
                next(o for o in out if (o["file"], o.get("function")) == key)["formulas"].append(fid)
        for rel in MARKED_FILES:
            for rng in _markers(rel).get(fid, []):
                out.append(dict(file=rel, marker=fid, lines=rng, verbatim=False, formulas=[fid]))
    return out
