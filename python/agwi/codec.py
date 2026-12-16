"""Array encoding for responses (docs/03_API_CONTRACT.md).

Maps are sent raw, never as PNG, so the frontend colormaps, zoom and trace use the
same numbers. Float maps go out as float32 (display); the trace reads the float64
values in Python. transport='raw' (Pyodide worker: bytes -> transferable
ArrayBuffer), 'b64' (HTTP JSON), 'none' (tests: numpy arrays kept).
"""
from __future__ import annotations

import base64

import numpy as np

_OUT = {np.dtype(np.float64): np.float32, np.dtype(np.float32): np.float32,
        np.dtype(np.int32): np.int32, np.dtype(np.int64): np.int32,
        np.dtype(np.uint8): np.uint8, np.dtype(bool): np.uint8}


def encode(a: np.ndarray, transport: str = "b64") -> dict | np.ndarray:
    a = np.asarray(a)
    if transport == "none":
        return a
    a = np.ascontiguousarray(a.astype(_OUT.get(a.dtype, np.float32), copy=False))
    buf = a.astype(a.dtype.newbyteorder("<"), copy=False).tobytes()
    data = base64.b64encode(buf).decode("ascii") if transport == "b64" else buf
    return {"dtype": a.dtype.name, "shape": list(a.shape), "data": data}


def encode_all(arrays: dict, transport: str) -> dict:
    return {k: encode(v, transport) for k, v in arrays.items() if v is not None}


def decode(obj: dict) -> np.ndarray:
    raw = obj["data"]
    if isinstance(raw, str):
        raw = base64.b64decode(raw)
    return np.frombuffer(raw, dtype=np.dtype(obj["dtype"]).newbyteorder("<")).reshape(obj["shape"])


def r6(v) -> float:
    """Rounded float for traces and tables (6 decimals, as docs/trace_example.json)."""
    return round(float(v), 6)
