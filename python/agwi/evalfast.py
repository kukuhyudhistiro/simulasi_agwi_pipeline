"""Faster, count-identical form of ``lga.evaluate_v2.match_single_annotator``.

Why: the reference builds the candidate list with a Python loop and one
``np.linalg.norm`` call per (prediction, GT) pair. At low thresholds an image has
10^5-10^6 pairs, so the 99-threshold curve of one image takes ~16 s natively and much
longer in Pyodide. Here the same pairs are built in the same order (KDTree.query_ball_point
on all points, which returns sorted index lists, flattened prediction by prediction), the
same distances are computed vectorized (sqrt(dx^2 + dy^2) of integer offsets is exactly
what np.linalg.norm gives for a 2-vector), and ``np.argsort`` is called on the identical
cost array, so the greedy order, including ties, is the same. The greedy loop itself is
unchanged. tests/test_evalfast.py checks the counts at every threshold against the
reference; Stage 7 also checks them at the selected threshold at runtime.
"""
from __future__ import annotations

import numpy as np


def match_single_annotator(pred_pts, gt_pts, tree_gt, max_dist_px, return_gt=False):
    n_pred, n_gt = len(pred_pts), len(gt_pts)
    pred_matched = np.zeros(n_pred, dtype=bool)
    gt_matched = np.zeros(n_gt, dtype=bool)
    if n_pred == 0 or n_gt == 0 or tree_gt is None:
        return (pred_matched, 0, gt_matched) if return_gt else (pred_matched, 0)
    # [P2.3] begin
    candidates = tree_gt.query_ball_point(pred_pts, r=max_dist_px)
    lens = np.fromiter((len(c) for c in candidates), dtype=np.intp, count=n_pred)   # intp: int32 in wasm32
    if lens.sum() == 0:
        return (pred_matched, 0, gt_matched) if return_gt else (pred_matched, 0)
    pred_idx = np.repeat(np.arange(n_pred), lens)
    gt_idx = np.fromiter((g for c in candidates for g in c), dtype=np.intp, count=int(lens.sum()))
    d = (pred_pts[pred_idx] - gt_pts[gt_idx]).astype(np.float64)
    cost = np.sqrt(d[:, 0] * d[:, 0] + d[:, 1] * d[:, 1])
    order = np.argsort(cost)
    pi, gi = pred_idx[order].tolist(), gt_idx[order].tolist()
    pm, gm = pred_matched, gt_matched
    for p, g in zip(pi, gi):
        if not pm[p] and not gm[g]:
            pm[p] = True
            gm[g] = True
    n = int(gm.sum())
    # [P2.3] end
    return (pm, n, gm) if return_gt else (pm, n)


def evaluate_threshold(pred_bool, gt_cache, total_gt, max_dist_px):
    """``evaluate_v2.evaluate_threshold`` with the fast matcher (same return tuple)."""
    from lga.evaluate_v2 import sk_thin
    pred_thin = sk_thin(pred_bool)
    pred_pts = np.argwhere(pred_thin)
    n_pred = len(pred_pts)
    if n_pred == 0:
        return 0, total_gt, 0, 0
    pred_matched_any = np.zeros(n_pred, dtype=bool)
    total_gt_matched = 0
    for gt_pts, tree_gt in gt_cache:
        pm, n_gt_matched = match_single_annotator(pred_pts, gt_pts, tree_gt, max_dist_px)
        pred_matched_any |= pm
        total_gt_matched += n_gt_matched
    return int(total_gt_matched), total_gt, int(pred_matched_any.sum()), n_pred


def gt_cache_of(gts):
    """(gt_pts, KDTree) per annotator and the total, as in ``evaluate_v2.evaluate_image``."""
    from lga.evaluate_v2 import KDTree, sk_thin
    cache, total = [], 0
    for gt in gts:
        pts = np.argwhere(sk_thin(gt))
        cache.append((pts, KDTree(pts) if len(pts) > 0 else None))
        total += len(pts)
    return cache, total


def thresholds(n: int) -> np.ndarray:
    """``evaluate_v2.evaluate_method_dataset``: np.linspace(1/(n+1), 1 - 1/(n+1), n)."""
    return np.linspace(1.0 / (n + 1), 1.0 - 1.0 / (n + 1), n)
