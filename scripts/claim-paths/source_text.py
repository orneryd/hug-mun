"""Materialize user text and blind queries in the exact previous pools."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from discover import inputs, sha
from specialist_extract import fictional


def pools(s, notes, old):
    locks = {r["scope"]: r["sha256"] for r in csv_rows(notes / "find-prior/seal.csv")}
    for scope, docs, blind, _ in inputs(s, notes):
        path = old / "rank" / (scope + ".json")
        assert sha(path) == locks.pop(scope)
        ranked = json.loads(path.read_text())
        for r, q in zip(ranked, blind, strict=True):
            assert r["seed"] == q["ranks"]
        yield scope, docs, blind, ranked
    assert not locks


if __name__ == "__main__":
    s, notes, old, out = map(Path, sys.argv[1:])
    with (out / "texts.jsonl").open("x") as f:

        def add(scope, k, t):
            print(json.dumps([scope, k, t], ensure_ascii=False), file=f)

        for scope, docs, blind, ranked in pools(s, notes, old):
            for k in sorted({k for r in ranked for k in r["pool"]}):
                add(scope, k, docs[k][2][:2200])
            for i, q in enumerate(blind):
                add(scope, "q" + str(i), q["question"])
            f.flush()
        for r in fictional(notes / "temporal-agreement")[0]:
            add("fiction", r["id"], r["text"])
