"""Recompute query strings independently with and without entity recognition."""

import json
import sys
from pathlib import Path

import query_trial as trial
import run_store as store


def test(root, restricted=False):
    store.load_parser()
    trial.init(root / "wordnet.zip")
    count = 0
    files = sorted((root / "trial").glob("*/result.json"))
    assert len(files) == 100
    for p in files:
        texts = json.loads((root / "questions" / (p.parent.name + ".json")).read_text())
        indexed = None
        if restricted:
            with (root / "parsed" / (p.parent.name + ".jsonl")).open() as rows:
                indexed = trial.vocabulary(json.loads(line) for line in rows)
        for doc, rich, item in zip(
            store.nlp.pipe(texts),
            trial.nlp.pipe(texts),
            json.loads(p.read_text()),
            strict=True,
        ):
            assert item["queries"]["control"] == store.terms(doc)
            assert item["queries"] == trial.variants(rich, trial.syn, indexed)
            assert set(item["queries"].values()) == set(item["hits"])
            count += 1
    assert count == 2000
    print("verified", count)


if __name__ == "__main__":
    test(Path(sys.argv[1]), sys.argv[2:] == ["--restricted"])
