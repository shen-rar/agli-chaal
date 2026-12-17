"""Turns evaluation/results.json into docs/EVALUATION.md and the results block in README.md.

    python evaluation/report.py      (evaluation/run.py calls this for you)
"""
import json
import re
from pathlib import Path

from common import HERE, calls, interval

from app.library import LANGUAGES

ROOT = HERE.parent
LANG = {"hi": "Hindi", "te": "Telugu", "en": "English", "ta": "Tamil", "ml": "Malayalam", "kn": "Kannada", "pa": "Punjabi",
        "ur": "Urdu", "hi-Latn": "Hinglish", "hinglish": "Hinglish", "gu": "Gujarati", "as": "Assamese", "mr": "Marathi",
        "bn": "Bengali", "or": "Odia", "ne": "Nepali", "sa": "Sanskrit", "sd": "Sindhi", "kok": "Konkani", "mai": "Maithili"}


def pct(a, b):
    lo, hi = interval(a, b)
    return f"{100 * a / b:.0f}% ({lo:.0f} to {hi:.0f})" if b else "n/a"


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows)])


def next_move_table(s):
    names = [("param2", "**Agli Chaal (Param 2 + script order)**"), ("param2_no_sequence", "Param 2, last sentence only, no script order"),
             ("param2_english_index", "Param 2 + script order, English-only library"), ("words", "Word matching (TF-IDF) + script order, no AI")]
    return table(["System", "Next move is the one shown", "Next move is in the first two", "Right script after one sentence"],
                 [[n, pct(c["next1"], c["n"]), pct(c["next2"], c["n"]) if k != "param2_no_sequence" else "shows one only",
                   pct(c["script_first"], c["calls"])] for k, n in names for c in [s[k]["calls"]]])


def reach_table(s):
    """Languages the library is written in, against languages it has never seen."""
    def total(by_language, known):
        pairs = [v for k, v in by_language.items() if (k in LANGUAGES) == known]
        return pct(sum(a for a, _ in pairs), sum(b for _, b in pairs))
    return table(["Next move right on the first guess", "Languages in our library", "Languages and spellings not in our library"],
                 [[n, total(s[k]["calls"]["by_language"], True), total(s[k]["calls"]["by_language"], False)]
                  for k, n in (("param2", "**Agli Chaal (Param 2 + script order)**"), ("words", "Word matching + script order, no AI"))])


def reach(s, system):
    pairs = [v for k, v in s[system]["calls"]["by_language"].items() if k not in LANGUAGES]
    return pct(sum(a for a, _ in pairs), sum(b for _, b in pairs))


def detection_table(s):
    rows = []
    for source, label in (("messages_14_languages", "SMS-style messages, 14 languages"), ("lookalikes_7_styles", "Look-alike set, 7 writing styles")):
        for k, n in (("param2", "Agli Chaal"), ("words", "Word matching")):
            d = s[k]["public"]["by_source"][source]
            rows.append([label, n, f"{d['separation']:.3f}", pct(d["flagged"], d["scam"]), pct(d["false"], d["genuine"]), pct(d["false_sure"], d["genuine"])])
    return table(["Test set", "System", "Separation (1 is perfect, 0.5 is a coin toss)", "Scams noticed", "Genuine messages questioned",
                  "Genuine messages called a scam"], rows)


def write(r):
    s = r["systems"]
    p, w = s["param2"], s["words"]
    c, d = p["calls"], p["public"]
    g = c["genuine"]
    story, whole = calls(), p["whole_call"]
    langs = len({x["lang"] for x in story["scam"]})
    speed = r.get("speed_ms")
    via = "through the Embeddathon API, network included" if speed and speed["via"] == "api" else "on our laptop"
    flagged = ", ".join(f"`{i}` ({st})" for i, st in g["flagged"]) or "none"
    misses = {}
    for m in c["misses"]:
        why = "script not recognised" if not m["shown"] else "right script, wrong step"
        misses[why] = misses.get(why, 0) + 1
    settings = r["settings"]

    doc = f"""# How well does it work?

This file is written by `python evaluation/run.py`. No number here was typed by hand. Ranges in brackets are 95% Wilson intervals.

## The short version

- **Predicting the caller's next move:** {pct(c['next1'], c['n'])} right on the first guess and {pct(c['next2'], c['n'])} within two guesses, over {c['n']} moments in {c['calls']} call stories in {langs} languages and writing styles.
- **What the AI adds:** the same method with word matching in place of Param 2 gets {pct(s['words']['calls']['next1'], c['n'])} on the first guess.
- **Languages the library has never seen:** {reach(s, 'param2')} right, against {reach(s, 'words')} for word matching.
- **What did not help:** following the script order does not beat simply taking the last sentence ({pct(s['param2_no_sequence']['calls']['next1'], c['n'])}) at naming the next move. Hearing the whole call does help in telling scams from genuine calls. See "What the sequence step is for".
- **False alarms:** {len(g['flagged'])} of {g['n']} genuine call stories were questioned or flagged ({flagged}). "Match" means the app was sure, and wrong.
{f"- **Speed:** a new sentence takes {speed['median']} ms (median, worst {speed['worst']} ms) {via}." if speed else ""}

## Test 1: can it call the next move?

Each call story is a victim telling us what happened, one event at a time. After every event we ask for the next move and compare it with what the caller did next. A prediction only counts if the scam script is right as well. Nothing in this set was used to choose settings.

{next_move_table(s)}

The library is written in {len(LANGUAGES)} languages: English, Hindi, Tamil, Telugu, Bengali and Marathi. The calls also come in {langs - len(LANGUAGES)} others (Kannada, Malayalam, Gujarati, Punjabi, Urdu, Odia, Assamese, Nepali, and Hindi typed in English letters). This is where a multilingual model should earn its place:

{reach_table(s)}

### What the sequence step is for

We expected the order of events to improve the guess of the next move. On these stories it did not: the last sentence is usually enough, because each one describes a single clear step. What the sequence step does is add up evidence over the call. This is scam against genuine, judged on the whole call or on its last sentence only:

{table(["Judged on", "Separation", "Scam calls missed", "Genuine calls questioned"], [[n, f"{whole[k]['separation']:.3f}", f"{whole[k]['missed']} of {whole[k]['scam']}", f"{whole[k]['false']} of {whole[k]['genuine']}"] for k, n in (("whole", "The whole call"), ("last", "The last sentence only"))])}

It also lets a tap count as a certain step, and lets a sentence that is beside the point be skipped. We have not measured those two separately.

By how much has been heard so far (Agli Chaal, first guess):

{table(["Things heard", "Right"], [[("4 or more" if k == "4" else k), pct(*v)] for k, v in sorted(c['by_heard'].items())])}

By language (small numbers, so read the ranges):

{table(["Language", "Right", "Moments"], [[LANG.get(k, k), pct(*v), v[1]] for k, v in sorted(c['by_language'].items(), key=lambda x: -x[1][1])])}

Call stories that follow a real reported case (sources are in `evaluation/calls.yaml`): {pct(*c['reported'])} of {c['reported'][1]} moments.

Every sentence also has a correct move of its own. With the whole call heard, {pct(c['placed'], c['events'])} of sentences were placed on exactly the right move.

Most misses are steps that this caller skipped: the wanted move is then the second one on the page. Where it goes wrong: {', '.join(f'{v} times {k}' for k, v in misses.items()) or 'no misses'}. The full list is under `misses` in `evaluation/results.json`.

## Test 2: does it stay quiet on genuine messages?

Two public datasets that we did not write. The second one is built to be hard: its genuine messages look like scams on purpose. We used half of each to choose settings and report only the other half.

{detection_table(s)}

Right script for the scam messages that name a type ({d['script']['n']} messages): {pct(d['script']['right'], d['script']['n'])} with Param 2, {pct(w['public']['script']['right'], w['public']['script']['n'])} with word matching.

By language, first dataset:

{table(["Language", "Scams noticed", "Genuine messages questioned"], [[LANG.get(k, k), pct(v['flagged'], v['scam']), pct(v['false'], v['genuine'])] for k, v in d['by_language'].items()])}

These are single messages, while the product is made for a call that unfolds. Many of them are scams that have no script in our library, so "noticed" is not expected to reach 100%.

## How it was set up

- Model: `bharatgenai/Param2-Embedding-1.4B`, 1024 of 2048 dimensions, the default retrieval instruction on user sentences and none on library phrases.
- Five settings, chosen on the development half of the public data by `evaluation/tune.py`: {', '.join(f'{k} {v}' for k, v in settings.items())}. The "sure" level allows 2% of genuine development messages and the "maybe" level 8%.
- We ran the whole test twice. After the first run, the Bengali example on our own page was misread, because people say "current" for electricity and the library had only the formal word. We added four everyday phrases for that one move and ran everything again. We wrote them from that example, not from a test sentence, and we did not change anything to remove the false alarms the first run had shown us.
- The word-matching baseline went through the same tuning on the same data.

## What these numbers do not show

- **The call stories are simulated.** We wrote {c['calls']} scam stories and {g['n']} genuine ones with an AI coding assistant, {sum(bool(x.get('reported')) for x in story['scam'])} of them following news reports. We wrote the library too, so the two share an idea of how a scam goes. Real calls will be messier and the real score is likely to be lower.
- **The public messages are synthetic**, according to their authors. No real victim's message was used.
- **No native speaker has checked the test sentences yet.** A weak score in a language can be a weak sentence.
- **{len(UNTESTED)} languages the model supports have no test at all here:** {", ".join(UNTESTED)}. The app accepts them, but we make no claim about them.
- **Nobody under pressure has used it.** We measured the matching, not whether it stops a payment.
"""
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/EVALUATION.md").write_text(re.sub(r"\n{3,}", "\n\n", doc), encoding="utf8", newline="\n")

    readme = ROOT / "README.md"
    if readme.exists():
        block = f"""<!-- results:start (written by evaluation/run.py) -->
{next_move_table(s)}

{reach_table(s)}

{detection_table(s)}

{len(g['flagged'])} of {g['n']} genuine call stories were questioned or flagged.{f" A new sentence takes {speed['median']} ms {via}." if speed else ""} Ranges are 95% intervals.
<!-- results:end -->"""
        text = readme.read_text(encoding="utf8")
        readme.write_text(re.sub(r"<!-- results:start.*?results:end -->", lambda _: block, text, flags=re.S), encoding="utf8", newline="\n")


tested = {x["lang"] for x in calls()["scam"]} | {json.loads(line)["lang"] for line in (HERE / "external/messages_14_languages.jsonl").read_text(encoding="utf8").splitlines()}
UNTESTED = [n for code, n in {**LANG, "brx": "Bodo", "doi": "Dogri", "ks": "Kashmiri", "mni": "Manipuri", "sat": "Santali"}.items()
            if code not in tested and n not in tested and code not in {"hi-Latn", "hinglish"}]

if __name__ == "__main__":
    write(json.loads(Path(HERE / "results.json").read_text(encoding="utf8")))
