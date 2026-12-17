"""Tests that need neither the model nor the network.

`Toy` stands in for Param 2: it gives each library phrase its own direction, so a test
controls exactly what "similar" means and checks the sequence logic on its own.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from app.engine import Engine, Settings, split_events  # noqa: E402
from app.library import LANGUAGES, Library  # noqa: E402

library = Library()


class Toy:
    """Text 'script/move' is close to that move. 'ordinary' is close to everyday calls. Anything else is close to nothing."""
    size = len(library.moves) + 2

    def encode(self, texts, kind):
        if kind == "passage":
            return np.stack([np.eye(self.size)[p.move] for p in library.phrases])  # -1 is the last axis: ordinary
        return np.stack([self._query(t) for t in texts])

    def _query(self, t):
        v = np.zeros(self.size)
        if t == "ordinary":
            v[-1] = 0.9
        elif "/" in t:
            v[library.flat(*t.split("/"))] = 0.9
        return v


engine = Engine(library, Toy(), Settings(temperature=0.05, floor=0.4))
said = lambda *texts: [{"text": t} for t in texts]  # noqa: E731


def test_every_move_is_written_in_every_display_language():
    for s in library.scripts:
        assert set(s["name"]) == set(LANGUAGES)
        for m in s["moves"]:
            assert set(m["say"]) == set(LANGUAGES), (s["id"], m["id"])
            assert set(library.counter_moves[m["do"]]) == set(LANGUAGES)
        assert s["basis"], "every script needs a source"
        assert s.get("notice") in {None, *library.notices}


def test_interface_text_is_complete():
    js = (ROOT / "src/web/strings.js").read_text(encoding="utf8")
    blocks = re.findall(r"^  (\w\w): \{\n(.*?)^  \},", js, re.S | re.M)
    keys = {lang: re.findall(r"^    (\w+):", body, re.M) for lang, body in blocks}
    assert set(keys) == set(LANGUAGES)
    assert all(k == keys["en"] for k in keys.values())


@pytest.mark.parametrize("text, n", [
    ("They called. Then a video call!", 2),
    ("पहले फ़ोन आया। फिर पैसे माँगे।", 2),
    ("فون آیا۔ پیسے مانگے۔", 2),
    ("Pay Rs. 500 by 9.30 tonight", 1),
    ("He wanted Rs.500. I said no.", 2),
    ("  \n ... \n", 0),
])
def test_split_events(text, n):
    assert len(split_events(text)) == n


def test_follows_a_script_and_predicts_the_next_move():
    r = engine.read(said("arrest/hook", "arrest/handover"))
    assert (r["status"], r["script"], r["now"]) == ("match", "arrest", "handover")
    assert r["next"][0]["move"] == "video"


def test_order_decides_between_scripts_that_share_a_line():
    # Both scripts contain an "enter card and OTP" step. The earlier sentence must settle it.
    class Shared(Toy):
        def _query(self, t):
            if t == "shared":
                v = np.zeros(self.size)
                v[library.flat("kyc", "card")] = v[library.flat("parcel", "card")] = 0.64
                return v
            return super()._query(t)
    e = Engine(library, Shared(), engine.settings)
    assert e.read(said("kyc/hook", "shared"))["script"] == "kyc"
    assert e.read(said("parcel/hook", "shared"))["script"] == "parcel"


def test_ordinary_and_unrelated_calls_are_not_flagged():
    assert engine.read(said("ordinary"))["status"] == "none"
    assert engine.read(said("ordinary", "ordinary", "ordinary"))["status"] == "none"
    assert engine.read(said("nothing like it"))["status"] == "none"


def test_a_beside_the_point_sentence_does_not_break_the_path():
    r = engine.read(said("job/hook", "I am worried", "job/trial"))
    assert r["script"] == "job" and r["now"] == "trial"
    assert r["events"][1]["move"] is None


def test_a_move_already_played_is_never_predicted():
    r = engine.read(said("upi/hook", "upi/request", "upi/pin"))
    assert r["next"][0]["move"] == "again"
    assert not {n["move"] for n in r["next"]} & set(r["seen"])


def test_tapping_through_a_script_reaches_the_end_without_the_model():
    class NoModel(Toy):
        def encode(self, texts, kind):
            assert kind == "passage", "a tap must not call the model"
            return super().encode(texts, kind)
    e = Engine(library, NoModel(), engine.settings)
    for s in library.scripts:
        taps = []
        for m in s["moves"]:
            if taps:
                assert r["next"][0]["move"] == m["id"]  # noqa: F821
            taps.append({"script": s["id"], "move": m["id"]})
            r = e.read(taps)
            assert (r["status"], r["script"], r["now"]) == ("match", s["id"], m["id"])
        assert r["next"] == []


def test_only_one_file_touches_a_model():
    """The rule is one model only. This fails if a model library or AI service appears anywhere else."""
    banned = re.compile(r"\b(transformers|torch|onnx|tensorflow|openai|ollama|sentence_transformers|"
                        r"AutoModel|SpeechRecognition|speechSynthesis|huggingface_hub|rerank)\b")
    files = [*ROOT.glob("src/app/*.py"), *ROOT.glob("src/web/*.js"), *ROOT.glob("src/web/*.html")]
    assert len(files) >= 7, "the code has moved: update this test"
    for path in files:
        if path.name != "param2.py":
            assert not banned.search(path.read_text(encoding="utf8")), path
    assert set(re.findall(r'"([\w-]+/[\w.-]*[Ee]mbedding[\w.-]*)"', (ROOT / "src/app/param2.py").read_text(encoding="utf8"))) \
        == {"bharatgenai/Param2-Embedding-1.4B"}


def test_page_loads_nothing_from_other_sites():
    for path in [*ROOT.glob("src/web/*.css"), *ROOT.glob("src/web/*.html"), *ROOT.glob("src/web/*.js")]:
        assert not re.search(r"(src|href|url|import|fetch)[^\n]{0,4}[(=\"' ]+https?://", path.read_text(encoding="utf8")), path


def test_api(monkeypatch):
    from fastapi.testclient import TestClient

    import app.server as server

    class Offline(Toy):
        error, total_calls, calls = "off", 0, []
        def warm_up(self): return False
        def encode(self, texts, kind):
            if any("unseen" in t for t in texts):
                raise server.ModelUnavailable("off")
            return super().encode(texts, kind)

    monkeypatch.setattr(server, "Param2", Offline)
    with TestClient(server.app) as client:
        assert client.get("/").status_code == 200
        assert len(client.get("/api/library").json()["scripts"]) == len(library.scripts)
        ok = client.post("/api/read", json={"events": [{"script": "kyc", "move": "hook"}]})
        assert ok.json()["next"][0]["move"] == "link"
        assert client.post("/api/read", json={"events": [{"text": "unseen"}]}).status_code == 503
        assert client.post("/api/read", json={"events": [{"script": "kyc", "move": "nope"}]}).status_code == 422
        assert client.post("/api/read", json={"events": []}).status_code == 422
        assert client.post("/api/read", json={"events": [{"text": " "}]}).status_code == 422
        assert client.get("/api/model-calls").json()["total_calls"] == 0


def test_repository_layout_and_no_secrets():
    """The organisers' layout, and the key never in Git."""
    import subprocess

    for name in ("README.md", ".env.example", ".gitignore", "requirements.txt", "src", "evaluation"):
        assert (ROOT / name).exists(), name
    assert ".env" in (ROOT / ".gitignore").read_text(encoding="utf8").split()
    for line in (ROOT / ".env.example").read_text(encoding="utf8").splitlines():
        if not line.startswith("#") and "KEY=" in line:
            assert line.split("=", 1)[1] == "", line
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    if tracked:  # not a Git checkout (e.g. a zip download): nothing to check
        assert ".env" not in tracked
