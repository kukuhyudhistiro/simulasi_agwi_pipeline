"""Synthetic inputs that exercise the claims of the revision, each with its GT.

step      ideal step with edge normal `angle_deg` (scripts/02_mechanism.py and
          28_kernel_orientations.py: anti-aliased half-plane, edge through the
          centre + 0.5 px; Fig. 3 uses normals 0, 22.5, 45, 67.5 deg)
bar       bright band of width `width` px: two parallel edges `width` px apart
          (promotor point 5: parallel edges 2-5 px apart)
ridge     Gaussian ridge exp(-s^2 / (2 sigma_r^2)) (Section 3.7: sigma_r 0.5, 1, 2)
disc      disc of radius `radius` (all edge orientations)
noise     optional additive Gaussian noise (std in [0, 1] units, fixed seed)
Images are rendered with 8x8 supersampling, scaled to 8 bit and replicated to RGB.
GT: boundary pixels of the shape mask (step, bar, disc) or the ridge centre line.

grain     synthetic maize-grain tray, 480x360: touching elliptical grains with a
          dark crease along every contact line, an illumination ramp and sensor
          noise. Same generator as `synthetic_tray` of ptbm_v2.py (PTBM proposal
          code, 21 Oct) and its port in kukuhyudhistiro/simulasi_gwi_odps_agwi
          (app.py): same RNG sequence, so the same seed gives the same image.
          GT: grain silhouettes + contact lines ("all") or contact lines only.
          As in the reference, "all" marks the right/bottom pixel of each label
          change and "contact" the left/top one (1 px apart; matching tolerance
          0.0075 x diagonal = 4.5 px).

texture   dense versus homogeneous (A-GWi, Section 3: high local gradient activity should
          raise f0 towards f_max): the left half is a fine sine grating (period
          `period` px, full contrast) whose orientation changes per 32 px block (seeded),
          the right half a flat background with one disc. Built so that rho_L is high on
          the left and near 0 on the right. GT: the boundary of the textured half and the
          disc boundary (the grating itself has no GT: it is texture, not a boundary).
"""
from __future__ import annotations

import numpy as np

from .errors import ApiError

KINDS = ("step", "bar", "ridge", "disc", "grain", "texture")


def _coords(size, ss):
    g = (np.arange(size * ss) + 0.5) / ss - 0.5
    return np.meshgrid(g, g)


def _boundary(mask):
    """Pixels of `mask` (the bright side) with a 4-neighbour outside it. Both pixels
    of every horizontal and vertical transition are marked before keeping the bright
    one, so the boundary is found whichever side of the transition is bright."""
    b = np.zeros_like(mask)
    dx = mask[:, :-1] != mask[:, 1:]
    dy = mask[:-1, :] != mask[1:, :]
    b[:, :-1] |= dx
    b[:, 1:] |= dx
    b[:-1, :] |= dy
    b[1:, :] |= dy
    return b & mask        # the pixel on the bright side of each transition


def grain_tray(H=360, W=480, n_target=110, seed=1, shadow=0.35):
    """ptbm_v2.synthetic_tray. Returns (uint8 image, contact mask, labels, number of grains).

    Ellipses are evaluated on a 39x39 crop around each centre (as the simulasi_gwi_odps_agwi
    port does); the full-image evaluation of the original gives the same result because the
    semi-axes are at most 17 px.
    """
    import cv2

    rng = np.random.default_rng(seed)
    lab = np.zeros((H, W), np.int32)
    img = np.full((H, W), 0.12)
    k, tries = 0, 0
    while k < n_target and tries < 20000:
        tries += 1
        cy, cx = rng.uniform(30, H - 30), rng.uniform(30, W - 30)
        a, b, t = rng.uniform(13, 17), rng.uniform(10, 13), rng.uniform(0, np.pi)
        y0, y1 = max(int(cy) - 19, 0), min(int(cy) + 20, H)
        x0, x1 = max(int(cx) - 19, 0), min(int(cx) + 20, W)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        u = ((xx - cx) * np.cos(t) + (yy - cy) * np.sin(t)) / a
        v = (-(xx - cx) * np.sin(t) + (yy - cy) * np.cos(t)) / b
        m = (u ** 2 + v ** 2) <= 1
        sub = lab[y0:y1, x0:x1]
        ov = (sub[m] > 0).mean()
        if ov > 0.30 or (ov == 0 and rng.random() < 0.6):    # keep grains touching
            continue
        k += 1
        new = m & (sub == 0)
        sub[new] = k
        shade = np.clip(1 - 0.45 * (u ** 2 + v ** 2), 0, 1)   # rounded grain shading
        img[y0:y1, x0:x1][new] = (0.55 + 0.3 * rng.random()) * shade[new] + 0.15
    contact = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        p, q = lab[:H - dy, :W - dx], lab[dy:, dx:]
        contact[:H - dy, :W - dx] |= (p != q) & (p > 0) & (q > 0)
    crease = cv2.GaussianBlur(contact.astype(np.float64), (0, 0), 1.2)
    img = img * (1 - shadow * crease / crease.max())              # dark crease between grains
    xx = np.mgrid[0:H, 0:W][1]
    img = img * (0.75 + 0.5 * xx / W)                              # illumination ramp
    img = np.clip(img + 0.015 * rng.standard_normal((H, W)), 0, 1)
    return (img * 255).astype(np.uint8), contact, lab, k


def _label_boundaries(lab):
    b = np.zeros(lab.shape, bool)
    b[:, 1:] |= lab[:, 1:] != lab[:, :-1]
    b[1:, :] |= lab[1:, :] != lab[:-1, :]
    return b


def _make_grain(spec):
    n = int(spec.get("n", 110))
    if not 10 <= n <= 200:
        raise ApiError("bad_param", "synthetic.n must be in [10, 200]", "synthetic.n")
    shadow = float(spec.get("shadow", 0.35))
    if not 0 <= shadow <= 0.9:
        raise ApiError("bad_param", "synthetic.shadow must be in [0, 0.9]", "synthetic.shadow")
    gt_mode = spec.get("gt", "all")
    if gt_mode not in ("all", "contact"):
        raise ApiError("bad_param", "synthetic.gt must be 'all' or 'contact'", "synthetic.gt")
    seed = int(spec.get("seed", 1))
    g8, contact, lab, k = grain_tray(360, 480, n, seed, shadow)
    gt = contact if gt_mode == "contact" else _label_boundaries(lab)
    # Default trace pixel: the contact-line pixel nearest to the image centre, where
    # ODPS has to keep the crease between two touching grains.
    ys, xs = np.nonzero(contact)
    i = int(np.argmin((ys - 180) ** 2 + (xs - 240) ** 2)) if ys.size else None
    meta = dict(kind="grain", seed=seed, n_target=n, n=int(k), shadow=shadow, gt=gt_mode,
                contact_px=int(contact.sum()),
                default_pixel=[int(xs[i]), int(ys[i])] if i is not None else [240, 180])
    return np.repeat(g8[:, :, None], 3, axis=2), [gt], meta


def _make_texture(spec):
    size = int(spec.get("size", 256))
    if not 64 <= size <= 512:
        raise ApiError("bad_param", "synthetic.size must be in [64, 512] for texture", "synthetic.size")
    period = float(spec.get("period", 4.0))
    seed = int(spec.get("seed", 0))
    ss = 4
    X, Y = _coords(size, ss)
    rng = np.random.default_rng(seed)
    nb = (size + 31) // 32
    phi = rng.uniform(0, np.pi, (nb, nb))
    bx = np.clip((X + 0.5).astype(int) // 32, 0, nb - 1)
    by = np.clip((Y + 0.5).astype(int) // 32, 0, nb - 1)
    ph = phi[by, bx]
    grating = 0.5 + 0.4 * np.sin(2 * np.pi * (X * np.cos(ph) + Y * np.sin(ph)) / period)
    half = size / 2
    left = X < half - 0.5
    cx, cy, r = 0.75 * size, 0.5 * size, size / 8
    disc = (X - cx) ** 2 + (Y - cy) ** 2 <= r * r
    v = np.where(left, grating, np.where(disc, 0.7, 0.3))
    img = v.reshape(size, ss, size, ss).mean(axis=(1, 3))
    xs, ys = np.meshgrid(np.arange(size), np.arange(size))
    gt = np.zeros((size, size), bool)
    gt[:, int(half) - 1] = True                                  # last textured column
    gt |= _boundary((xs - cx) ** 2 + (ys - cy) ** 2 <= r * r)
    u8 = np.clip(np.round(img * 255.0), 0, 255).astype(np.uint8)
    meta = dict(kind="texture", size=size, period=period, seed=seed,
                default_pixel=[int(size * 0.25), int(size * 0.5)])
    return np.repeat(u8[:, :, None], 3, axis=2), [gt], meta


def make(spec: dict):
    kind = spec.get("kind", "step")
    if kind not in KINDS:
        raise ApiError("bad_param", f"synthetic.kind must be one of {KINDS}", "synthetic.kind")
    if kind == "grain":
        return _make_grain(spec)
    if kind == "texture":
        return _make_texture(spec)
    size = int(spec.get("size", 128))
    if not 32 <= size <= 512:
        raise ApiError("bad_param", "synthetic.size must be in [32, 512]", "synthetic.size")
    lo, hi = float(spec.get("lo", 0.25)), float(spec.get("hi", 0.75))
    a = np.deg2rad(float(spec.get("angle_deg", 22.5)))
    c = size // 2
    ss = 8
    X, Y = _coords(size, ss)
    s = (X - c - 0.5) * np.cos(a) + (Y - c - 0.5) * np.sin(a)     # signed distance along the normal
    xs, ys = np.meshgrid(np.arange(size), np.arange(size))
    sc = (xs - c - 0.5) * np.cos(a) + (ys - c - 0.5) * np.sin(a)  # same at pixel centres
    if kind == "step":
        hi_mask = s > 0
        gt = _boundary(sc > 0)
    elif kind == "bar":
        w = float(spec.get("width", 3.0))
        hi_mask = (s > -w / 2) & (s <= w / 2)
        gt = _boundary((sc > -w / 2) & (sc <= w / 2))
    elif kind == "disc":
        r = float(spec.get("radius", size / 4))
        hi_mask = (X - c) ** 2 + (Y - c) ** 2 <= r * r
        gt = _boundary((xs - c) ** 2 + (ys - c) ** 2 <= r * r)
    if kind == "ridge":
        sr = float(spec.get("sigma_r", 1.0))
        v = lo + (hi - lo) * np.exp(-s ** 2 / (2 * sr * sr))
        img = v.reshape(size, ss, size, ss).mean(axis=(1, 3))
        gt = np.abs(sc) <= 0.5
    else:
        img = np.where(hi_mask, hi, lo).reshape(size, ss, size, ss).mean(axis=(1, 3))
    noise = float(spec.get("noise", 0.0))
    if noise > 0:
        img = img + np.random.default_rng(int(spec.get("seed", 0))).normal(0, noise, img.shape)
    u8 = np.clip(np.round(img * 255.0), 0, 255).astype(np.uint8)
    rgb = np.repeat(u8[:, :, None], 3, axis=2)
    meta = dict(kind=kind, size=size, angle_deg=float(np.rad2deg(a)), lo=lo, hi=hi, noise=noise,
                **{k: spec[k] for k in ("width", "radius", "sigma_r") if k in spec})
    return rgb, [gt.astype(bool)], meta
