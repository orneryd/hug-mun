"""Parse whole source turns containing temporal conjunctions. No rubric or request."""

import csv
import json
import re
import sys
from pathlib import Path

import en_core_web_sm
import spacy

MARK = re.compile(r"\b(?:before|after)\b", re.IGNORECASE)


def cues(doc):
    pairs = []
    for token in doc:
        if token.lower_ not in {"before", "after"} or token.dep_ != "mark":
            continue
        sub = token.head
        main = sub.head
        if (
            sub.dep_ != "advcl"
            or sub.pos_ != "VERB"
            or main.pos_ != "VERB"
            or main == sub
        ):
            continue
        left, right = (main, sub) if token.lower_ == "before" else (sub, main)
        pairs.append(
            [
                left.idx,
                right.idx,
                token.idx,
                token.idx + len(token),
                token.lower_,
                left.tag_,
                right.tag_,
            ]
        )
    return pairs


def run(s, notes, out):
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    files = sorted((s / "clause-paths-v1/graph/input").glob("*.json"))
    assert len(files) == 100

    def inputs():
        for path in files:
            for r in json.loads(path.read_text())["reports"]:
                if MARK.search(r["text"]):
                    yield r["text"], (path.stem, r["id"])
        with (notes / "temporal-agreement/reports.csv").open() as f:
            for r in csv.DictReader(f):
                yield r["text"], ("fiction", r["id"])
        for i, t in enumerate(
            [
                "I left after I paid.",
                "Before I paid, I arrived.",
                "I plan to leave after I pay.",
                "I never left after I paid.",
                "I left before noon.",
            ]
        ):
            yield t, ("test", str(i))

    with (out / "syntax.jsonl").open("x") as f:
        for i, (doc, key) in enumerate(
            nlp.pipe(inputs(), as_tuples=True, batch_size=32), 1
        ):
            print(json.dumps([*key, cues(doc)]), file=f)
            if i % 1000 == 0:
                print(i, flush=True)
        print("total", i, flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
