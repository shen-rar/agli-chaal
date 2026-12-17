# Evaluation

Everything a judge needs to check how well Agli Chaal works. Run `python evaluation/run.py` from the repository root to redo it all. The Param 2 vectors for every test text are saved in `.cache.npz`, so this needs no model and no network.

| What | Where |
| --- | --- |
| **Test queries** | [`calls.yaml`](calls.yaml): 31 scam call stories and 16 genuine ones, in 15 languages and Hinglish (simulated; 6 follow reported cases, with links). [`external/`](external): the test half of two public datasets, 1,531 messages. |
| **What the product returned, per query** | [`outputs/call_stories.csv`](outputs/call_stories.csv): 91 moments in scam calls, with the next move expected and the next moves Agli Chaal showed. [`outputs/genuine_calls.csv`](outputs/genuine_calls.csv): 16 genuine calls. [`outputs/public_messages.csv`](outputs/public_messages.csv): 1,531 public messages. Every row also shows what word matching (no AI) returned. |
| **Accuracy results** | [`results.json`](results.json) (all numbers) and [`../docs/EVALUATION.md`](../docs/EVALUATION.md) (the report, with 95% intervals, results by language, and what the numbers do not show). |
| **How the settings were chosen** | [`tune.py`](tune.py), on the development half of the public data only. |
| Code | [`run.py`](run.py) runs the tests, [`outputs.py`](outputs.py) writes the CSV files, [`report.py`](report.py) writes the report, [`common.py`](common.py) holds the shared pieces and the word-matching baseline. |

The CSV files open in Excel or Google Sheets. `True` in a `right` column means the product got that query right.

Headline: the next move was right on the first guess for 66 of 91 moments (73%) with Param 2, and 28 of 91 (31%) with word matching. 3 of 16 genuine calls were questioned. The call stories are simulated: we wrote them and the library, so expect lower scores on real calls.
