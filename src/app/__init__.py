"""Reads .env, if there is one. Real environment variables win."""
import os
from pathlib import Path

_env = Path(__file__).resolve().parents[2] / ".env"
if _env.exists():
    for _line in _env.read_text(encoding="utf-8-sig").splitlines():
        _name, _sep, _value = _line.partition("=")
        if _sep and not _name.startswith("#") and _value.strip():
            os.environ.setdefault(_name.strip(), _value.strip().strip("\"'"))

# The organisers' checklist suggests the name BHARATGEN_API_KEY. Accept it as well as our own name.
if not os.getenv("PARAM2_API_KEY") and os.getenv("BHARATGEN_API_KEY"):
    os.environ["PARAM2_API_KEY"] = os.environ["BHARATGEN_API_KEY"]
