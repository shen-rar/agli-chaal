"""Finds which scam script a call is following, where it has got to, and what comes next.

Param 2 turns each thing the caller said into a vector. That alone only says "this
sentence looks like that move". A scam is a *sequence*, so this file scores whole
sequences with a small left-to-right hidden Markov model per script:

  states       the moves of the script, in order
  emission     Param 2 similarity between what the user told us and the move's phrases
  transition   next move is likeliest, skipping ahead costs more, going back costs most
  filler       any sentence may be beside the point ("I am very scared"), at a price
  ordinary     a rival explanation: every sentence came from a genuine everyday call

It is plain arithmetic, not a second AI model: there are no learned weights beyond the
five numbers in `Settings`, which are chosen by evaluation/tune.py on development data.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .library import Library

SETTINGS_FILE = Path(__file__).resolve().parent.parent / "data" / "settings.json"
TAP_SCORE = 12.0  # a tapped move is certain: worth far more than any similarity
MAX_EVENTS = 12


@dataclass
class Settings:
    temperature: float = 0.05   # how sharply similarity turns into evidence
    floor: float = 0.45         # similarity an unrelated sentence reaches by chance
    skip: float = 0.7           # cost of each move skipped over
    sure: float = 2.0           # evidence needed to say "this is a scam script"
    maybe: float = 0.5          # evidence needed to say "not sure"

    @classmethod
    def load(cls) -> "Settings":
        return cls(**json.loads(SETTINGS_FILE.read_text())) if SETTINGS_FILE.exists() else cls()

    def save(self) -> None:
        SETTINGS_FILE.write_text(json.dumps(asdict(self), indent=1) + "\n")


FILLER = np.log(0.1)      # chance that a sentence is beside the point
LATE_START = 0.35         # cost per move of starting part-way through a script
STAY, BACK = 0.5, 0.05    # weight of repeating a move, and of going back


def split_events(text: str) -> list[str]:
    """One event per sentence, in any Indian script, without breaking 'Rs. 500' or '9.30'."""
    text = re.sub(r"\b(Rs|Dr|Mr|Mrs|No|St)\.\s*", r"\1 ", text)
    parts = re.split(r"[\n।॥؟?!۔]+|(?<!\d)\.+(?=\s|$)|(?<=\d)\.(?=\s|$)", text)
    parts = [re.sub(r"\s+", " ", p).strip(" \t\"'“”‘’-–—,;:") for p in parts]
    return [p for p in parts if len(p) >= 3 and re.search(r"\w", p)][:MAX_EVENTS]


def _logsumexp(a, axis=None):
    top = np.max(a, axis=axis, keepdims=True)
    out = top + np.log(np.sum(np.exp(a - top), axis=axis, keepdims=True))
    return out.item() if axis is None else np.squeeze(out, axis)


def _transitions(n: int, skip: float) -> np.ndarray:
    """log P(next move | this move) for a script of n moves."""
    w = np.full((n, n), BACK)
    for i in range(n):
        w[i, i] = STAY
        for j in range(i + 1, n):
            w[i, j] = np.exp(-skip * (j - i - 1))
    return np.log(w / w.sum(1, keepdims=True))


class Engine:
    def __init__(self, library: Library, encoder, settings: Settings | None = None):
        self.library, self.encoder = library, encoder
        self.settings = settings or Settings.load()
        self.phrase_vectors = encoder.encode([p.text for p in library.phrases], "passage")
        owner = np.array([p.move for p in library.phrases])
        self._columns = [np.where(owner == m)[0] for m in range(len(library.moves))]
        self._ordinary = np.where(owner == -1)[0]

    # -- evidence -------------------------------------------------------------
    def similarities(self, texts: list[str]) -> tuple[np.ndarray, np.ndarray]:
        """Best match of each sentence to each move, and to any ordinary call."""
        if not texts:
            return np.zeros((0, len(self.library.moves))), np.zeros(0)
        sims = self.encoder.encode(texts, "query") @ self.phrase_vectors.T
        return np.stack([sims[:, c].max(1) for c in self._columns], 1), sims[:, self._ordinary].max(1)

    def _evidence(self, events: list[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        texts = [e["text"] for e in events if "text" in e]
        move_sims, ordinary_sims = self.similarities(texts)
        cfg = self.settings
        t = cfg.temperature
        n = len(self.library.moves)
        scores, background, shown = np.empty((len(events), n)), np.empty(len(events)), np.zeros((len(events), n))
        row = 0
        for i, e in enumerate(events):
            if "text" in e:
                scores[i] = move_sims[row] / t
                background[i] = np.logaddexp(ordinary_sims[row] / t, cfg.floor / t)
                shown[i] = move_sims[row]
                row += 1
            else:  # the user tapped "they just said this": no model call needed
                flat = self.library.flat(e["script"], e["move"])
                scores[i], background[i] = -TAP_SCORE, 0.0
                scores[i, flat] = TAP_SCORE
                shown[i, flat] = 1.0
        return scores, background, shown

    # -- the sequence model ---------------------------------------------------
    def _align(self, scores: np.ndarray, background: np.ndarray):
        """For one script: total evidence, belief about the current move, and the best path."""
        steps, n = scores.shape
        emit = np.logaddexp(scores + np.log1p(-np.exp(FILLER)), background[:, None] + FILLER)
        start = -LATE_START * np.arange(n)
        start = start - _logsumexp(start)
        move = _transitions(n, self.settings.skip)
        total = best = start + emit[0]
        back = []
        for t in range(1, steps):
            total = _logsumexp(total[:, None] + move, 0) + emit[t]
            paths = best[:, None] + move
            back.append(paths.argmax(0))
            best = paths.max(0) + emit[t]
        path = [int(best.argmax())]
        for b in reversed(back):
            path.append(int(b[path[-1]]))
        path = path[::-1]
        on_script = [bool(scores[t, k] + np.log(0.9) > background[t] + FILLER + np.log(5)) for t, k in enumerate(path)]
        return _logsumexp(total), np.exp(total - _logsumexp(total)), path, on_script

    def _next(self, belief: np.ndarray, seen: set[int]) -> np.ndarray:
        """P(next new move): step the belief forward once, ignoring moves already played."""
        n = len(belief)
        ahead = np.triu(np.exp(_transitions(n, self.settings.skip)), 1)
        p = belief @ ahead
        p[list(seen)] = 0
        return p / p.sum() if p.sum() > 0 else p

    def read(self, events: list[dict]) -> dict:
        """events: [{"text": ...} or {"script": id, "move": id}], oldest first."""
        events = events[-MAX_EVENTS:]
        if not events:
            return {"status": "empty", "events": []}
        scores, background, shown = self._evidence(events)
        ordinary = background.sum()
        runs = [self._align(scores[:, a:b], background) for a, b in self.library.spans]
        totals = np.array([r[0] for r in runs])
        evidence = float(_logsumexp(totals) - np.log(len(runs)) - ordinary)
        share = np.exp(totals - _logsumexp(totals))
        order = np.argsort(-share)
        s = int(order[0])
        a, _ = self.library.spans[s]
        _, belief, path, on_script = runs[s]
        seen = {k for k, ok in zip(path, on_script) if ok}
        cfg = self.settings
        status = "match" if evidence >= cfg.sure else "unsure" if evidence >= cfg.maybe else "none"
        if status != "none" and not seen:
            status = "none"
        script = self.library.scripts[s]
        result = {
            "status": status,
            "evidence": round(evidence, 2),
            "events": [{**e, "move": script["moves"][k]["id"] if ok else None, "similarity": round(float(shown[i, a + k]), 3)}
                       for i, (e, k, ok) in enumerate(zip(events, path, on_script))],
            "candidates": [{"script": self.library.scripts[i]["id"], "share": round(float(share[i]), 3)} for i in order[:3]],
        }
        if status == "none":
            return result
        ahead = self._next(belief, seen)
        ranked = [int(i) for i in np.argsort(-ahead) if ahead[i] > 0]
        now = max(seen)
        result |= {
            "script": script["id"],
            "now": script["moves"][now]["id"],
            "seen": [script["moves"][k]["id"] for k in sorted(seen)],
            "next": [{"move": script["moves"][i]["id"], "chance": round(float(ahead[i]), 3)} for i in ranked[:3]],
            "working": {
                "similarity": np.round(shown[:, a:a + len(script["moves"])], 3).tolist(),
                "path": path, "onScript": on_script,
            },
        }
        return result
