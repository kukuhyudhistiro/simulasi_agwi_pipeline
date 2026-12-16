"""Precompute the comparison page for the bundled samples (native Python).

For every bundled sample with ground truth and every entry of agwi.compare.ENTRIES
(Tables 4, 5, 6, 8) this writes frontend/public/samples/compare/<name>.json:

    entries.<id>.counts      99 x (cntR, sumR, cntP, sumP), evaluate_v2.evaluate_image
                             (through agwi.evalfast, identical counts)
    entries.<id>.map_sha256  SHA-256 of the 8-bit map (save_magnitude_png)

A-GWi maps come from the original methods_v2.run_agwi with Numba, so the browser's
check "live map == native map" compares agwi.vec in Pyodide with the reference.
Entries with the same configuration (agwi.compare.same_as) are computed once.
It also adds `compare` to each sample of samples/manifest.json.

    python/.venv/bin/python python/tools/precompute_compare.py
    python/.venv/bin/python python/tools/precompute_compare.py --check   # exit 1 on any difference
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
OUT = HERE.parents[2] / "frontend" / "public" / "samples"


def _task(args):
    name, eid = args
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import warnings
    warnings.simplefilter("ignore")
    import cv2
    cv2.setNumThreads(1)
    from agwi import compare as C, images
    from lga import methods_v2 as m
    if not m.NUMBA_AVAILABLE:
        raise SystemExit("Numba is needed: the stored A-GWi maps must come from the reference loop")
    img = images.load({"sample": name})
    r = C.edge_map(img, eid, reference=True)
    c = C.counts(r["v"], img["gts"])
    return name, eid, dict(counts=c.tolist(), map_sha256=r["map_sha256"], map_ms=round(r["ms"], 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    a = ap.parse_args()
    import cv2
    import numpy as np
    import PIL
    import scipy
    import skimage
    from agwi import compare as C, images
    names = [n for n, s in images.samples().items() if s["gt"]]
    base = [e["id"] for e in C.ENTRIES if C.same_as(e["id"]) is None]
    tasks = [(n, eid) for n in names for eid in base]
    res = {n: {} for n in names}
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, (n, eid, out) in enumerate(ex.map(_task, tasks), 1):
            res[n][eid] = out
            print(f"[{i}/{len(tasks)}] {n} {eid}  {out['map_ms']:.0f} ms", flush=True)
    for n in names:
        for e in C.ENTRIES:
            src = C.same_as(e["id"])
            if src:
                res[n][e["id"]] = dict(res[n][src], same_as=src)
    vend = json.loads((HERE.parents[1] / "lga" / "VENDOR.json").read_text())
    runtime = dict(python=sys.version.split()[0], machine=platform.machine(), numpy=np.__version__,
                   opencv=cv2.__version__, scipy=scipy.__version__, skimage=skimage.__version__,
                   pillow=PIL.__version__, numba=__import__("numba").__version__)
    bad = 0
    for n in names:
        doc = dict(sample=n, reference=f"{vend['repo']}@{vend['commit'][:7]} scripts/methods_v2.py + evaluate_v2.py",
                   protocol=C.PROTOCOL, thresholds=C.thresholds().tolist(),
                   note="Counts (cntR, sumR, cntP, sumP) per threshold from evaluate_v2 on the 8-bit maps of "
                        "methods_v2 (A-GWi with Numba), native, tools/precompute_compare.py.",
                   runtime=runtime, entries={e["id"]: res[n][e["id"]] for e in C.ENTRIES})
        jp = OUT / "compare" / f"{n}.json"
        if a.check:
            old = json.loads(jp.read_text())["entries"]
            for eid, o in doc["entries"].items():
                s = old.get(eid, {})
                if s.get("counts") != o["counts"] or s.get("map_sha256") != o["map_sha256"]:
                    print(f"DIFF {n} {eid}")
                    bad += 1
            continue
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    if a.check:
        print("check:", "OK" if not bad else f"{bad} differences")
        sys.exit(1 if bad else 0)
    mp = OUT / "manifest.json"
    man = json.loads(mp.read_text())
    for n in names:
        man["samples"][n]["compare"] = f"compare/{n}.json"
    mp.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {len(names)} samples x {len(base)} maps ({len(C.ENTRIES)} entries)")


if __name__ == "__main__":
    main()
