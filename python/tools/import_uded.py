"""Import the UDED images of Figure 9 of the A-GWi manuscript as bundled samples.

    python/.venv/bin/python python/tools/import_uded.py /path/to/UDED          # folder with imgs/ and gt/
    python/.venv/bin/python python/tools/import_uded.py /path/to/UDED --check

Source: https://github.com/xavysp/UDED (commit 392e215, MIT licence for the repository;
"released for research and academic purpose"; each image comes from another dataset,
whose owners the UDED authors credit). The PNG files are copied byte for byte into
frontend/public/samples/uded/ (PNG decodes identically in every runtime), GT as
evaluate_v2.load_gt_png reads it (one annotator, gray > 127). Adds or updates the
entries of frontend/public/samples/manifest.json, keeping any `compare` entry.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lga.evaluate_v2 import load_gt_png  # noqa: E402

COMMIT = "392e215f9cfffc0da6fcf102bfb048ee4dd71f96"
# Figure 9 of the manuscript; origin read from the UDED file names
IDS = {
    "04-0896x4": ("DIV2K", "DIV2K"),
    "05-WIREFRAME-2": ("Wireframe", "Wireframe"),
    "28-img_043_SRF_2_HR": ("Urban100 (SelfExSR)", "Urban100 (SelfExSR)"),
}
ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "frontend" / "public" / "samples"
MANIFEST = SAMPLES / "manifest.json"


def default_pixel(gt) -> list[int]:
    ys, xs = np.nonzero(gt)
    h, w = gt.shape
    i = int(np.argmin((ys - h / 2) ** 2 + (xs - w / 2) ** 2))
    return [int(xs[i]), int(ys[i])]


def build(src: pathlib.Path):
    files, entries = {}, {}
    for n, (origin, origin_en) in IDS.items():
        img_b = (src / "imgs" / f"{n}.png").read_bytes()
        gt_b = (src / "gt" / f"{n}.png").read_bytes()
        rgb = cv2.cvtColor(cv2.imread(str(src / "imgs" / f"{n}.png")), cv2.COLOR_BGR2RGB)
        assert np.array_equal(rgb, np.array(Image.open(src / "imgs" / f"{n}.png").convert("RGB"))), n
        gt = load_gt_png(src / "gt" / f"{n}.png")[0]
        assert gt.shape == rgb.shape[:2], n
        files[f"uded/{n}.png"] = img_b
        files[f"uded/{n}_gt.png"] = gt_b
        key = "uded_" + n.split("-", 1)[0]
        entries[key] = dict(
            file=f"uded/{n}.png", gt=[f"uded/{n}_gt.png"], group="uded", label=f"UDED {n}",
            default_pixel=default_pixel(gt),
            source=f"xavysp/UDED@{COMMIT[:7]} imgs/{n}.png, gt/{n}.png (copied unchanged)",
            sha256_png=hashlib.sha256(img_b).hexdigest(),
            note={
                "id": f"UDED {n} (asal: {origin}), citra Gambar 9 naskah A-GWi; 1 anotator. Dari "
                      "github.com/xavysp/UDED (MIT; untuk riset dan akademik), Soria dkk., ICCVW 2023.",
                "en": f"UDED {n} (origin: {origin_en}), an image of Figure 9 of the A-GWi manuscript; one "
                      "annotator. From github.com/xavysp/UDED (MIT; for research and academic use), Soria et al., ICCVW 2023.",
            },
        )
    return files, entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("uded", type=pathlib.Path)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files, entries = build(a.uded)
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
        (SAMPLES / p).write_bytes(b)
    MANIFEST.write_text(json.dumps(want, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {len(files)} files ({sum(len(b) for b in files.values()) // 1024} KB)")
    for k, e in entries.items():
        print(f"  {k}: default pixel {e['default_pixel']}")


if __name__ == "__main__":
    main()
