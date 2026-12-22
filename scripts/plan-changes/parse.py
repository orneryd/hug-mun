"""Use the existing spaCy dependency parser. No scoring data, ranks or roles."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "action-rows"))
from extract import frames


def key(text):
    return hashlib.sha256(text.encode()).hexdigest()


def run(exports, previous, live, controls, reports, out):
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    query = set()
    for f in sorted((exports / "queries").glob("*-[0-9][0-9].json")):
        if not f.name.startswith("fiction"):
            query.update(x["text"].strip() for x in json.loads(f.read_bytes())["reads"])
    for f in [live, controls]:
        data = json.loads(f.read_bytes())
        query.update(x[3] for x in data["rows"] if x[1] == "user")
        query.update(c["question"].strip() for c in data["cases"])
    with reports.open() as f:
        for row in csv.DictReader(f):
            query.add(row["text"])
            query.add("What plate characters are stated in report " + row["id"] + " alone?")
    query.update([
        "What colors were reported near Birch for vehicles whose plate starts Q7? Is a single color certain?",
        "What color was reported near the Old Mill for a vehicle with a plate starting Q7?",
    ])
    texts = sorted(query)
    converted = {}
    for text, doc in zip(texts, nlp.pipe(texts, batch_size=32), strict=True):
        assert doc.text == text
        converted[key(text)] = list(frames(doc))
    frozen = json.loads((previous / "100K-15.json").read_bytes())
    originals = json.loads(live.read_bytes())["rows"]
    common = [(i, text) for i, role, _, text in originals if role == "user"]
    assert len(common) == 136
    assert all(converted[key(text)] == frozen[i] for i, text in common)
    out.write_text(json.dumps(converted, separators=(",", ":"), sort_keys=True))
    print(len(converted), "distinct inputs;", len(common), "identical fresh parses")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
