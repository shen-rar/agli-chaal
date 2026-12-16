"""Reads .env, if there is one. Real environment variables win."""
import os
from pathlib import Path

_env = Path(__file__).resolve().parent.parent / ".env"
if _env.exists():
    for _line in _env.read_text(encoding="utf-8-sig").splitlines():
        _name, _sep, _value = _line.partition("=")
        if _sep and not _name.startswith("#") and _value.strip():
            os.environ.setdefault(_name.strip(), _value.strip().strip("\"'"))
