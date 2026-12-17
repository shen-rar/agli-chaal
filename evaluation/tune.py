"""Chooses the five settings on development data only. Run before evaluation/run.py.

    python evaluation/tune.py

The call stories in calls.yaml are never looked at here.
"""
import sys
from dataclasses import replace

import numpy as np
from common import CachedParam2, Engine, Library, Settings, WordMatch, auc, public_rows

SURE_FALSE_ALARMS, MAYBE_FALSE_ALARMS = 0.02, 0.08  # share of genuine dev messages we accept at each level


def tune(encoder, library, log=print):
    rows = public_rows("dev")
    engine = Engine(library, encoder, Settings())
    encoder.encode([e["text"] for r in rows for e in r["events"]], "query")
    encoder.save()
    labels = np.array([r["scam"] for r in rows])
    # The floor is a similarity, so its sensible range depends on the encoder. Take it from the data.
    sims, ordinary = engine.similarities([r["events"][0]["text"] for r in rows])
    floors = np.quantile(np.maximum(sims.max(1), ordinary), [0.0, 0.05, 0.2, 0.4, 0.6])
    best = None
    for temperature in (0.01, 0.02, 0.03, 0.045, 0.07, 0.1):
        for floor in floors:
            engine.settings = replace(Settings(), temperature=temperature, floor=round(float(floor), 3))
            out = [engine.read(r["events"]) for r in rows]
            scores = np.array([o["evidence"] for o in out])
            typed = [(o["candidates"][0]["script"], r["script"]) for o, r in zip(out, rows) if r.get("script")]
            right = np.mean([a == b for a, b in typed])
            separation = auc(scores, labels)
            goal = separation + right
            log(f"temperature {temperature:<6} floor {floor:.3f}  separation {separation:.3f}  right script {right:.3f}")
            if best is None or goal > best[0]:
                genuine = np.sort(scores[~labels])[::-1]
                sure = genuine[int(SURE_FALSE_ALARMS * len(genuine))]
                maybe = genuine[int(MAYBE_FALSE_ALARMS * len(genuine))]
                best = (goal, replace(engine.settings, sure=round(float(sure) + 0.01, 2), maybe=round(float(maybe) + 0.01, 2)))
    return best[1]


if __name__ == "__main__":
    library = Library()
    encoder = WordMatch([p.text for p in library.phrases]) if "--baseline" in sys.argv else CachedParam2()
    settings = tune(encoder, library)
    print(settings)
    if "--baseline" not in sys.argv:
        settings.save()
        print("Saved to data/settings.json")
