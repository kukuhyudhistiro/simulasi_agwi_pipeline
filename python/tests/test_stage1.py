"""Stage 1 against methods_v2.preprocess, and the sample decoding against the manifest."""
import hashlib
import json

import numpy as np
import pytest

from conftest import SAMPLES
from lga import methods_v2 as m
from agwi import api, images, presets, stages

MANIFEST = json.loads((SAMPLES / "manifest.json").read_text())["samples"]


@pytest.mark.parametrize("name", list(MANIFEST))
def test_sample_rgb_matches_manifest_hash(name):
    """OpenCV decoding (as methods_v2) gives the pixels recorded when the sample was made."""
    s = MANIFEST[name]
    if "sha256_rgb" not in s:
        pytest.skip("no recorded RGB hash")
    rgb = images.load({"sample": name})["rgb"]
    assert hashlib.sha256(np.ascontiguousarray(rgb).tobytes()).hexdigest() == s["sha256_rgb"]


@pytest.mark.parametrize("he", [True, False])
@pytest.mark.parametrize("name", list(MANIFEST))
def test_stage1_equals_reference_on_original_file(name, he):
    """Step-by-step Stage 1 == methods_v2.preprocess run on the bundled file itself."""
    rgb = images.load({"sample": name})["rgb"]
    res = stages.s1_preprocess(rgb, presets.resolve({"he": he}))
    ref_I, ref_u8 = m.preprocess(SAMPLES / MANIFEST[name]["file"], use_he=he)
    assert np.array_equal(res["keep"]["I"], ref_I)
    u8 = res["keep"]["he_u8"] if he else res["keep"]["gray_u8"]
    assert np.array_equal(u8, ref_u8)
    assert all(c["pass"] for c in res["fidelity"]), res["fidelity"]


def test_table2_matches_paper():
    """Table 2 of the paper = AGWiParams defaults used by the app."""
    t = presets.TABLE2
    assert (t["f_min"], t["f_max"], t["k_steepness"], t["rho_center"]) == (0.05, 0.45, 25.0, 0.5)
    assert (t["n_orientations"], t["kernel_size"], t["aspect"]) == (8, 7, 0.5)
    assert (t["sobel_ksize"], t["density_blur"], t["l2_normalize"]) == (5, 5, False)
    assert round(m.SIGMA_COEF[t["sigma_relation"]], 4) == 0.1874


def test_api_preprocess_and_trace():
    api.clear_cache()
    r = api.dispatch("preprocess", {"image": {"sample": "jagung3"}}, transport="none")
    assert r["stage"] == 1 and all(c["pass"] for c in r["fidelity"])
    assert r["code"][0]["file"] == "lga/methods_v2.py" and r["code"][0]["verbatim"]
    tr = api.dispatch("trace_pixel", {"image": {"image_key": r["image_key"]},
                                      "options": {"pixel": [120, 45], "stage": 1}}, transport="none")
    last = tr["trace"]["steps"][-1]
    assert last["formula"] == "F2.2" and last["output"] == round(float(r["arrays"]["I_norm"][45, 120]), 6)


def test_api_unknown_op_is_an_error():
    with pytest.raises(api.ApiError) as e:
        api.dispatch("odps", {"image": {"sample": "jagung3"}})
    assert e.value.code == "unknown_op"


def test_presets_resolve():
    p = presets.resolve({"preset": "A12_static_fmin"})
    assert p["changed"] == ["adapt_freq", "adapt_scale", "f_static", "sigma_static"]
    assert presets.resolve(None)["changed"] == []
    with pytest.raises(api.ApiError):
        presets.resolve({"kernel_size": 6})


def test_upload_is_downscaled_and_jpeg_flagged():
    """Uploads (file_b64): long side > images.MAX_SIDE is reduced and flagged; JPEG is flagged."""
    import base64
    import cv2
    from agwi import api, images
    img = (np.random.default_rng(0).random((700, 900, 3)) * 255).astype(np.uint8)
    for ext, jpeg in ((".png", False), (".jpg", True)):
        b64 = base64.b64encode(cv2.imencode(ext, img)[1].tobytes()).decode()
        r = api.dispatch("load_image", {"image": {"file_b64": b64}}, transport="none")
        assert max(r["arrays"]["rgb"].shape[:2]) == images.MAX_SIDE
        assert r["image"]["downscaled"] is True and r["image"]["jpeg"] is jpeg
