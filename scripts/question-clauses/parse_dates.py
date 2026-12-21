"""Freeze token dependencies for source sentences containing dates. No question plans."""

import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy


def parse(sentences):
    model = en_core_web_sm.load(disable=["ner"])
    assert model.meta["version"] == "3.7.1"
    print("spacy", spacy.__version__, model.meta["version"], len(sentences), flush=True)
    for s, d in zip(sentences, model.pipe(sentences, batch_size=64), strict=True):
        assert s == d.text
        yield [[t.idx, t.text, t.lemma_, t.tag_, t.dep_, t.head.i] for t in d]


if __name__ == "__main__":
    prior, out = map(Path, sys.argv[1:])
    inputs = sorted((prior / "typed").glob("*.json"))
    assert len(inputs) == 100
    sentences = sorted(
        {r[6] for p in inputs for r in json.loads(p.read_text()) if r[1] == "date"}
    )
    with (out / "tokens.jsonl").open("x") as dst:
        for s, ts in zip(sentences, parse(sentences), strict=True):
            print(json.dumps([s, ts]), file=dst)
