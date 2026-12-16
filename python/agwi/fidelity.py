"""Runtime fidelity checks.

agwi exposes the intermediate maps of each stage; these checks confirm that
they give exactly what the reference code computes end to end. Every check
returns {"check", "max_abs_diff", "pass"} and the UI shows it as a badge.
Exact equality (diff 0) is required unless `tol` is given.
"""
from __future__ import annotations

import numpy as np


def compare(check: str, ours, ref, tol: float = 0.0) -> dict:
    a, b = np.asarray(ours), np.asarray(ref)
    if a.shape != b.shape:
        return {"check": check, "max_abs_diff": None, "pass": False,
                "note": f"shape {a.shape} != {b.shape}"}
    if a.size == 0:
        return {"check": check, "max_abs_diff": 0.0, "pass": True}
    if a.dtype == bool or b.dtype == bool:
        d = float(np.count_nonzero(a != b))
    else:
        d = float(np.max(np.abs(a.astype(np.float64) - b.astype(np.float64))))
    return {"check": check, "max_abs_diff": d, "pass": bool(d <= tol)}


def equal(check: str, ours, ref) -> dict:
    ok = ours == ref
    out = {"check": check, "max_abs_diff": 0.0 if ok else None, "pass": bool(ok)}
    if not ok:
        out.update(ours=ours, ref=ref)
    return out


def all_passed(checks) -> bool:
    return all(c["pass"] for c in checks)
