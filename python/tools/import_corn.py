"""Import a few maize images (the downstream application of the A-GWi manuscript, Section 6)
as bundled samples without ground truth.

    python/.venv/bin/python python/tools/import_corn.py "/path/to/corn_dataset"
    python/.venv/bin/python python/tools/import_corn.py "/path/to/corn_dataset" --check

Source: the author's corn_dataset (UV and NONUV illumination, 100 images each); used with
the author's permission (decision D4). Each image is decoded as methods_v2.preprocess
reads it (cv2.imread, colour: the alpha channel of RGBA files is dropped) and stored as
an RGB PNG in frontend/public/samples/corn/.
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
from PIL import Image

PICK = {"UV": ["UV (1)", "UV (2)"], "NONUV": ["NONUV (1)", "NONUV (2)"]}
ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "frontend" / "public" / "samples"
MANIFEST = SAMPLES / "manifest.json"


def build(src: pathlib.Path):
    files, entries = {}, {}
    for d, names in PICK.items():
        for n in names:
            p = src / d / f"{n}.png"
            rgb = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
            buf = io.BytesIO()
            Image.fromarray(rgb).save(buf, format="PNG", optimize=True)
            slug = n.lower().replace(" (", "_").replace(")", "")
            files[f"corn/{slug}.png"] = buf.getvalue()
            h, w = rgb.shape[:2]
            uv = d == "UV"
            entries[f"corn_{slug}"] = dict(
                file=f"corn/{slug}.png", gt=[], group="corn", label=f"Jagung {n}",
                default_pixel=[w // 2, h // 2],
                source=f"corn_dataset/{d}/{n}.png (author's data), decoded with cv2.imread",
                sha256_source=hashlib.sha256(p.read_bytes()).hexdigest(),
                note={
                    "id": f"Jagung pipil {'di bawah sinar UV' if uv else 'cahaya biasa (non-UV)'}, data penulis: "
                          "aplikasi hilir yang disebut naskah (§6: penghitungan butir dan skrining aflatoksin pada "
                          "jagung pipil), belum dievaluasi di naskah (§5.8). Tanpa GT, jadi Stage 7 dan kurva PR "
                          "tidak tersedia.",
                    "en": f"Shelled maize {'under UV light' if uv else 'under normal (non-UV) light'}, the author's "
                          "data: the downstream application named in the manuscript (Section 6: kernel counting and "
                          "aflatoxin screening in shelled corn), not evaluated there (Section 5.8). No GT, so Stage 7 "
                          "and PR curves are not available.",
                },
            )
    return files, entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corn", type=pathlib.Path)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files, entries = build(a.corn)
    man = json.loads(MANIFEST.read_text())
    want = dict(man, samples={**man["samples"], **entries})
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


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
