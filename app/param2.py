"""The only file in this project that talks to an AI model.

The model is Param 2 Embedding by BharatGen, and nothing else. Every place the
product needs a vector goes through `Param2.encode`, which looks in this order:

1. saved   vectors we already computed with Param 2 and stored in data/vectors.npz
2. local   the open weights, run on this machine
3. api     the Embeddathon API, if PARAM2_API_KEY is set

`Param2.calls` records each model call (never the text), so the list in the
README can be checked against what actually ran. See GET /api/model-calls.
"""
from __future__ import annotations

import hashlib
import os
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np

MODEL_ID = "bharatgenai/Param2-Embedding-1.4B"
# Pinned: the weights ship with Python code that we execute, so we only run the version we read.
MODEL_REVISION = "87559b19396cd2de69b45854e4b148fb06fa047c"
API_BASE, API_MODEL, API_TRIES = "https://api-3cf4b59f.bharatgen.com/v1", "param2-embedding", 3
DIMENSIONS = 1024  # the model card reports almost no loss against the full 2048
QUERY_INSTRUCTION = "Retrieve text based on user query."

VECTORS = Path(__file__).resolve().parent.parent / "data" / "vectors.npz"


class ModelUnavailable(RuntimeError):
    """Raised when new text needs a vector and no way to run Param 2 is configured."""


def key(text: str, kind: str) -> str:
    return hashlib.sha1(f"{kind}\n{text.strip()}".encode()).hexdigest()


class Param2:
    """kind='query' for what a user tells us, kind='passage' for our own library."""

    def __init__(self, backend: str | None = None, vectors: Path = VECTORS):
        self.backend = backend or os.getenv("PARAM2_BACKEND") or ("api" if os.getenv("PARAM2_API_KEY") else "local")
        if self.backend not in {"local", "api", "saved"}:
            raise ValueError(f"PARAM2_BACKEND must be local, api or saved, not {self.backend!r}")
        self.calls: deque = deque(maxlen=200)
        self.total_calls = 0
        self.error: str | None = None
        self._lock = threading.Lock()
        self._model = self._tokenizer = None
        self._saved: dict[str, np.ndarray] = {}
        if vectors.exists():
            with np.load(vectors) as f:
                self._saved = dict(zip(f["keys"].tolist(), f["vectors"].astype(np.float32)))

    # -- public ---------------------------------------------------------------
    def encode(self, texts: list[str], kind: str) -> np.ndarray:
        assert kind in {"query", "passage"}
        keys = [key(t, kind) for t in texts]
        missing = [i for i, k in enumerate(keys) if k not in self._saved]
        fresh = {}
        if missing:
            vectors = self._run([texts[i].strip() for i in missing], kind)
            fresh = {keys[i]: v for i, v in zip(missing, vectors)}
        # User text is deliberately not added to the saved set: it is used once and forgotten.
        return np.stack([self._saved[k] if k in self._saved else fresh[k] for k in keys])

    def warm_up(self) -> bool:
        """Load the model so the first user does not wait. Returns whether new text can be read."""
        if self.backend == "saved":
            self.error = "PARAM2_BACKEND=saved, so only the built-in examples and taps work."
            return False
        try:
            self._run(["नमस्ते"], "query")
            self.error = None
            return True
        except Exception as e:  # the app must stay usable on saved vectors
            self.error = f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"
            return False

    # -- the model call -------------------------------------------------------
    def _run(self, texts: list[str], kind: str) -> np.ndarray:
        if self.backend == "saved":
            raise ModelUnavailable("Param 2 is not running, so only the built-in examples and taps work.")
        started = time.perf_counter()
        if self.backend == "api":
            vectors = self._run_api(texts, kind)
        else:
            with self._lock:
                vectors = self._run_local(texts, kind)
        self.total_calls += 1
        self.calls.appendleft({
            "model": (os.getenv("PARAM2_API_MODEL") or API_MODEL) if self.backend == "api" else MODEL_ID, "via": self.backend, "kind": kind, "texts": len(texts),
            "ms": round((time.perf_counter() - started) * 1000), "at": time.strftime("%H:%M:%S"),
        })
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def _run_local(self, texts: list[str], kind: str) -> np.ndarray:
        import torch
        from transformers import AutoModel, AutoTokenizer

        if self._model is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            args = dict(revision=MODEL_REVISION, trust_remote_code=True)
            self._tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, **args)
            self._model = AutoModel.from_pretrained(MODEL_ID, dtype=torch.bfloat16, **args).to(device).eval()
        options = {"dimensions": DIMENSIONS, "max_length": 512}
        if kind == "query":
            options["instruction"] = QUERY_INSTRUCTION
        out = []
        with torch.inference_mode():
            for i in range(0, len(texts), 16):
                v = self._model.encode(texts[i:i + 16], self._tokenizer, **options)
                out.append(v.float().cpu().numpy() if hasattr(v, "cpu") else np.asarray(v, np.float32))
        return np.concatenate(out)

    def _run_api(self, texts: list[str], kind: str) -> np.ndarray:
        """The Embeddathon API (OpenAI-style, with `instruction` and `dimensions`)."""
        import httpx

        secret = os.getenv("PARAM2_API_KEY")
        if not secret:
            raise ModelUnavailable("Set PARAM2_API_KEY to use the API.")
        url = os.getenv("PARAM2_API_BASE") or API_BASE
        out = []
        with httpx.Client(base_url=url.rstrip("/"), timeout=90, headers={"Authorization": f"Bearer {secret}"}) as client:
            for i in range(0, len(texts), 32):
                body = {"model": os.getenv("PARAM2_API_MODEL") or API_MODEL, "input": texts[i:i + 32], "dimensions": DIMENSIONS}
                if kind == "query":
                    body["instruction"] = QUERY_INSTRUCTION
                for attempt in range(API_TRIES):
                    try:
                        r = client.post("/embeddings", json=body)
                    except httpx.TransportError:
                        if attempt + 1 == API_TRIES:
                            raise
                    else:
                        if r.status_code != 429 and r.status_code < 500 or attempt + 1 == API_TRIES:
                            break
                    time.sleep(2 ** attempt)
                r.raise_for_status()
                out += [d["embedding"] for d in sorted(r.json()["data"], key=lambda d: d["index"])]
        return np.asarray(out, np.float32)


def save_vectors(entries: dict[str, np.ndarray], path: Path = VECTORS) -> None:
    keys = sorted(entries)
    np.savez_compressed(path, keys=np.array(keys), vectors=np.stack([entries[k] for k in keys]).astype(np.float16))
