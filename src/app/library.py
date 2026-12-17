"""Loads the scam scripts, counter-moves, official notices and ordinary-call phrases."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parent.parent / "data"
LANGUAGES = ["en", "hi", "ta", "te", "bn", "mr"]


def _yaml(name: str):
    return yaml.safe_load((DATA / name).read_text(encoding="utf8"))


@dataclass
class Phrase:
    text: str
    lang: str
    move: int  # index into Library.moves, or -1 for an ordinary call


class Library:
    def __init__(self, languages: list[str] | None = None):
        """`languages` limits which script lines are indexed. The evaluation uses it to test
        how well a question in one language finds a script written only in another."""
        self.scripts = _yaml("scripts.yaml")
        self.counter_moves = _yaml("counter_moves.yaml")
        self.notices = json.loads((DATA / "notices.json").read_text(encoding="utf8"))
        self.examples = _yaml("examples.yaml")
        self.moves: list[tuple[int, int]] = []      # flat index -> (script, move within script)
        self.spans: list[tuple[int, int]] = []      # script -> (first flat index, one past last)
        self.phrases: list[Phrase] = []
        keep = languages or LANGUAGES
        for s, script in enumerate(self.scripts):
            first = len(self.moves)
            for m, move in enumerate(script["moves"]):
                flat = len(self.moves)
                self.moves.append((s, m))
                self.phrases += [Phrase(t, lang, flat) for lang, t in move["say"].items() if lang in keep]
                for t in move["told"]:  # mostly English, with a few everyday phrases in Indian scripts
                    lang = "xx" if any("\u0600" <= c <= "\u0dff" for c in t) else "en"
                    if lang in keep or keep is LANGUAGES:
                        self.phrases.append(Phrase(t, lang, flat))
            self.spans.append((first, len(self.moves)))
        self.phrases += [Phrase(t, "", -1) for t in _yaml("ordinary.yaml")]

    def flat(self, script_id: str, move_id: str) -> int:
        for s, script in enumerate(self.scripts):
            if script["id"] == script_id:
                for m, move in enumerate(script["moves"]):
                    if move["id"] == move_id:
                        return self.spans[s][0] + m
        raise KeyError(f"{script_id}/{move_id}")

    def public(self) -> dict:
        """Everything the page needs to draw itself in any display language."""
        return {
            "languages": LANGUAGES,
            "scripts": [{
                "id": s["id"], "name": s["name"], "basis": s["basis"], "notice": s.get("notice"),
                "moves": [{"id": m["id"], "say": m["say"], "do": m["do"]} for m in s["moves"]],
            } for s in self.scripts],
            "counterMoves": self.counter_moves,
            "notices": self.notices,
            "examples": self.examples,
        }
