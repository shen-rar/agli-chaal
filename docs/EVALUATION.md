# How well does it work?

This file is written by `python evaluation/run.py`. No number here was typed by hand. Ranges in brackets are 95% Wilson intervals.

## The short version

- **Predicting the caller's next move:** 73% (63 to 81) right on the first guess and 91% (84 to 95) within two guesses, over 91 moments in 31 call stories in 15 languages and writing styles.
- **What the AI adds:** the same method with word matching in place of Param 2 gets 31% (22 to 41) on the first guess.
- **Languages the library has never seen:** 78% (64 to 87) right, against 9% (4 to 21) for word matching.
- **What did not help:** following the script order does not beat simply taking the last sentence (74% (64 to 82)) at naming the next move. Hearing the whole call does help in telling scams from genuine calls. See "What the sequence step is for".
- **False alarms:** 3 of 16 genuine call stories were questioned or flagged (`g-bank-branch` (unsure), `g-power` (match), `g-job` (unsure)). "Match" means the app was sure, and wrong.
- **Speed:** a new sentence takes 1821 ms (median, worst 31093 ms) through the Embeddathon API, network included.

## Test 1: can it call the next move?

Each call story is a victim telling us what happened, one event at a time. After every event we ask for the next move and compare it with what the caller did next. A prediction only counts if the scam script is right as well. Nothing in this set was used to choose settings.

| System | Next move is the one shown | Next move is in the first two | Right script after one sentence |
| --- | --- | --- | --- |
| **Agli Chaal (Param 2 + script order)** | 73% (63 to 81) | 91% (84 to 95) | 97% (84 to 99) |
| Param 2, last sentence only, no script order | 74% (64 to 82) | shows one only | 97% (84 to 99) |
| Param 2 + script order, English-only library | 69% (59 to 78) | 89% (81 to 94) | 97% (84 to 99) |
| Word matching (TF-IDF) + script order, no AI | 31% (22 to 41) | 42% (32 to 52) | 52% (35 to 68) |

The library is written in 6 languages: English, Hindi, Tamil, Telugu, Bengali and Marathi. The calls also come in 9 others (Kannada, Malayalam, Gujarati, Punjabi, Urdu, Odia, Assamese, Nepali, and Hindi typed in English letters). This is where a multilingual model should earn its place:

| Next move right on the first guess | Languages in our library | Languages and spellings not in our library |
| --- | --- | --- |
| **Agli Chaal (Param 2 + script order)** | 67% (53 to 79) | 78% (64 to 87) |
| Word matching + script order, no AI | 52% (38 to 66) | 9% (4 to 21) |

### What the sequence step is for

We expected the order of events to improve the guess of the next move. On these stories it did not: the last sentence is usually enough, because each one describes a single clear step. What the sequence step does is add up evidence over the call. This is scam against genuine, judged on the whole call or on its last sentence only:

| Judged on | Separation | Scam calls missed | Genuine calls questioned |
| --- | --- | --- | --- |
| The whole call | 0.998 | 0 of 31 | 3 of 16 |
| The last sentence only | 0.966 | 2 of 31 | 3 of 16 |

It also lets a tap count as a certain step, and lets a sentence that is beside the point be skipped. We have not measured those two separately.

By how much has been heard so far (Agli Chaal, first guess):

| Things heard | Right |
| --- | --- |
| 1 | 68% (50 to 81) |
| 2 | 77% (59 to 88) |
| 3 | 77% (57 to 90) |
| 4 or more | 62% (31 to 86) |

By language (small numbers, so read the ranges):

| Language | Right | Moments |
| --- | --- | --- |
| Hindi | 70% (40 to 89) | 10 |
| Telugu | 56% (27 to 81) | 9 |
| English | 62% (31 to 86) | 8 |
| Hinglish | 75% (41 to 93) | 8 |
| Tamil | 71% (36 to 92) | 7 |
| Kannada | 71% (36 to 92) | 7 |
| Malayalam | 67% (30 to 90) | 6 |
| Urdu | 67% (30 to 90) | 6 |
| Gujarati | 100% (61 to 100) | 6 |
| Marathi | 83% (44 to 97) | 6 |
| Bengali | 67% (30 to 90) | 6 |
| Punjabi | 100% (57 to 100) | 5 |
| Nepali | 67% (21 to 94) | 3 |
| Assamese | 50% (9 to 91) | 2 |
| Odia | 100% (34 to 100) | 2 |

Call stories that follow a real reported case (sources are in `evaluation/calls.yaml`): 62% (41 to 79) of 21 moments.

Every sentence also has a correct move of its own. With the whole call heard, 97% (92 to 99) of sentences were placed on exactly the right move.

Most misses are steps that this caller skipped: the wanted move is then the second one on the page. Where it goes wrong: 20 times right script, wrong step, 5 times script not recognised. The full list is under `misses` in `evaluation/results.json`.

## Test 2: does it stay quiet on genuine messages?

Two public datasets that we did not write. The second one is built to be hard: its genuine messages look like scams on purpose. We used half of each to choose settings and report only the other half.

| Test set | System | Separation (1 is perfect, 0.5 is a coin toss) | Scams noticed | Genuine messages questioned | Genuine messages called a scam |
| --- | --- | --- | --- | --- | --- |
| SMS-style messages, 14 languages | Agli Chaal | 0.884 | 69% (64 to 74) | 9% (7 to 13) | 2% (1 to 4) |
| SMS-style messages, 14 languages | Word matching | 0.505 | 29% (24 to 33) | 13% (10 to 16) | 4% (3 to 7) |
| Look-alike set, 7 writing styles | Agli Chaal | 0.843 | 67% (62 to 71) | 13% (10 to 17) | 4% (3 to 7) |
| Look-alike set, 7 writing styles | Word matching | 0.764 | 25% (21 to 29) | 4% (3 to 7) | 2% (1 to 4) |

Right script for the scam messages that name a type (341 messages): 75% (71 to 80) with Param 2, 66% (61 to 71) with word matching.

By language, first dataset:

| Language | Scams noticed | Genuine messages questioned |
| --- | --- | --- |
| Assamese | 74% (54 to 87) | 0% (0 to 12) |
| Bengali | 90% (71 to 97) | 20% (8 to 42) |
| English | 60% (42 to 75) | 6% (2 to 20) |
| Gujarati | 68% (49 to 82) | 18% (7 to 39) |
| Hindi | 64% (46 to 79) | 0% (0 to 14) |
| Hinglish | 65% (46 to 81) | 20% (9 to 39) |
| Kannada | 74% (55 to 87) | 11% (4 to 28) |
| Kashmiri | 70% (52 to 84) | 0% (0 to 12) |
| Malayalam | 67% (49 to 81) | 11% (4 to 28) |
| Marathi | 65% (45 to 81) | 12% (4 to 29) |
| Odia | 61% (41 to 78) | 3% (1 to 17) |
| Punjabi | 74% (55 to 87) | 23% (11 to 42) |
| Tamil | 85% (64 to 95) | 10% (3 to 29) |
| Telugu | 57% (39 to 73) | 3% (1 to 16) |

These are single messages, while the product is made for a call that unfolds. Many of them are scams that have no script in our library, so "noticed" is not expected to reach 100%.

## How it was set up

- Model: `bharatgenai/Param2-Embedding-1.4B`, 1024 of 2048 dimensions, the default retrieval instruction on user sentences and none on library phrases.
- Five settings, chosen on the development half of the public data by `evaluation/tune.py`: temperature 0.01, floor 0.573, skip 0.7, sure 7.21, maybe 2.4. The "sure" level allows 2% of genuine development messages and the "maybe" level 8%.
- We ran the whole test twice. After the first run, the Bengali example on our own page was misread, because people say "current" for electricity and the library had only the formal word. We added four everyday phrases for that one move and ran everything again. We wrote them from that example, not from a test sentence, and we did not change anything to remove the false alarms the first run had shown us.
- The word-matching baseline went through the same tuning on the same data.

## What these numbers do not show

- **The call stories are simulated.** We wrote 31 scam stories and 16 genuine ones with an AI coding assistant, 6 of them following news reports. We wrote the library too, so the two share an idea of how a scam goes. Real calls will be messier and the real score is likely to be lower.
- **The public messages are synthetic**, according to their authors. No real victim's message was used.
- **No native speaker has checked the test sentences yet.** A weak score in a language can be a weak sentence.
- **8 languages the model supports have no test at all here:** Sanskrit, Sindhi, Konkani, Maithili, Bodo, Dogri, Manipuri, Santali. The app accepts them, but we make no claim about them.
- **Nobody under pressure has used it.** We measured the matching, not whether it stops a payment.
