"""Exploratory: compare exact prior extraction with independent plate labels."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from host import graph
from ordinary_reports import table


def run(s, out, model):
    directory = out / (model.stem + "-typed")
    directory.mkdir()
    fields = {
        (r["stage"], r["id"]): r["pattern"]
        for r in json.loads(
            (s / "evidence-stop-v1/native/control/fiction/slots.json").read_text()
        )
    }
    records = []
    for path in sorted((out / "fiction").glob("fiction-*.json")):
        item = json.loads(path.read_text())
        _, stage, source = path.stem.split("-")
        item["fields"] = {k: fields[stage, k] for k, *_ in item["rows"]}
        target = directory / path.name
        target.write_text(json.dumps(item))
        with graph(out, model, target) as query:
            resp = query(0, "copy")
            if resp.get("held"):
                assert "text" not in resp
                records.append([stage, source, resp])
                continue
            assert (
                resp["reads"] == 3
                and resp["id"] == source
                and resp["pattern"] == fields[stage, source]
            )
            assert resp["text"] == f'Status "{resp["pattern"]}" ["{source}"]\n'
            records.append([stage, source, resp])
    assert len(records) == 54
    (out / (model.stem + "-typed.json")).write_text(json.dumps(records))


def grade(root, out, model):
    labels = table(root / "routes-key.csv")
    stats = defaultdict(Counter)
    for stage, src, d in json.loads((out / (model.stem + "-typed.json")).read_text()):
        stats[stage].update(
            n=1,
            held=int(d.get("held", False)),
            correct=d.get("pattern") == labels[src]["pattern"],
            cited=d.get("id") == src,
            reads=d.get("reads", 0),
        )
    with (out / (model.stem + "-typed.csv")).open("w") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["stage", "n", "held", "correct", "cited", "reads"],
            lineterminator="\n",
        )
        w.writeheader()
        for stage, c in sorted(stats.items()):
            w.writerow({"stage": stage, **c})


if __name__ == "__main__":
    {"run": run, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
