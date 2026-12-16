"""Comparison page (agwi.compare, compare_* ops) against the reference and the stored
native precomputation."""
import numpy as np
import pytest

from agwi import api, compare as C, images, presets
from lga import evaluate_v2 as ev
from lga import methods_v2 as m


def _stored_samples():
    return [n for n, s in images.samples().items() if s.get("compare")]


def test_entries_cover_tables():
    tables = {e.get("table") for e in C.ENTRIES}
    assert {"canny", "sobel", "pc", "gwc", "gwi", "agwi"} <= tables                   # Table 5
    assert {"A0_GWi_static", "A13_cdf", "A9_rho_edgemap", "A7_rho_shuffle", "A1_AGWi_full",
            "A12_static_fmin", "A8_rho_variance"} <= tables                            # Table 8
    assert set(presets.GRID) <= tables                                                 # Table 4
    assert C.same_as("A1_AGWi_full") == "agwi" and C.same_as("A0_GWi_static") == "gwi"


def test_protocol_map_is_save_magnitude_png():
    """to_u8 = run_experiment.save_magnitude_png (truncation, not rounding)."""
    mag = np.array([[0.0, 1.0], [0.4999, 2.0]])
    assert C.to_u8(mag).tolist() == [[0, 127], [63, 255]]


@pytest.mark.skipif(not m.NUMBA_AVAILABLE, reason="needs Numba for the reference A-GWi loop")
def test_agwi_entries_vec_equals_numba():
    img = images.load({"sample": "bsds500_29030"})
    cache = {}
    for e in C.ENTRIES:
        if e["kind"] == "agwi" and C.same_as(e["id"]) is None:
            assert C.edge_map(img, e["id"], cache)["map_sha256"] == \
                C.edge_map(img, e["id"], cache, reference=True)["map_sha256"], e["id"]


@pytest.mark.parametrize("name", _stored_samples()[:2])
def test_live_maps_match_stored(name):
    api.clear_cache()
    ids = ["canny", "sobel", "pc", "gwc", "gwi", "agwi", "A9_rho_edgemap", "A12_static_fmin"]
    r = api.dispatch("compare_maps", {"image": {"sample": name}, "methods": ids}, transport="none")
    assert len(r["fidelity"]) == len(ids)
    assert all(c["pass"] for c in r["fidelity"]), r["fidelity"]


def test_live_counts_equal_stored_and_reference():
    """Stored native counts == counts computed here == evaluate_v2.evaluate_image."""
    api.clear_cache()
    name = "bsds500_3063"
    doc = C.stored(name)
    img = images.load({"sample": name})
    v = C.edge_map(img, "A12_static_fmin")["v"]
    idx = [0, 20, 49, 80, 98]
    live = C.counts(v, img["gts"], idx)
    assert live.tolist() == [doc["entries"]["A12_static_fmin"]["counts"][i] for i in idx]
    ref = ev.evaluate_image(v, img["gts"], C.thresholds()[idx])
    assert live.tolist() == [list(map(int, c)) for c in ref]
    r = api.dispatch("compare_verify", {"image": {"sample": name}, "method": "sobel"}, transport="none")
    assert r["fidelity"][0]["pass"]


def test_curves_ops():
    api.clear_cache()
    q = {"image": {"sample": "bsds500_3063"}}
    r = api.dispatch("compare_curves", dict(q, methods=["agwi", "canny"]), transport="none")
    assert r["source"] == "precomputed" and set(r["methods"]) == {"agwi", "canny"}
    s = r["methods"]["agwi"]
    assert len(s["F"]) == 99 and s["ods"] == max(s["F"])
    names = [n for n in _stored_samples() if n.startswith("bsds500")]
    r = api.dispatch("compare_curves", {"set": names, "methods": ["agwi"]}, transport="none")
    assert set(r["methods"]["agwi"]["per_image"]) == set(names)
    # live in parts (synthetic image: nothing stored) equals one whole request
    syn = {"image": {"synthetic": {"kind": "disc", "size": 96}}}
    for p in (0, 50):
        a = api.dispatch("compare_curves", dict(syn, method="sobel", part=[p, p + 50]), transport="none")
    api.clear_cache()
    b = api.dispatch("compare_curves", dict(syn, method="sobel"), transport="none")
    assert a["missing"] == 0 and a["summary"]["F"] == b["summary"]["F"]
    e = api.dispatch("compare_eval", dict(q, method="agwi", threshold=0.3), transport="none")
    assert e["arrays"]["tp"].sum() == e["counts"]["cntP"]


def test_texture_raises_f0():
    """The 'texture' synthetic image: f0 clearly above f_min in the dense half only."""
    api.clear_cache()
    r = api.dispatch("adaptive", {"image": {"synthetic": {"kind": "texture"}}}, transport="none")
    f0 = r["arrays"]["f0"]
    W = f0.shape[1]
    assert np.median(f0[:, : W // 2 - 8]) > 0.15
    assert np.median(f0[:, W // 2 + 8:]) < 0.05 + 0.01 * (0.45 - 0.05)      # 'within 1 % of f_min' (§5.3)
