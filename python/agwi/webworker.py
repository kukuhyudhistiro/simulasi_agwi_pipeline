"""Glue for the browser worker (frontend/src/engine/worker.js).

handle(op, payload_json) -> plain dict {"ok", "result" | "error"} that Pyodide's
toJs converts without proxies: numpy scalars become Python numbers, tuples become
lists, array data are bytes (-> Uint8Array, transferred without copy).
"""
from __future__ import annotations

import json
import traceback

import numpy as np

from .api import dispatch
from .errors import ApiError


def plain(o):
    if isinstance(o, dict):
        return {str(k): plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [plain(v) for v in o]
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, float) and o != o:      # NaN -> None (JSON-safe for the HTTP twin)
        return None
    return o


def handle(op: str, payload_json: str) -> dict:
    try:
        payload = json.loads(payload_json) if payload_json else {}
        return {"ok": True, "result": plain(dispatch(op, payload, transport="raw"))}
    except ApiError as e:
        return {"ok": False, "error": e.as_dict()["error"]}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": {"code": "internal", "message": f"{type(e).__name__}: {e}",
                                       "traceback": traceback.format_exc()}}
