"""Optional FastAPI transport for agwi.api.dispatch.

The browser app runs the same Python in Pyodide and does not need this server.
Use it for local development (HttpEngine), native-vs-WebAssembly checks and
scripted use. Every route maps 1:1 to an op of docs/03_API_CONTRACT.md.

    pip install -e ../python -r requirements.txt
    uvicorn main:app --reload --port 8000
"""
from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from agwi import __version__
from agwi.api import COMPARE_OPS, STAGE_OF, ApiError, dispatch
from agwi.webworker import plain

app = FastAPI(title="A-GWi pipeline API", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def _run(op: str, payload: dict | None):
    try:
        return plain(dispatch(op, payload or {}, transport="b64"))
    except ApiError as e:
        raise HTTPException(status_code=422, detail=e.as_dict()["error"]) from e


@app.get("/api/meta")
def meta():
    return _run("meta", None)


@app.post("/api/agwi/load_image")
def load_image(payload: dict):
    return _run("load_image", payload)


@app.post("/api/trace/pixel")
def trace_pixel(payload: dict):
    return _run("trace_pixel", payload)


def _stage_route(op: str):
    def handler(payload: dict):
        return _run(op, payload)
    handler.__name__ = op
    app.post(f"/api/agwi/{op}")(handler)


for _op in (*STAGE_OF, "kernel_at", *COMPARE_OPS):   # stages 1-7, kernel inspector, comparison page
    _stage_route(_op)
