import os
import pathlib
import sys

PY = pathlib.Path(__file__).resolve().parents[1]
if str(PY) not in sys.path:
    sys.path.insert(0, str(PY))

SAMPLES = pathlib.Path(os.environ.get("AGWI_SAMPLES",
                                      PY.parent / "frontend" / "public" / "samples"))
