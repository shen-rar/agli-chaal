"""Embeds our own library and the on-page examples with Param 2 and saves them to data/vectors.npz.

    python scripts/build_vectors.py

Run this after changing anything in data/*.yaml. No user text is ever involved.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.engine import split_events  # noqa: E402
from app.library import Library  # noqa: E402
from app.param2 import VECTORS, Param2, key, save_vectors  # noqa: E402

if __name__ == "__main__":
    library = Library()
    model = Param2(vectors=Path("none"))  # ignore old vectors so everything is fresh
    passages = [p.text for p in library.phrases]
    queries = [s for e in library.examples for s in split_events(e["text"])]
    entries = {key(t, "passage"): v for t, v in zip(passages, model.encode(passages, "passage"))}
    entries |= {key(t, "query"): v for t, v in zip(queries, model.encode(queries, "query"))}
    save_vectors(entries)
    print(f"Saved {len(entries)} vectors to {VECTORS}")
