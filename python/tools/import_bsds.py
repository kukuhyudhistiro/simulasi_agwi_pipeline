"""Import the BSDS500 images of Figure 8 of the A-GWi manuscript as bundled samples.

    python/.venv/bin/python python/tools/import_bsds.py /path/to/BSR            # extracted BSR_bsds500.tgz
    python/.venv/bin/python python/tools/import_bsds.py /path/to/BSR --check    # exit 1 if the bundle differs

Source: the official archive
https://www2.eecs.berkeley.edu/Research/Projects/CS/vision/grouping/BSR/BSR_bsds500.tgz
(SHA-256 97e49d31764f3912f0c4122707d53062ac9e783ba0f095e447a4d53c1a41af8e).

For every image id this writes into frontend/public/samples/bsds500/:
  <id>.png          the RGB pixels of the JPEG as methods_v2.preprocess reads it
                    (cv2.imread, OpenCV's libjpeg-turbo), checked equal to Pillow's
                    libjpeg-turbo decode, stored losslessly. The JPEG is not bundled:
                    Pillow in Pyodide decodes JPEG with IJG libjpeg 9, which gives other
                    pixels, so the browser would not compute on the manuscript's input.
  <id>_gt<k>.png    one binary boundary map per annotator k, as
                    evaluate_v2.load_gt_bsds_mat reads the .mat (Boundaries > 0)
and adds or updates the image in frontend/public/samples/manifest.json (keeping any
`compare` entry written by tools/precompute_compare.py).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image, features

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lga.evaluate_v2 import load_gt_bsds_mat  # noqa: E402

IDS = ["3063", "29030", "128035", "35049"]          # Figure 8 of the manuscript, BSDS500 test split
# Figure 10 names no image in the manuscript; scripts/generate_final_figures.py (PARAM_MAP_SAMPLES)
# uses 3063 and 29030 for it.
FIG10 = {"3063", "29030"}
SPLIT = "test"
ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "frontend" / "public" / "samples"
MANIFEST = SAMPLES / "manifest.json"


def default_pixel(gts) -> list[int]:
    """A boundary pixel marked by the most annotators, nearest to the image centre."""
    votes = np.sum(gts, axis=0)
    ys, xs = np.nonzero(votes == votes.max())
    h, w = votes.shape
    i = int(np.argmin((ys - h / 2) ** 2 + (xs - w / 2) ** 2))
    return [int(xs[i]), int(ys[i])]


def _png(a: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def build(bsr: pathlib.Path):
    files, entries = {}, {}
    base = bsr / "BSDS500" / "data"
    for i in IDS:
        jpg = base / "images" / SPLIT / f"{i}.jpg"
        rgb = cv2.cvtColor(cv2.imread(str(jpg)), cv2.COLOR_BGR2RGB)           # = preprocess's cv2.imread
        pil = np.array(Image.open(jpg).convert("RGB"))
        if not np.array_equal(rgb, pil):
            sys.exit(f"{i}: cv2.imread and Pillow decode differently; refusing to bundle")
        gts = load_gt_bsds_mat(base / "groundTruth" / SPLIT / f"{i}.mat")
        assert all(g.shape == rgb.shape[:2] for g in gts), i
        files[f"bsds500/{i}.png"] = _png(rgb)
        gt_names = []
        for k, g in enumerate(gts, 1):
            name = f"bsds500/{i}_gt{k}.png"
            files[name] = _png(g.astype(np.uint8) * 255)
            gt_names.append(name)
        entries[f"bsds500_{i}"] = dict(
            file=f"bsds500/{i}.png", gt=gt_names, group="bsds500", label=f"BSDS500 #{i}",
            default_pixel=default_pixel(gts),
            source=f"BSDS500 {SPLIT}/{i}.jpg (BSR_bsds500.tgz), decoded with cv2.imread (= Pillow, libjpeg-turbo)",
            sha256_jpeg=hashlib.sha256(jpg.read_bytes()).hexdigest(),
            sha256_rgb=hashlib.sha256(np.ascontiguousarray(rgb).tobytes()).hexdigest(),
            note={
                "id": f"BSDS500 test #{i}, citra Gambar 8 naskah A-GWi"
                      + (" (juga Gambar 10 menurut scripts/generate_final_figures.py; naskah tidak menyebut ID citra Gambar 10)" if i in FIG10 else "")
                      + ". Ukuran asli; GT dihitung per anotator seperti protokol §4.2.",
                "en": f"BSDS500 test #{i}, an image of Figure 8 of the A-GWi manuscript"
                      + (" (also Figure 10 according to scripts/generate_final_figures.py; the manuscript names no image for Figure 10)" if i in FIG10 else "")
                      + ". Original size; GT counted per annotator as in the Section 4.2 protocol.",
            },
        )
    return files, entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bsr", type=pathlib.Path, help="the extracted BSR/ folder")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not features.check_feature("libjpeg_turbo"):
        sys.exit("Pillow without libjpeg-turbo: the decoded pixels could differ from the manuscript runs")
    files, entries = build(a.bsr)
    man = json.loads(MANIFEST.read_text())
    samples = dict(man["samples"])
    for k, e in entries.items():
        old = samples.get(k, {})
        samples[k] = {**e, **({"compare": old["compare"]} if "compare" in old else {})}
    want = dict(man, samples=samples)
    if a.check:
        same = all((SAMPLES / p).is_file() and (SAMPLES / p).read_bytes() == b for p, b in files.items())
        same &= man == want
        print("bundle up to date" if same else "bundle differs; run without --check")
        sys.exit(0 if same else 1)
    for p, b in files.items():
        (SAMPLES / p).parent.mkdir(parents=True, exist_ok=True)
        old = (SAMPLES / p).read_bytes() if (SAMPLES / p).is_file() else None
        if old is not None and old != b:
            o = np.array(Image.open(io.BytesIO(old)))
            n = np.array(Image.open(io.BytesIO(b)))
            print(f"  {p}: bytes differ, pixels {'identical' if np.array_equal(o, n) else 'DIFFER'}")
        (SAMPLES / p).write_bytes(b)
    MANIFEST.write_text(json.dumps(want, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {len(files)} files ({sum(len(b) for b in files.values()) // 1024} KB)")
    for k, e in entries.items():
        print(f"  {k}: {len(e['gt'])} annotators, default pixel {e['default_pixel']}, rgb sha256 {e['sha256_rgb'][:12]}")


if __name__ == "__main__":
    main()
