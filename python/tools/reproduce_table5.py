"""Reproduce Table 5 (BSDS500 test, 200 images) with the reference code path.

    python/.venv/bin/python python/tools/reproduce_table5.py /path/to/BSR [--entries canny pc ...]

Per image: methods_v2.preprocess(<jpg>) (cv2.imread, as run_experiment.py), the entry's
map from agwi.compare.raw_map with reference=True (methods_v2, A-GWi with Numba), saved
as run_experiment.save_magnitude_png does, counts at the 99 thresholds with
agwi.evalfast (identical to evaluate_v2.evaluate_image), GT from
evaluate_v2.load_gt_bsds_mat. Then evaluate_v2.aggregate over the 200 images.

Writes docs/data/table5_reproduction.json and prints ODS/OIS/AP next to the
manuscript's values. Used to settle which Canny and which PC minimum wavelength produce
the published numbers (decisions D2, T6 and T7 of docs/00_RENCANA_KERJA.md).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
OUT = HERE.parents[2] / "docs" / "data" / "table5_reproduction.json"

PAPER = {"canny": (0.533, 0.562, 0.493), "sobel": (0.464, 0.503, 0.406), "pc": (0.524, 0.542, 0.417),
         "gwc": (0.397, 0.465, 0.277), "gwi": (0.417, 0.471, 0.320), "agwi": (0.534, 0.566, 0.485)}
DEFAULT = ["canny", "canny_soft", "sobel", "pc", "pc3", "gwc", "gwi", "agwi"]


def _task(args):
    jpg, mat, eids = args
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import warnings
    warnings.simplefilter("ignore")
    import cv2
    cv2.setNumThreads(1)
    import numpy as np
    from agwi import compare as C
    from lga import evaluate_v2 as ev
    from lga import methods_v2 as m
    gray_f, gray_u8 = m.preprocess(Path(jpg))
    gts = ev.load_gt_bsds_mat(mat)
    rgb = cv2.cvtColor(cv2.imread(str(jpg)), cv2.COLOR_BGR2RGB)
    pre = C.preprocess(rgb, True)
    same_pre = bool(np.array_equal(pre[0], gray_f) and np.array_equal(pre[1], gray_u8))
    out = {}
    cache = {("pre", True): (gray_f, gray_u8)}
    for eid in eids:
        u8 = C.to_u8(C.raw_map(rgb, eid, cache, reference=True))
        out[eid] = C.counts(u8.astype(np.float32) / 255.0, gts).tolist()
    return Path(jpg).stem, out, same_pre


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bsr", type=Path)
    ap.add_argument("--entries", nargs="+", default=DEFAULT)
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--max-images", type=int)
    a = ap.parse_args()
    import numpy as np
    from agwi import compare as C
    from lga import evaluate_v2 as ev
    base = a.bsr / "BSDS500" / "data"
    jpgs = sorted((base / "images" / "test").glob("*.jpg"))[: a.max_images]
    tasks = [(str(j), str(base / "groundTruth" / "test" / f"{j.stem}.mat"), a.entries) for j in jpgs]
    t0 = time.perf_counter()
    per = {e: {} for e in a.entries}
    bad_pre = []
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, (stem, out, same) in enumerate(ex.map(_task, tasks), 1):
            for e, c in out.items():
                per[e][stem] = c
            if not same:
                bad_pre.append(stem)
            if i % 20 == 0 or i == len(tasks):
                print(f"  {i}/{len(tasks)}  {time.perf_counter() - t0:.0f} s", flush=True)
    thr = C.thresholds()
    res = {}
    print(f"\n{'entry':12s} {'ODS':>7s} {'OIS':>7s} {'AP':>7s}   paper ODS/OIS/AP")
    for e in a.entries:
        stems = sorted(per[e])
        sc, _, _ = ev.aggregate([per[e][s] for s in stems], thr, "BSDS500", e)
        res[e] = dict(ods=sc.ods_f, ods_t=sc.ods_threshold, ois=sc.ois_f, ap=sc.ap, n_images=sc.n_images)
        p = PAPER.get(e)
        print(f"{e:12s} {sc.ods_f:7.4f} {sc.ois_f:7.4f} {sc.ap:7.4f}   {p if p else ''}")
    print("preprocess from decoded RGB != methods_v2.preprocess(path):", bad_pre or "none")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dict(
        note="Table 5 reproduced with the reference code path (tools/reproduce_table5.py). "
             "Counts per image are not stored; only the aggregate.",
        n_images=len(jpgs), entries=res, paper=PAPER,
        archive_sha256="97e49d31764f3912f0c4122707d53062ac9e783ba0f095e447a4d53c1a41af8e",
        preprocess_mismatch=bad_pre, seconds=round(time.perf_counter() - t0)), indent=1) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
