# अगली चाल · Agli Chaal

**Know the caller's next line before they say it.**

You are on a call that feels wrong. Type what the caller has said so far, in your own language. Agli Chaal finds which scam the call is following and how far along it is. Then it shows you **the caller's next line and what to do about it**, before they say it.

Built for the BharatGen Embeddathon 2026. The only AI model in it is **Param 2 Embedding**.

![The scoresheet after two events in Hindi](docs/screenshot.png)

## The problem

In the three financial years to March 2026, Indians filed over 53.8 lakh cyber fraud complaints and reported over ₹56,087 crore lost. About ₹206 crore has been refunded ([Government of India, 22 July 2026](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2287674)). Once the money has gone, very little comes back, so the time to help is during the call.

Warning people that "this may be a scam" is hard to act on when a uniformed "officer" is on video saying that hanging up is a crime. But these callers work from a script. If a stranger's app tells you the next line, and the caller then says it, the spell breaks.

## What it does

1. **You tell it what happened**, one sentence per event, in any Indian language or English, in any script.
2. **It finds your place in the script.** It knows 10 scams and 53 moves, such as digital arrest, fake KYC, task jobs and "your son is in custody".
3. **It shows the next move**, in six display languages, with one thing to do.
4. **If the caller says it, tap "They just said this."** The sheet moves on. No typing and no model call.
5. **If it is an ordinary call, it says so**, and shows no script.

Each sheet also shows the government's own warning, in the official translation where one exists, a button to call 1930, and a message to send to your family.

## Try it

You need Python 3.12 or newer.

```bash
git clone <this repo>
cd agli-chaal
python -m venv .venv
.venv/Scripts/activate          # Windows. On macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.server
```

Open <http://localhost:8000>. The seven examples and all the taps work at once, because their Param 2 vectors are saved in this repository.

**To type your own sentences**, the app needs to run Param 2 in one of two ways:

| | How |
| --- | --- |
| On your machine | Accept the terms on the [model page](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B), run `hf auth login`, then `pip install -r requirements-model.txt`. The first start downloads 3.2 GB. It uses an NVIDIA GPU if there is one, and otherwise the processor. |
| Through the API | Copy `.env.example` to `.env` and fill in `PARAM2_API_KEY` and `PARAM2_API_BASE`. Never commit that file. |

**A two-minute tour:** open `http://localhost:8000/?demo=1&lang=hi`, read the yellow block, press the dark button twice, then change the language at the top. Open "How it worked this out" at the bottom to see Param 2's numbers.

## How it works

```mermaid
flowchart LR
  A["What you typed"] --> B["Split into events<br/>(plain rules)"]
  B --> C["Param 2 Embedding<br/>1 vector per event"]
  L["Our library: 53 moves<br/>in 6 languages<br/>(vectors saved in advance)"] --> D
  O["Ordinary calls<br/>(vectors saved in advance)"] --> D
  C --> D["Similarity grid<br/>events × moves"]
  D --> E["Sequence aligner<br/>(plain arithmetic)"]
  E --> F["Which script, which move,<br/>what comes next"]
  F --> G["Written lines and<br/>counter-moves from the library"]
```

Embeddings alone answer "which move does this sentence look like?" That is not enough: "he asked for my card number" appears in several scams. So [`app/engine.py`](app/engine.py) scores whole sequences:

- Each script is a small left-to-right hidden Markov model. The next move is likeliest, skipping ahead costs something, and going back costs a lot.
- The evidence for each step is Param 2's similarity between your sentence and the phrases for that move.
- Any sentence may be beside the point ("I was very scared") without breaking the path.
- A rival explanation competes with all ten scripts: that this is a genuine bank, courier or police call. Below a set level of evidence the app says it found no script.

This is arithmetic with five settings, all chosen on separate development data. It is not a second AI model. Nothing on the page is generated: every line is written in [`data/`](data) and looked up.

## Every model call

Only [`app/param2.py`](app/param2.py) talks to a model, and the model is always `bharatgenai/Param2-Embedding-1.4B`.

| When | What is sent to Param 2 | Kind | Where |
| --- | --- | --- | --- |
| Once, before release | Library phrases and ordinary-call phrases | passage | `scripts/build_vectors.py` |
| Once, before release | The seven example texts | query | `scripts/build_vectors.py` |
| When the app starts | The word "नमस्ते", to load the model | query | `Param2.warm_up` |
| When you press "Show the next move" | Your sentences from this call | query | `Engine.similarities` |
| When we test | Public and simulated test sentences | query | `eval/` |

No other model is used: no language model, no re-ranker, no speech, no translation, no second embedder. A test fails if one appears in the app code. While the app runs, `/api/model-calls` lists the calls it has made, without the text.

We used an AI coding assistant to help write code, the library lines and the test stories, which the rules allow. It is not part of the product.

## Results

<!-- results:start -->
Not measured yet. Run `python eval/run.py`.
<!-- results:end -->

The full report, with results by language and what the numbers do not show, is in [docs/EVALUATION.md](docs/EVALUATION.md).

To measure it again:

```bash
python scripts/build_vectors.py   # only after changing data/*.yaml
python eval/tune.py               # chooses the five settings, on development data
python eval/run.py                # writes docs/EVALUATION.md and the tables above
pytest                            # needs no model
```

## What is real and what is not

| | |
| --- | --- |
| Real | Scam steps, taken from government alerts and news reports (each script lists its sources). Official warnings, copied word for word. Param 2 running on your text. |
| Simulated | The callers' exact words, the call stories in `eval/calls.yaml`, and both public test sets, whose authors say they are synthetic. |
| Not done | No test with real victims, no user study, and no endorsement by I4C, RBI, SEBI or any bank. |

## Limits

- **It can be wrong.** "No script found" does not mean a call is safe, and the page says so. New scams need a new entry in the library.
- **The wording needs native speakers.** The lines in all six languages were drafted with an AI assistant. See the note in `docs/EVALUATION.md`.
- **Typing in the middle of a call is hard.** It may suit a family member listening in, or the minutes after a call, better than the person on the phone.
- **Some languages are untested.** The evaluation lists them.
- **A scammer could read our library too.** Changing the script costs them effort, and changing our library is one file.

## Privacy

There is no account, database or analytics. Your sentences are held in the open page and sent to the server to be read. The server does not save or log them. With the API backend they also go to the Param 2 API. Fonts are served from this repository, and the page loads nothing from other sites.

## What comes next

1. Native-speaker review of every line, starting with Hindi, Tamil and Telugu.
2. A short test with families: does seeing the next line make someone hang up sooner?
3. Display languages for all 22 scheduled languages. Param 2 already reads them, so only our lines need translating.
4. A small phone app that keeps everything on the device or on a local server.

## Repository

```
app/       param2.py (the model), engine.py (the sequence), library.py, server.py
data/      scripts, counter-moves, ordinary calls, official notices, saved vectors, settings
web/       the page: plain HTML, CSS and JavaScript, no build step
eval/      test data, tuning, evaluation, report writer
scripts/   builds the vectors; prepares the public data
tests/     17 tests that need no model
docs/      the evaluation report
```

## Credits

- **Param 2 Embedding** by BharatGen, Apache 2.0.
- **Official warnings** in `data/notices.json` are quoted from the Press Information Bureau (Ministry of Home Affairs), the Reserve Bank of India and SEBI, each with its link. They stay the property of their issuers.
- **Test data:** [scam_ham_india_14_languages](https://huggingface.co/datasets/anmolshrivastav/scam_ham_india_14_languages) by anmolshrivastav (MIT), and [indian-scam-sms-synthetic-audited](https://huggingface.co/datasets/Ridham115/indian-scam-sms-synthetic-audited) by Ridham115 (CC BY 4.0). We kept the text, split it in half and mapped the labels to our scripts.
- **Fonts:** Anek by Ek Type and Noto Nastaliq Urdu by Google, both SIL Open Font Licence 1.1.
- **Libraries:** FastAPI, Uvicorn, NumPy, PyYAML, HTTPX, PyTorch, Transformers, pytest.

Code and scam library: [MIT](LICENSE).

**In an emergency in India: call 1930 for cyber fraud, or 112. Report at [cybercrime.gov.in](https://cybercrime.gov.in).**
