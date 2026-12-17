"""Runs the whole evaluation and writes docs/EVALUATION.md, evaluation/results.json and evaluation/outputs/.

    python evaluation/run.py

Every number in the README and in EVALUATION.md comes from this file.
"""
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from common import CachedParam2, Engine, Library, Settings, WordMatch, auc, calls, public_rows
from tune import tune


def public_test(engine):
    """Independent public messages: is it a scam, and which script?"""
    rows = public_rows("test")
    out = {"by_source": {}, "by_language": {}, "script": {}}
    groups = defaultdict(list)
    for r in rows:
        o = engine.read(r["events"])
        groups[r["source"]].append((r, o))
    for source, pairs in groups.items():
        scam = [(r, o) for r, o in pairs if r["scam"]]
        genuine = [(r, o) for r, o in pairs if not r["scam"]]
        out["by_source"][source] = {
            "scam": len(scam), "genuine": len(genuine),
            "separation": auc([o["evidence"] for _, o in pairs], [r["scam"] for r, _ in pairs]),
            "flagged": sum(o["status"] != "none" for _, o in scam),
            "flagged_sure": sum(o["status"] == "match" for _, o in scam),
            "false": sum(o["status"] != "none" for _, o in genuine),
            "false_sure": sum(o["status"] == "match" for _, o in genuine),
        }
    by_lang = defaultdict(list)
    for r, o in groups["messages_14_languages"]:
        by_lang[r["lang"]].append((r, o))
    for lang, pairs in sorted(by_lang.items()):
        s = [o["status"] != "none" for r, o in pairs if r["scam"]]
        g = [o["status"] != "none" for r, o in pairs if not r["scam"]]
        out["by_language"][lang] = {"scam": len(s), "flagged": sum(s), "genuine": len(g), "false": sum(g)}
    typed = [(r["script"], o["candidates"][0]["script"]) for r, o in groups["lookalikes_7_styles"] if r.get("script")]
    out["script"] = {"n": len(typed), "right": sum(a == b for a, b in typed)}
    return out


def nearest_sentence_next(engine, texts, script):
    """The no-sequence version: match only the last sentence, then take the following move."""
    sims, _ = engine.similarities([texts[-1]])
    s, m = engine.library.moves[int(sims[0].argmax())]
    moves = engine.library.scripts[s]["moves"]
    return engine.library.scripts[s]["id"], moves[m + 1]["id"] if m + 1 < len(moves) else None


def call_test(engine, sequence=True):
    """Call stories: after hearing the first k things, is the (k+1)th predicted?"""
    r = {"n": 0, "next1": 0, "next2": 0, "script_first": 0, "calls": 0, "placed": 0, "events": 0, "flag_first": 0,
         "by_language": defaultdict(lambda: [0, 0]), "by_heard": defaultdict(lambda: [0, 0]), "reported": [0, 0], "misses": []}
    for c in calls()["scam"]:
        texts, gold = [t for t, _ in c["events"]], [m for _, m in c["events"]]
        r["calls"] += 1
        for k in range(1, len(texts) + 1):
            o = engine.read([{"text": t} for t in texts[:k]])
            top = o["candidates"][0]["script"]
            if k == 1:
                first = top if sequence else nearest_sentence_next(engine, texts[:1], None)[0]
                r["script_first"] += first == c["script"]
                r["flag_first"] += o["status"] != "none"
            if k == len(texts):
                if sequence and o["status"] != "none" and o["script"] == c["script"]:
                    r["placed"] += sum(e["move"] == g for e, g in zip(o["events"], gold))
                r["events"] += len(gold)
                continue
            if gold[k] == gold[k - 1]:
                continue
            if sequence:
                shown = [n["move"] for n in o.get("next", [])] if o.get("script") == c["script"] else []
            else:
                s, m = nearest_sentence_next(engine, texts[:k], None)
                shown = [m] if s == c["script"] else []
            hit = shown[:1] == [gold[k]]
            r["n"] += 1
            r["next1"] += hit
            r["next2"] += gold[k] in shown[:2]
            for group in (r["by_language"][c["lang"]], r["by_heard"][min(k, 4)]):
                group[0] += hit
                group[1] += 1
            if c.get("reported"):
                r["reported"][0] += hit
                r["reported"][1] += 1
            if not hit:
                r["misses"].append({"call": c["id"], "heard": k, "wanted": gold[k], "shown": shown[:2], "status": o["status"]})
    genuine = calls()["genuine"]
    quiet = [(g["id"], engine.read([{"text": t} for t in g["events"]])["status"]) for g in genuine]
    r["genuine"] = {"n": len(quiet), "flagged": [q for q in quiet if q[1] != "none"]}
    return json.loads(json.dumps(r))


def whole_call_test(engine):
    """Scam or genuine: does hearing the whole call beat judging it on its last sentence?"""
    data = calls()
    scam = [[t for t, _ in c["events"]] for c in data["scam"]]
    genuine = [g["events"] for g in data["genuine"]]
    labels = [True] * len(scam) + [False] * len(genuine)
    out = {}
    for name, part in (("whole", lambda x: x), ("last", lambda x: x[-1:])):
        read = [engine.read([{"text": t} for t in part(x)]) for x in scam + genuine]
        out[name] = {"separation": auc([o["evidence"] for o in read], labels), "scam": len(scam), "genuine": len(genuine),
                     "missed": sum(o["status"] == "none" for o, y in zip(read, labels) if y),
                     "false": sum(o["status"] != "none" for o, y in zip(read, labels) if not y)}
    return out


def main():
    full, english = Library(), Library(["en"])
    param2 = CachedParam2()
    settings = Settings.load()
    engine = Engine(full, param2, settings)

    results = {"settings": settings.__dict__, "systems": {}}
    started = time.perf_counter()
    results["systems"]["param2"] = {"public": public_test(engine), "calls": call_test(engine), "whole_call": whole_call_test(engine)}
    results["systems"]["param2_no_sequence"] = {"calls": call_test(engine, sequence=False)}
    results["systems"]["param2_english_index"] = {"calls": call_test(Engine(english, param2, settings))}
    words = WordMatch([p.text for p in full.phrases])
    word_settings = tune(words, full, log=lambda *_: None)  # the baseline gets the same tuning on the same data
    word_engine = Engine(full, words, word_settings)
    results["systems"]["words"] = {"public": public_test(word_engine), "calls": call_test(word_engine), "settings": word_settings.__dict__}
    param2.save()
    from outputs import write as write_outputs
    write_outputs(engine, word_engine)  # one row per test query: what each system returned

    # Speed of one reading with nothing remembered: one model call plus the sequence maths.
    sample = [c["events"][0][0] for c in calls()["scam"][:20]]
    live = Engine(full, param2.model, settings) if param2.model.warm_up() else None
    if live:
        laps = []
        for t in sample:
            t0 = time.perf_counter()
            live.read([{"text": t + " "}, {"text": t + " !"}])
            laps.append(1000 * (time.perf_counter() - t0))
        results["speed_ms"] = {"median": round(float(np.median(laps))), "worst": round(max(laps)), "via": param2.model.backend}
    else:  # no model now, e.g. after the API closed: keep the speed measured earlier, and say so
        old = Path(__file__).with_name("results.json")
        if old.exists() and "speed_ms" in (earlier := json.loads(old.read_text(encoding="utf8"))):
            results["speed_ms"] = {**earlier["speed_ms"], "earlier": True}
    results["seconds"] = round(time.perf_counter() - started)
    Path(__file__).with_name("results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf8", newline="\n")
    from report import write
    write(results)
    print("Wrote evaluation/results.json and docs/EVALUATION.md")


if __name__ == "__main__":
    main()
