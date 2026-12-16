"""The vendored reference scripts must be byte-identical to the pinned commit."""
import hashlib
import json
import pathlib

LGA = pathlib.Path(__file__).resolve().parents[1] / "lga"


def test_vendored_files_match_hashes():
    meta = json.loads((LGA / "VENDOR.json").read_text())
    assert meta["commit"].startswith("ed5ce90")
    for name, digest in meta["files"].items():
        assert hashlib.sha256((LGA / name).read_bytes()).hexdigest() == digest, name
