"""Stages 4-6: kernel field, spatially varying response, max pooling, against _agwi_svc."""
import numpy as np
import pytest

from lga import methods_v2 as m
from agwi import api, presets, stages, vec

PRESETS = ["table2", "A3_scale_only", "A6_ksize_5", "A10_octave", "A11_l2norm", "A13_cdf"]


@pytest.mark.parametrize("preset", PRESETS)
def test_pipeline_to_stage6(preset):
    api.clear_cache()
    q = {"image": {"sample": "bsds500_29030"}, "params": {"preset": preset}}
    r = api.dispatch("max_pooling", dict(q, options={"include_trace": True, "pixel": [5, 300]}), transport="none")
    assert all(c["pass"] for c in r["fidelity"]), r["fidelity"]
    p = presets.resolve({"preset": preset})
    s1 = api._run(api._image(q["image"]), p, 1, {})["keep"]
    s2 = api._run(api._image(q["image"]), p, 2, {})["keep"]
    ref, _ = vec.run_agwi(s1["I"], presets.agwi_params(p), rho_L=s2["rho_raw"],
                          density_method=p["density"], rho_transform_mode=p["rho_transform"])
    assert np.array_equal(r["arrays"]["E"], ref)
    E = r["arrays"]["E"]
    assert r["arrays"]["E_norm"].min() == 0.0 and r["arrays"]["E_norm"].max() == 1.0
    step = [s for s in r["trace"]["steps"] if s["formula"] == "F2.13"][0]
    assert step["output"]["value"] == round(float(E[300, 5]), 6)
    k = api.dispatch("kernel_at", dict(q, options={"pixel": [5, 300]}), transport="none")
    assert all(c["pass"] for c in k["fidelity"]), k["fidelity"]
    assert k["stats"]["winner"] == step["output"]["index"]


def test_kernel_norm_paper_section_3_5():
    """Section 3.5: L2 norm 3.010 at f_min and 0.030 at f_max. Both hold at theta = 0; at f_max
    the norm depends strongly on theta (0.48 at 22.5 degrees): sigma_x = 0.42 px, and at theta = 0 every
    tap with a non-zero carrier lies at |m'| >= 1, where the envelope is about 0.06."""
    r = stages.s4_kernel(np.array([[0.0, 1.0]]), stages.s3_adaptive(np.array([[0.0, 1.0]]), presets.resolve(None))["keep"],
                         presets.resolve(None))
    refs = r["tables"]["refs"]
    assert round(refs["f_min"]["norm"][0], 3) == 3.010
    assert round(refs["f_max"]["norm"][0], 3) == 0.030
    assert refs["f_max"]["norm"][1] > 10 * refs["f_max"]["norm"][0]
    assert max(abs(d) for d in refs["f_min"]["dc"] + refs["f_max"]["dc"]) < 1e-12


@pytest.mark.skipif(not m.NUMBA_AVAILABLE, reason="needs Numba")
def test_numba_whole_image_check_present():
    api.clear_cache()
    r = api.dispatch("max_pooling", {"image": {"sample": "jagung3"}}, transport="none")
    assert any("Numba" in c["check"] and c["max_abs_diff"] == 0.0 for c in r["fidelity"])
