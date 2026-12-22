"""Use the frozen spaCy implementation on exactly the same units as ACE."""

import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "action-rows"))
from extract import frames


def run(out):
    parser = en_core_web_sm.load(disable=["ner"])
    assert (spacy.__version__, parser.meta["version"]) == ("3.7.5", "3.7.1")
    inputs = json.loads((out / "units.json").read_text())
    rows = []
    for s, doc in zip(inputs, parser.pipe(inputs, batch_size=32), strict=True):
        assert s == doc.text
        rows.append([list(frames(doc))])
    (out / "spacy.json").write_text(json.dumps(rows))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
