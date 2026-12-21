"""Apply the same predicate parser to all fictional observations before scoring."""

import csv
import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "action-rows"))
from extract import frames


def run(notes, out):
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    with (notes / "temporal-agreement/reports.csv").open() as f:
        data = {r["id"]: list(frames(nlp(r["text"]))) for r in csv.DictReader(f)}
    assert len(data) == 20
    (out / "fiction.json").write_text(json.dumps(data))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
