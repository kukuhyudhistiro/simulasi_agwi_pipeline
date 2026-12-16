"""Stages 2-3 against methods_v2 (estimate_density_*, transform_rho, compute_f0_sigma_maps)."""
import numpy as np
import pytest

from lga import methods_v2 as m
from agwi import api, images, presets, stages

PRESETS = ["table2", "A2_freq_only", "A3_scale_only", "A5_ks_5", "A7_rho_shuffle", "A8_rho_variance",
           "A10_octave", "A12_static_fmin", "A13_cdf", "A14_center_med", "G_fmin012_ks5"]


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("name", ["jagung3", "bsds500_3063"])
def test_stage2_3_match_reference(name, preset):
    p = presets.resolve({"preset": preset})
    rgb = images.load({"sample": name})["rgb"]
    I = stages.s1_preprocess(rgb, p)["keep"]["I"]
    s2 = stages.s2_activity(I, p)
    s3 = stages.s3_adaptive(s2["keep"]["rho"], p)
    assert all(c["pass"] for c in s2["fidelity"] + s3["fidelity"]), s2["fidelity"] + s3["fidelity"]
    # the rho_L that run_agwi feeds to _agwi_svc
    est = m.estimate_density_variance if p["density"] == "variance" else m.estimate_density_sobel
    ref = m.transform_rho(est(I, p["sobel_ksize"], p["density_blur"]), p["rho_transform"])
    assert np.array_equal(s2["keep"]["rho"], ref)
    assert np.array_equal(s3["keep"]["sigma_y"], s3["keep"]["sigma_x"] / p["aspect"])


def test_paper_numbers_table2():
    """Section 3.3: sigma range 0.42-3.75 px for f0 in [0.05, 0.45]; c = 0.1874."""
    s3 = stages.s3_adaptive(np.array([[0.0, 1.0]]), presets.resolve(None))
    assert s3["stats"]["sigma_bounds"] == pytest.approx([0.4164, 3.7478], abs=1e-4)
    assert s3["stats"]["c"] == pytest.approx(0.1874, abs=1e-4)


def test_trace_stage3_matches_maps():
    api.clear_cache()
    r = api.dispatch("adaptive", {"image": {"sample": "bsds500_3063"},
                                  "options": {"include_trace": True, "pixel": [200, 100]}}, transport="none")
    steps = {s["expr"]: s for s in r["trace"]["steps"]}
    assert steps["sigma_y = sigma_x / gamma"]["output"] == round(float(r["arrays"]["sigma_y"][100, 200]), 6)
    z = steps["z = k_s (rho_L - rho_c)"]["output"]
    assert z < 0 and r["stats"]["z_at_median"] < 0
    assert 0.0 <= r["stats"]["frac_f0_at_fmin"] <= 1.0
