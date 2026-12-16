"""Stage 7 (Section 4.2) against evaluate_v2, and the fast matcher against the reference."""
import numpy as np
import pytest

from lga import evaluate_v2 as ev
from agwi import api, evalfast as fe


@pytest.mark.parametrize("name", ["bsds500_3063", "jagung3"])
@pytest.mark.parametrize("t", [0.05, 0.3, 0.6])
def test_stage7_counts_match_reference(name, t):
    api.clear_cache()
    r = api.dispatch("final", {"image": {"sample": name}, "params": {"threshold": t},
                               "options": {"include_trace": True, "pixel": [120, 45]}}, transport="none")
    assert all(c["pass"] for c in r["fidelity"]), r["fidelity"]
    gts = api._image({"sample": name})["gts"]
    c = ev.evaluate_image(r["arrays"]["E_hat"], gts, [t])[0]
    s = r["stats"]["counts"]
    assert (s["cntR"], s["sumR"], s["cntP"], s["sumP"]) == tuple(int(v) for v in c)
    assert r["arrays"]["tp"].sum() == s["cntP"]
    assert r["trace"]["decision"] is not None


def test_fast_matcher_identical_on_every_threshold():
    """All 99 thresholds of one BSDS image (6 annotators), counts identical to evaluate_v2."""
    api.clear_cache()
    r = api.dispatch("final", {"image": {"sample": "bsds500_3063"}}, transport="none")
    pred = r["arrays"]["E_hat"]
    gts = api._image({"sample": "bsds500_3063"})["gts"]
    thr = fe.thresholds(99)
    h, w = pred.shape
    md = 0.0075 * np.sqrt(h * h + w * w)
    cache, total = fe.gt_cache_of(gts)
    ref = ev.evaluate_image(pred, gts, thr)
    ours = [fe.evaluate_threshold(pred >= x, cache, total, md) for x in thr]
    assert ours == [tuple(int(v) for v in c) for c in ref]


def test_curve_in_parts_equals_whole_and_aggregate():
    api.clear_cache()
    q = {"image": {"sample": "jagung3"}}
    r = api.dispatch("final", dict(q, options={"curve": "cached", "arrays": []}), transport="none")
    assert r["stats"]["curve_missing"] == 99
    for i in range(0, 99, 33):
        r = api.dispatch("final", dict(q, options={"curve_part": [i, i + 33], "arrays": []}), transport="none")
    assert r["stats"]["curve_missing"] == 0
    c = np.array(r["tables"]["curve"]["counts"])
    score, _, _ = ev.aggregate([c.tolist()], fe.thresholds(99), "x", "A-GWi")
    assert r["stats"]["best_F"] == score.ods_f and r["stats"]["ap"] == score.ap
    assert r["stats"]["ois_f"] == r["stats"]["best_F"]          # one image: OIS = ODS
