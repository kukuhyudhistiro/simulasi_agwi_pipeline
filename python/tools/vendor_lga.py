"""Copy the A-GWi reference scripts verbatim into python/lga/.

Source: github.com/kukuhyudhistiro/localgradientactivity-, folder scripts/, at a pinned
commit. The files are NOT edited. VENDOR.json records the commit and the SHA-256 of every
file, and tests/test_vendor.py fails if a vendored file no longer matches its hash.

Usage (from python/):
    python tools/vendor_lga.py                       # default commit
    python tools/vendor_lga.py --commit <sha>
    python tools/vendor_lga.py --from-dir /path/to/localgradientactivity-/scripts
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import urllib.request

REPO = "kukuhyudhistiro/localgradientactivity-"
COMMIT = "ed5ce905ba0398dad9f81cbb61151b22e9d53c60"   # 17 Aug 2026, code behind JESA 59(9)
# methods_v2.py: preprocessing, rho_L, A-GWi, baselines, ablation switches.
# evaluate_v2.py: Berkeley protocol of Section 4.2 (Eqs. 15-19).
FILES = ["methods_v2.py", "evaluate_v2.py"]

DEST = pathlib.Path(__file__).resolve().parents[1] / "lga"


def fetch(commit: str, name: str) -> bytes:
    url = f"https://raw.githubusercontent.com/{REPO}/{commit}/scripts/{name}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", default=COMMIT)
    ap.add_argument("--from-dir", type=pathlib.Path, default=None,
                    help="read from a local clone instead of GitHub (commit is still recorded)")
    a = ap.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    meta = {"repo": REPO, "path": "scripts", "commit": a.commit,
            "license": "MIT (c) 2026 Kukuh Yudhistiro",
            "files": {}}
    for name in FILES:
        data = (a.from_dir / name).read_bytes() if a.from_dir else fetch(a.commit, name)
        (DEST / name).write_bytes(data)
        meta["files"][name] = hashlib.sha256(data).hexdigest()
        print(f"  {name:16s} {meta['files'][name][:16]}…")
    (DEST / "VENDOR.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"vendored {len(FILES)} files from {REPO}@{a.commit[:7]} into {DEST}")


if __name__ == "__main__":
    main()
