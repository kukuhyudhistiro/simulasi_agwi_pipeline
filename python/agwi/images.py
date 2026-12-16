"""Image inputs of the API: bundled sample, encoded file, raw RGBA, or synthetic.

Encoded files (PNG/JPEG) are decoded with OpenCV (cv2.imdecode, IMREAD_COLOR), the
decoder that methods_v2.preprocess uses (cv2.imread), and kept as RGB. Uploads whose long side exceeds MAX_SIDE are reduced
for interactivity and flagged 'downscaled' (results then differ from the original
size; the UI says so). Bundled samples always run at their original size.
"""
from __future__ import annotations

import base64
import functools
import hashlib
import io
import json
import os
import pathlib

import numpy as np
import cv2
from PIL import Image

from . import synthetic
from .errors import ApiError

MAX_SIDE = 640

def sample_dirs():
    env = os.environ.get("AGWI_SAMPLES")
    here = pathlib.Path(__file__).resolve()
    dirs = [pathlib.Path(env)] if env else []
    dirs += [here.parents[2] / "frontend" / "public" / "samples", pathlib.Path("/samples")]
    return dirs


def _find(name):
    for d in sample_dirs():
        if (d / name).is_file():
            return d / name
    raise ApiError("not_found", f"sample file {name!r} not found in {[str(d) for d in sample_dirs()]}", "image.sample")


@functools.lru_cache(maxsize=None)
def samples() -> dict:
    """Bundled samples, from samples/manifest.json (shared with the worker and the UI):
    {name: {file, gt: [...], group, label, default_pixel, note: {id, en}}}."""
    return json.loads(_find("manifest.json").read_text(encoding="utf-8"))["samples"]


def _rgb_from_bytes(b: bytes) -> np.ndarray:
    bgr = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)   # = cv2.imread in preprocess
    if bgr is None:
        raise ApiError("bad_image", "cannot decode image", "image")
    return np.ascontiguousarray(bgr[:, :, ::-1])


def _gt_from_bytes(b: bytes) -> np.ndarray:
    return np.array(Image.open(io.BytesIO(b)).convert("L")) > 127


def _bytes(v) -> bytes:
    if isinstance(v, str):
        return base64.b64decode(v.split(",", 1)[1] if v.startswith("data:") else v)
    if hasattr(v, "to_py"):            # Pyodide JsProxy (Uint8Array)
        v = v.to_py()
    return bytes(v)


def _check_gt_shapes(rgb, gts):
    for g in gts:
        if g.shape != rgb.shape[:2]:
            raise ApiError("bad_image", f"GT shape {g.shape} differs from image {rgb.shape[:2]}", "image.gt")


def _downscale(rgb, gts):
    _check_gt_shapes(rgb, gts)      # before resizing: a GT of another size must not be stretched
    h, w = rgb.shape[:2]
    s = MAX_SIDE / max(h, w)
    if s >= 1:
        return rgb, gts, False
    size = (max(1, round(w * s)), max(1, round(h * s)))
    rgb = np.array(Image.fromarray(rgb).resize(size, Image.LANCZOS))
    gts = [np.array(Image.fromarray(g.astype(np.uint8) * 255).resize(size, Image.NEAREST)) > 127 for g in gts]
    return rgb, gts, True


def load(spec: dict) -> dict:
    """Return {key, rgb, gts, meta}."""
    if not isinstance(spec, dict) or not spec:
        raise ApiError("bad_param", "image is required", "image")
    meta, downscaled = {}, False
    if "sample" in spec:
        name = spec["sample"]
        if name not in samples():
            raise ApiError("bad_param", f"unknown sample {name!r}; have {list(samples())}", "image.sample")
        s = samples()[name]
        rgb = _rgb_from_bytes(_find(s["file"]).read_bytes())
        gts = [np.array(Image.open(_find(g)).convert("L")) > 127 for g in s["gt"]]
        meta = dict(source="sample", sample=name, note=s["note"], label=s.get("label", name), group=s.get("group"),
                    default_pixel=s.get("default_pixel"))
    elif "synthetic" in spec:
        rgb, gts, m = synthetic.make(spec["synthetic"] or {})
        meta = dict(source="synthetic", synthetic=m)
    elif "file_b64" in spec or "file_bytes" in spec:
        raw = _bytes(spec.get("file_b64", spec.get("file_bytes")))
        rgb = _rgb_from_bytes(raw)
        gts = [_gt_from_bytes(_bytes(g)) for g in spec.get("gt_files", [])]
        rgb, gts, downscaled = _downscale(rgb, gts)
        # JPEG pixels depend on the decoder build (native OpenCV wheels vs OpenCV in
        # Pyodide); the UI flags JPEG uploads in the browser.
        meta = dict(source="upload", name=spec.get("name"), jpeg=raw[:3] == b"\xff\xd8\xff")
    elif "rgba_b64" in spec or "rgba_bytes" in spec:
        h, w = int(spec["height"]), int(spec["width"])
        raw = np.frombuffer(_bytes(spec.get("rgba_b64", spec.get("rgba_bytes"))), np.uint8)
        if raw.size != h * w * 4:
            raise ApiError("bad_image", "rgba size does not match width * height * 4", "image")
        rgb = raw.reshape(h, w, 4)[:, :, :3].copy()
        gts = []
        rgb, gts, downscaled = _downscale(rgb, gts)
        meta = dict(source="rgba", name=spec.get("name"))
    else:
        raise ApiError("bad_param", "image needs one of sample, synthetic, file_b64, rgba_b64", "image")
    _check_gt_shapes(rgb, gts)
    h = hashlib.sha1(rgb.tobytes())
    h.update(str(rgb.shape).encode())
    for g in gts:
        h.update(np.packbits(g).tobytes())
    meta.update(height=int(rgb.shape[0]), width=int(rgb.shape[1]), n_gt=len(gts),
                downscaled=downscaled)
    return dict(key="sha1:" + h.hexdigest(), rgb=rgb, gts=gts, meta=meta)
