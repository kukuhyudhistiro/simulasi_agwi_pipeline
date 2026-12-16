"""One function per pipeline stage (Figure 2 and Algorithm 1 of the A-GWi paper).

Every number comes from the vendored reference script ``lga.methods_v2``. Where the
reference computes a stage inside one function (``preprocess`` reads a file and returns
only the final arrays; ``_agwi_svc`` runs Stages 3-6 in one loop), the same operations are
repeated here step by step so that the intermediate maps can be shown, and a fidelity
check confirms that the step-by-step result equals the reference result exactly.

Blocks tied to a formula carry ``# [<ID>] begin/end`` markers (see codemap.py).
Each function returns a dict:
    arrays    maps for display (encoded by codec.py)
    tables    small JSON tables
    stats     scalars
    fidelity  list of checks (fidelity.py)
    keep      values kept in the cache for later stages and the trace (not sent)
"""
from __future__ import annotations

import os
import tempfile

import cv2
import numpy as np

from lga import methods_v2 as m

from .fidelity import compare, equal


def _reference_preprocess(rgb: np.ndarray, use_he: bool):
    """``methods_v2.preprocess`` itself. It takes a file path (cv2.imread), so the RGB
    pixels are written to a lossless PNG first; reading it back gives the same pixels."""
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        cv2.imwrite(path, np.ascontiguousarray(rgb[:, :, ::-1]))   # RGB -> BGR for imwrite
        return m.preprocess(path, use_he=use_he)
    finally:
        os.remove(path)


# ----------------------------------------------------------------------------- Stage 1
def s1_preprocess(rgb: np.ndarray, p: dict) -> dict:
    """F2.1-F2.2: BT.601 grayscale (float64, then truncated to uint8), cv2.equalizeHist, /255."""
    he_on = bool(p["he"])
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    # [F2.1] begin
    gray = (0.299 * r.astype(np.float64) +
            0.587 * g.astype(np.float64) +
            0.114 * b.astype(np.float64))                    # Eq. (1)
    gray_u8 = np.clip(gray, 0, 255).astype(np.uint8)         # truncated, not rounded
    # [F2.1] end
    # [F2.2] begin
    he_u8 = cv2.equalizeHist(gray_u8) if he_on else None     # HistEq (OpenCV)
    src = he_u8 if he_on else gray_u8
    I = src.astype(np.float64) / 255.0                       # Eq. (2)
    # [F2.2] end
    ref_I, ref_u8 = _reference_preprocess(rgb, he_on)
    hist_gray = np.bincount(gray_u8.ravel(), minlength=256)
    hist_out = np.bincount(src.ravel(), minlength=256)
    lut = np.full(256, -1, np.int64)                         # gray level -> equalized level
    lut[gray_u8.ravel()] = src.ravel()
    checks = [compare("I_norm == methods_v2.preprocess(...)[0]", I, ref_I),
              compare("uint8 image == methods_v2.preprocess(...)[1]", src, ref_u8)]
    if he_on:
        checks.append(equal("HistEq is a point LUT of I_gray (cv2.equalizeHist)",
                            bool(np.array_equal(lut[gray_u8], src)), True))
    return dict(
        arrays=dict(gray_u8=gray_u8, he_u8=he_u8, I_norm=I),
        tables=dict(hist_gray=hist_gray.tolist(), hist_out=hist_out.tolist(),
                    cdf_gray=(np.cumsum(hist_gray) / gray_u8.size).tolist(), lut=lut.tolist()),
        stats=dict(height=int(I.shape[0]), width=int(I.shape[1]), he=he_on,
                   I_min=float(I.min()), I_max=float(I.max()), I_mean=float(I.mean())),
        fidelity=checks,
        keep=dict(gray=gray, gray_u8=gray_u8, he_u8=he_u8, I=I),
    )
