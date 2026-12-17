"""Writes what the product returned for every test query, one row each, to evaluation/outputs/.

    python evaluation/outputs.py      (evaluation/run.py calls this for you)

Each file shows Param 2 (the product) next to the word-matching baseline, which uses no AI.
The CSV files open in Excel and Google Sheets (UTF-8 with a byte-order mark, so Indian scripts show).
"""
import csv

from common import HERE, calls, public_rows

OUT = HERE / "outputs"


def _line(library, script_id, move_id):
    for s in library.scripts:
        if s["id"] == script_id:
            for m in s["moves"]:
                if m["id"] == move_id:
                    return m["say"]["en"]
    return ""


def _shown(o, script):
    return [n["move"] for n in o.get("next", [])] if o.get("script") == script else []


def _write(name, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def call_stories(engine, words):
    """After hearing the first k sentences of a scam call, which next move does each system show?"""
    rows = []
    for c in calls()["scam"]:
        texts, gold = [t for t, _ in c["events"]], [m for _, m in c["events"]]
        for k in range(1, len(texts)):
            if gold[k] == gold[k - 1]:
                continue
            heard = [{"text": t} for t in texts[:k]]
            o, b = engine.read(heard), words.read(heard)
            shown, base = _shown(o, c["script"]), _shown(b, c["script"])
            rows.append({
                "call": c["id"], "language": c["lang"], "follows_reported_case": "yes" if c.get("reported") else "no",
                "sentences_heard": k, "last_sentence_heard": texts[k - 1],
                "expected_script": c["script"], "expected_next_move": gold[k],
                "param2_status": o["status"], "param2_script": o.get("script") or o["candidates"][0]["script"],
                "param2_next_1": shown[0] if shown else "", "param2_next_2": shown[1] if len(shown) > 1 else "",
                "param2_next_line_shown": _line(engine.library, c["script"], shown[0]) if shown else "",
                "param2_right_first_guess": shown[:1] == [gold[k]], "param2_right_within_two": gold[k] in shown[:2],
                "words_next_1": base[0] if base else "", "words_right_first_guess": base[:1] == [gold[k]],
            })
    return rows


def genuine_calls(engine, words):
    """Ordinary calls from real organisations. The right answer is "no known script" (status none)."""
    rows = []
    for g in calls()["genuine"]:
        heard = [{"text": t} for t in g["events"]]
        o, b = engine.read(heard), words.read(heard)
        rows.append({
            "call": g["id"], "language": g.get("lang", ""), "sentences": " | ".join(g["events"]),
            "param2_status": o["status"], "param2_script": o.get("script") or "",
            "param2_right": o["status"] == "none", "words_status": b["status"], "words_right": b["status"] == "none",
        })
    return rows


def public_messages(engine, words):
    """Test half of the two public datasets: scam or not, and which script."""
    rows = []
    for r in public_rows("test"):
        o, b = engine.read(r["events"]), words.read(r["events"])
        rows.append({
            "dataset": r["source"], "language": r.get("lang", ""), "text": r["text"],
            "expected": "scam" if r["scam"] else "genuine", "expected_script": r.get("script") or "",
            "param2_status": o["status"], "param2_top_script": o["candidates"][0]["script"],
            "param2_right": (o["status"] != "none") == bool(r["scam"]),
            "words_status": b["status"], "words_right": (b["status"] != "none") == bool(r["scam"]),
        })
    return rows


def write(engine, words):
    counts = {
        "call_stories.csv": _write("call_stories.csv", call_stories(engine, words)),
        "genuine_calls.csv": _write("genuine_calls.csv", genuine_calls(engine, words)),
        "public_messages.csv": _write("public_messages.csv", public_messages(engine, words)),
    }
    print("Wrote", ", ".join(f"evaluation/outputs/{k} ({v} rows)" for k, v in counts.items()))


if __name__ == "__main__":
    from common import CachedParam2, Engine, Library, Settings, WordMatch
    from tune import tune

    full = Library()
    engine = Engine(full, CachedParam2(), Settings.load())
    words = WordMatch([p.text for p in full.phrases])
    write(engine, Engine(full, words, tune(words, full, log=lambda *_: None)))
