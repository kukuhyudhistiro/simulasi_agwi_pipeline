"""Optional FastAPI transport (backend/main.py): every op of agwi.api.OPS has a route,
and arrays survive the base64 transport. Skipped when fastapi/httpx are not installed."""
import base64
import pathlib
import sys

import numpy as np
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "backend"))
import main  # noqa: E402

from agwi import api  # noqa: E402

client = TestClient(main.app)
ROUTE = {"meta": ("GET", "/api/meta"), "trace_pixel": ("POST", "/api/trace/pixel")}


def _path(op):
    return ROUTE.get(op, ("POST", f"/api/agwi/{op}"))


def test_every_op_has_a_route():
    routes = {(m, r.path) for r in main.app.routes for m in getattr(r, "methods", ())}
    missing = [op for op in api.OPS if _path(op) not in routes]
    assert not missing, missing


def _arr(a):
    return np.frombuffer(base64.b64decode(a["data"]), dtype=a["dtype"]).reshape(a["shape"])


def test_stage_and_compare_over_http():
    api.clear_cache()
    r = client.get("/api/meta")
    assert r.status_code == 200 and r.json()["compare_entries"]
    q = {"image": {"sample": "bsds500_3063"}}
    r = client.post("/api/agwi/activity", json=q)
    assert r.status_code == 200
    rho = _arr(r.json()["arrays"]["rho_raw"])
    assert rho.shape == (321, 481)
    r = client.post("/api/agwi/compare_curves", json=dict(q, methods=["agwi", "sobel"]))
    assert r.status_code == 200 and set(r.json()["methods"]) == {"agwi", "sobel"}
    r = client.post("/api/agwi/compare_eval", json=dict(q, method="sobel", threshold=0.3))
    assert r.status_code == 200 and _arr(r.json()["arrays"]["tp"]).sum() == r.json()["counts"]["cntP"]


def test_errors_are_422():
    r = client.post("/api/agwi/compare_curves", json={"image": {"sample": "bsds500_3063"}, "method": "nope"})
    assert r.status_code == 422 and "message" in r.json()["detail"]
