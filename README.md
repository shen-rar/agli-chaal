# अगली चाल · Agli Chaal

**Know the caller's next line before they say it.**

You are on a call that feels wrong. Type what the caller has said so far, in your own language. Agli Chaal finds which scam the call is following and how far along it is. Then it shows you **the caller's next line and what to do about it**, before they say it.

Built for the BharatGen Embeddathon 2026. The only AI model in it is **Param 2 Embedding**.

**[Try it live: agli-chaal.vercel.app](https://agli-chaal.vercel.app/?demo=1&lang=hi)** · **[Watch the 2-minute demo video](https://drive.google.com/file/d/1mu3dgK2hJLcutQ2jufd3G_jnrvVDyziC/view?usp=sharing)** · [Pitch slides (PDF)](https://drive.google.com/file/d/11oIkTUbBYzx_5IFl9uqUKxu7ynBcqsoW/view?usp=sharing)

## For judges: check it in five minutes

1. Open the live site, <https://agli-chaal.vercel.app>, or install and start it (below). The eight examples and the "They just said this" taps work at once, with no model and no network.
2. Open `http://localhost:8000/?demo=1&lang=hi`, press **अभी यही कहा** (They just said this) a few times, then change the language at the top.
3. Press the Malayalam example. Our library has no Malayalam in it, and it still finds the script.
4. Open **How it worked this out** at the bottom of a result to see Param 2's similarity numbers.
5. Type a new sentence. This needs Param 2 running: the open weights on your machine, or the Embeddathon API while it is open (see "To type your own sentences").
6. Check the numbers: `python evaluation/run.py` recomputes every result from the Param 2 vectors saved in `evaluation/.cache.npz`, with no model call. The answers are in [docs/EVALUATION.md](docs/EVALUATION.md), and what it returned for every test query is in [evaluation/outputs/](evaluation/outputs).

| Rule | How this project meets it |
| --- | --- |
| Param 2 Embedding is the only AI model | Only [`src/app/param2.py`](src/app/param2.py) calls a model. A test fails if another model library appears in the app. |
| README lists every model call | See "Every model call" below. `/api/model-calls` lists the calls made while it runs. |
| Evaluation folder | [`evaluation/`](evaluation): the test queries, what the product returned for each one ([`outputs/`](evaluation/outputs)), and the accuracy results ([`results.json`](evaluation/results.json), [docs/EVALUATION.md](docs/EVALUATION.md)): 31 scam and 16 genuine call stories in 15 languages and Hinglish, and two public test sets. Compared with word matching (no AI). |
| At least two languages | Input in any language Param 2 reads, measured in 15 and Hinglish. Display in English, Hindi, Tamil, Telugu, Bengali and Marathi. |
| Finds and shows content, writes nothing | Every line on screen is stored in [`src/data/`](src/data). |
| Credit for libraries and data | See "Credits". |
| No API key in the code | The key is read from `.env`, which Git ignores. [`.env.example`](.env.example) has the names only, and a test fails if `.env` is ever committed. |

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

## Who it is for

People in India who get a call that feels wrong, and the family member sitting next to them: older parents, first-time smartphone users, students and anyone who is told "this is the police". It also suits bank and helpline staff who talk to someone in the middle of such a call.

## Languages tested

- **Input, measured in the evaluation (15 languages and Hinglish):** Assamese, Bengali, English, Gujarati, Hindi, Kannada, Kashmiri, Malayalam, Marathi, Nepali, Odia, Punjabi, Tamil, Telugu, Urdu, and Hindi written in Latin letters (Hinglish). The library is written in six of them, so the rest test languages it has never seen. Results by language are in [docs/EVALUATION.md](docs/EVALUATION.md).
- **Display:** English, Hindi, Tamil, Telugu, Bengali and Marathi.

## Try it

You need Python 3.12 or newer.

```bash
git clone <this repo>
cd agli-chaal
python -m venv .venv
.venv/Scripts/activate          # Windows. On macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
cd src
python -m app.server
```

Open <http://localhost:8000>. The eight examples and all the taps work at once, because their Param 2 vectors are saved in this repository.

**To type your own sentences**, the app needs to run Param 2 in one of two ways:

| | How |
| --- | --- |
| On your machine | Accept the terms on the [model page](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B), run `hf auth login`, then `pip install -r requirements-model.txt`. The first start downloads 3.2 GB. It uses an NVIDIA GPU if there is one, and otherwise the processor. To force it, set `PARAM2_BACKEND=local`. We checked it on 17 December: for Hindi, English and Malayalam sentences the local vectors matched the API's (cosine similarity 1.0000). On a laptop processor that was busy with another job, loading the model and the first reading took about three minutes. |
| Through the API | Copy `.env.example` to `.env` and fill in `PARAM2_API_KEY` (the name `BHARATGEN_API_KEY` also works). Never commit that file. This is how we ran the evaluation. The API is for the event only. |

**The live site** at <https://agli-chaal.vercel.app> runs this same code on Vercel, with no model and no API key (`src/main.py` sets `PARAM2_BACKEND=saved`). The eight examples, the taps, all six display languages and "How it worked this out" work there. Typing a new sentence needs Param 2, which a public server cannot hold (the event's key is for our team only, and the open weights need 3 GB of memory), so there the page says it cannot read new text and points to the examples. To type your own sentences, run it on your machine as above.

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

Embeddings alone answer "which move does this sentence look like?" A call is a series of sentences, so [`src/app/engine.py`](src/app/engine.py) scores the whole series:

- Each script is a small left-to-right hidden Markov model. The next move is likeliest, skipping ahead costs something, and going back costs a lot.
- The evidence for each step is Param 2's similarity between your sentence and the phrases for that move.
- Any sentence may be beside the point ("I was very scared") without breaking the path.
- A rival explanation competes with all ten scripts: that this is a genuine bank, courier or police call. Below a set level of evidence the app says it found no script.

In our tests this did **not** improve the guess of the next move: the last sentence alone does as well. It does help to tell scam calls from genuine ones, because evidence adds up over the call. [The evaluation](docs/EVALUATION.md) has both results.

This is arithmetic with five settings, all chosen on separate development data. It is not a second AI model. Nothing on the page is generated: every line is written in [`src/data/`](src/data) and looked up.

## Every model call

Only [`src/app/param2.py`](src/app/param2.py) talks to a model, and the model is always Param 2 Embedding: `bharatgenai/Param2-Embedding-1.4B` when run on your machine, or `param2-embedding` on the Embeddathon API, which is how we ran it.

| When | What is sent to Param 2 | Kind | Where |
| --- | --- | --- | --- |
| Once, before release | Library phrases and ordinary-call phrases | passage | `src/scripts/build_vectors.py` |
| Once, before release | The eight example texts | query | `src/scripts/build_vectors.py` |
| When the app starts | The word "नमस्ते", to load the model | query | `Param2.warm_up` |
| When the app starts, only if `src/data/vectors.npz` is missing or older than `src/data/*.yaml` | Library phrases | passage | `Engine.__init__` |
| When you press "Show the next move" | Your sentences from this call | query | `Engine.similarities` |
| When we test | Public and simulated test sentences | query | `evaluation/common.py` (`CachedParam2`) |

No other model is used: no language model, no re-ranker, no speech, no translation, no second embedder. A test fails if one appears in the app code. While the app runs, `/api/model-calls` lists the calls it has made, without the text.

We used an AI coding assistant to help write code, the library lines and the test stories, which the rules allow. It is not part of the product.

## Results

<!-- results:start (written by evaluation/run.py) -->
| System | Next move is the one shown | Next move is in the first two | Right script after one sentence |
| --- | --- | --- | --- |
| **Agli Chaal (Param 2 + script order)** | 73% (63 to 81) | 91% (84 to 95) | 97% (84 to 99) |
| Param 2, last sentence only, no script order | 74% (64 to 82) | shows one only | 97% (84 to 99) |
| Param 2 + script order, English-only library | 69% (59 to 78) | 89% (81 to 94) | 97% (84 to 99) |
| Word matching (TF-IDF) + script order, no AI | 31% (22 to 41) | 42% (32 to 52) | 52% (35 to 68) |

| Next move right on the first guess | Languages in our library | Languages and spellings not in our library |
| --- | --- | --- |
| **Agli Chaal (Param 2 + script order)** | 67% (53 to 79) | 78% (64 to 87) |
| Word matching + script order, no AI | 52% (38 to 66) | 9% (4 to 21) |

| Test set | System | Separation (1 is perfect, 0.5 is a coin toss) | Scams noticed | Genuine messages questioned | Genuine messages called a scam |
| --- | --- | --- | --- | --- | --- |
| SMS-style messages, 14 languages | Agli Chaal | 0.884 | 69% (64 to 74) | 9% (7 to 13) | 2% (1 to 4) |
| SMS-style messages, 14 languages | Word matching | 0.505 | 29% (24 to 33) | 13% (10 to 16) | 4% (3 to 7) |
| Look-alike set, 7 writing styles | Agli Chaal | 0.843 | 67% (62 to 71) | 13% (10 to 17) | 4% (3 to 7) |
| Look-alike set, 7 writing styles | Word matching | 0.764 | 25% (21 to 29) | 4% (3 to 7) | 2% (1 to 4) |

3 of 16 genuine call stories were questioned or flagged. A new sentence takes 1821 ms through the Embeddathon API, network included. Ranges are 95% intervals.
<!-- results:end -->

The full report, with results by language and what the numbers do not show, is in [docs/EVALUATION.md](docs/EVALUATION.md).

To measure it again:

```bash
python src/scripts/build_vectors.py   # only after changing src/data/*.yaml
python evaluation/tune.py             # chooses the five settings, on development data
python evaluation/run.py              # writes docs/EVALUATION.md, the tables above and evaluation/outputs/
pytest                            # needs no model
```

The evaluation needs Param 2 vectors for about 7,000 short texts. They are saved in `evaluation/.cache.npz`, so `python evaluation/run.py` repeats our results without calling the model. Only new or changed texts are sent to Param 2.

## What is real and what is not

| | |
| --- | --- |
| Real | Scam steps, taken from government alerts and news reports (each script lists its sources). Official warnings, copied word for word. Param 2 reading your text. |
| Simulated | The callers' exact words, the call stories in `evaluation/calls.yaml`, and both public test sets, whose authors say they are synthetic. |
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
src/app/        param2.py (the model), engine.py (the sequence), library.py, server.py
src/data/       scripts, counter-moves, ordinary calls, official notices, saved vectors, settings
src/web/        the page: plain HTML, CSS and JavaScript, no build step
src/scripts/    builds the vectors; prepares the public data
src/main.py     entry point for the live site on Vercel (vercel.json, .vercelignore)
evaluation/     test queries, outputs for every query, results, tuning and report writer
tests/          18 tests that need no model
docs/           the evaluation report and a screenshot
extra/          slides, one-page summary and the demo video
```

## Credits

- **Param 2 Embedding** by BharatGen, Apache 2.0.
- **Official warnings** in `data/notices.json` are quoted from the Press Information Bureau (Ministry of Home Affairs), the Reserve Bank of India and SEBI, each with its link. They stay the property of their issuers.
- **Test data:** [scam_ham_india_14_languages](https://huggingface.co/datasets/anmolshrivastav/scam_ham_india_14_languages) by anmolshrivastav (MIT), and [indian-scam-sms-synthetic-audited](https://huggingface.co/datasets/Ridham115/indian-scam-sms-synthetic-audited) by Ridham115 (CC BY 4.0). We kept the text, split it in half and mapped the labels to our scripts.
- **Fonts:** Anek by Ek Type and Noto Nastaliq Urdu by Google, both SIL Open Font Licence 1.1.
- **Hosting:** Vercel (free plan).
- **Libraries:** FastAPI, Uvicorn, NumPy, PyYAML, HTTPX, PyTorch, Transformers, pytest.

Code and scam library: [MIT](LICENSE).

**In an emergency in India: call 1930 for cyber fraud, or 112. Report at [cybercrime.gov.in](https://cybercrime.gov.in).**
