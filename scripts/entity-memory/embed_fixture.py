"""Run only with an approved local BGE-M3 endpoint and fictional inputs."""

import csv
import json
import sys
from pathlib import Path

from embed import embed


def prepare(s, notes, out):
    with (notes / "source-traces/filter.csv").open() as f:
        ids = [r["source"] for r in csv.DictReader(f) if not r["parent"]]
    rows = {
        k: t for k, _, t in json.loads((s / "source-traces-v1/masked.json").read_text())
    }
    assert len(ids) == len(set(ids)) == 18
    response = embed([rows[k] for k in ids])
    with (out / "police-vectors.json").open("x") as f:
        json.dump(dict(zip(ids, response, strict=True)), f)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
