"""Turns the two public datasets into the small files in eval/external/.

Usage: python scripts/prepare_public_data.py <folder with ml14_clean.csv and ridham.csv>

  ml14_clean.csv  indic_test_suite_clean.csv from anmolshrivastav/scam_ham_india_14_languages (MIT)
  ridham.csv      data/synthetic_audited.csv from Ridham115/indian-scam-sms-synthetic-audited (CC BY 4.0)

Both are fixed halves: `dev` is used to choose settings, `test` only for reported results.
The split is by a hash of the text, so it never changes and no row is in both.
"""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "evaluation" / "external"
# Their scam labels that match one of our scripts. The rest (OTP theft, unknown) have no single script.
SCRIPT = {"fake_kyc": "kyc", "lottery": "lottery", "courier_customs": "parcel", "job_offer": "job",
          "electricity_bill": "power", "loan_offer": "loan"}


def rows(path):
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf8").lstrip("\ufeff"))))


def write(name, items):
    seen, out = set(), []
    for item in items:
        if item["text"] in seen:
            continue
        seen.add(item["text"])
        item["split"] = "dev" if int(hashlib.sha1(item["text"].encode()).hexdigest(), 16) % 2 else "test"
        out.append(item)
    with open(OUT / name, "w", encoding="utf8", newline="\n") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in out)
    print(name, len(out), "rows,", sum(x["split"] == "test" for x in out), "in test")


if __name__ == "__main__":
    src = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    write("messages_14_languages.jsonl",
          [{"text": r["text"], "lang": r["language"], "scam": r["label"] == "scam"} for r in rows(src / "ml14_clean.csv")])
    write("lookalikes_7_styles.jsonl",
          [{"text": r["text"], "lang": r["language"], "scam": r["label"] == "scam", "script": SCRIPT.get(r["scam_type"])}
           for r in rows(src / "ridham.csv")])
