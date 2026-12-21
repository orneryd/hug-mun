"""Record name candidates and character positions. No question or clock inputs."""

import csv
import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy

TYPES = {
    "PERSON",
    "FAC",
    "ORG",
    "GPE",
    "LOC",
    "PRODUCT",
    "EVENT",
    "WORK_OF_ART",
    "LAW",
    "NORP",
    "LANGUAGE",
}


def run(s, notes, graph, worker, total):
    nlp = en_core_web_sm.load(enable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    assert nlp.pipe_names == ["ner"]
    files = sorted((s / "clause-paths-v1/graph/input").glob("*.json"))
    assert len(files) == 100
    dest = graph / "recognized"
    dest.mkdir(exist_ok=True)
    assert 0 <= worker < total
    # Process independent histories in a fixed, load-balanced order.
    for path in [None, *sorted(files, key=lambda path: -path.stat().st_size)][
        worker::total
    ]:
        if path:
            key = path.stem
            records = json.loads(path.read_text())["reports"]
        else:
            key = "fiction"
            with (notes / "temporal-agreement/reports.csv").open() as f:
                records = list(csv.DictReader(f))
        spans = {}
        for record, doc in zip(
            records, nlp.pipe((r["text"] for r in records), batch_size=128), strict=True
        ):
            spans[record["id"]] = [
                [e.start_char, e.end_char, e.label_]
                for e in doc.ents
                if e.label_ in TYPES
            ]
        (dest / (key + ".json")).write_text(json.dumps(spans, separators=(",", ":")))
        print(key, len(records), sum(map(len, spans.values())), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), *map(int, sys.argv[4:]))
