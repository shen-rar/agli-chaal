"""Entry point for hosting (Vercel finds `app` here).

The public site runs without a model: the eight examples and the "They just said this" taps work,
because their Param 2 vectors are saved in src/data/vectors.npz. Typing a new sentence needs Param 2,
which the event's API key or the 3 GB open weights would provide; neither belongs on a public server,
so the page says so instead.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if os.getenv("VERCEL"):
    os.environ.setdefault("PARAM2_BACKEND", "saved")

from app.server import app  # noqa: E402,F401
