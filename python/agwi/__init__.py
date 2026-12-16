"""agwi: visualization layer for the A-GWi pipeline (JESA 59(9), doi:10.18280/jesa.590906).

Numbers come from the vendored reference scripts in ``lga/``
(localgradientactivity-@ed5ce90, scripts/methods_v2.py and evaluate_v2.py). This package
exposes intermediate results, per-pixel traces and runtime fidelity checks. The only
re-implementation is ``agwi.vec``, a vectorized form of ``methods_v2._agwi_svc`` (Numba is
not available in Pyodide), checked against the verbatim function in the tests and at
runtime. Runs unchanged in CPython (FastAPI, tests) and in Pyodide (browser worker).
"""
__version__ = "0.1.0"
