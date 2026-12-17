"""Shared pieces for the evaluation. None of this runs inside the product."""
import hashlib
import json
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

from app.engine import Engine, Settings, split_events  # noqa: E402
from app.library import Library  # noqa: E402
from app.param2 import Param2, key  # noqa: E402

CACHE = HERE / ".cache.npz"


class CachedParam2:
    """Param 2, remembering vectors of the (public) test texts on disk so reruns are quick."""
    name = "Param 2 Embedding"

    def __init__(self):
        self.model = Param2()
        self.store = {}
        if CACHE.exists():
            with np.load(CACHE) as f:
                self.store = dict(zip(f["keys"].tolist(), f["vectors"].astype(np.float32)))

    def encode(self, texts, kind):
        new = sorted({t for t in texts if key(t, kind) not in self.store})
        size = 32
        with ThreadPoolExecutor(3 if self.model.backend == "api" else 1) as pool:
            batches = [new[i:i + size] for i in range(0, len(new), size)]
            for n, (batch, vectors) in enumerate(zip(batches, pool.map(lambda b: self.model.encode(b, kind), batches))):
                self.store.update({key(t, kind): v for t, v in zip(batch, vectors)})
                if n % 10 == 9:
                    print(f"  {n + 1} of {len(batches)} batches", flush=True)
                    self.save()
        return np.stack([self.store[key(t, kind)] for t in texts])

    def save(self):
        np.savez(CACHE, keys=np.array(list(self.store)), vectors=np.stack(list(self.store.values())).astype(np.float16))


class WordMatch:
    """Baseline without any AI: TF-IDF over character 2-4-grams, hashed. It matches spelling, not meaning."""
    name = "Word matching (TF-IDF)"
    SIZE = 1 << 14

    def __init__(self, texts):
        counts = np.stack([self._count(t) for t in texts])
        self.memory = {}
        self.idf = np.log((1 + len(texts)) / (1 + (counts > 0).sum(0))) + 1

    def _count(self, text):
        v, t = np.zeros(self.SIZE, np.float32), f" {text.lower()} "
        for n in (2, 3, 4):
            for i in range(len(t) - n + 1):
                v[zlib.crc32(t[i:i + n].encode()) % self.SIZE] += 1
        return v

    def encode(self, texts, kind):
        for t in texts:
            if t not in self.memory:
                v = np.log1p(self._count(t)) * self.idf
                self.memory[t] = (v / max(np.linalg.norm(v), 1e-9)).astype(np.float32)
        return np.stack([self.memory[t] for t in texts])

    def save(self):
        pass


def load_jsonl(name):
    return [json.loads(line) for line in (HERE / "external" / name).read_text(encoding="utf8").splitlines()]


def public_rows(split):
    out = []
    for source in ("messages_14_languages", "lookalikes_7_styles"):
        for r in load_jsonl(source + ".jsonl"):
            if r["split"] == split:
                out.append({**r, "source": source, "events": [{"text": t} for t in split_events(r["text"])] or [{"text": r["text"]}]})
    return out


def calls():
    return yaml.safe_load((HERE / "calls.yaml").read_text(encoding="utf8"))


def auc(scores, labels):
    """Chance that a random scam scores above a random genuine message."""
    s, y = np.asarray(scores), np.asarray(labels, bool)
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty(len(s))
    ranks[order] = np.arange(1, len(s) + 1)
    for v in np.unique(s):  # ties share a rank
        same = s == v
        ranks[same] = ranks[same].mean()
    return float((ranks[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum()))


def interval(hits, n, z=1.96):
    """95% Wilson interval for a proportion, in percent."""
    if n == 0:
        return (0.0, 0.0)
    p = hits / n
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return (max(0.0, 100 * (mid - half)), min(100.0, 100 * (mid + half)))
