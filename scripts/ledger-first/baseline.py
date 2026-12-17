"""Require matching ingestion, question inputs and controls across engine revisions."""

import csv
import sys
from pathlib import Path

from measure import save
from reader import cases, digest, load


def compare(root, base, hybrid, old, new):
    assert (
        load(old / "structured.json")["passed"]
        == load(new / "structured.json")["passed"]
    )
    assert (
        load(old / "structured.json")["example"]
        == load(new / "structured.json")["example"]
    )
    with (old / "datasets.csv").open() as f, (new / "datasets.csv").open() as g:
        a, b = list(csv.DictReader(f)), list(csv.DictReader(g))
        assert len(a) == len(b) == 100
        for x, y in zip(a, b, strict=True):
            x.pop("reads_sha")
            y.pop("reads_sha")
            assert x == y
    old_payloads = list(cases(root, base, hybrid))
    new_payloads = list(cases(root / "release", base, hybrid))
    for (name, _, _, q, ev), (name2, _, _, q2, ev2) in zip(
        old_payloads, new_payloads, strict=True
    ):
        assert (name, q) == (name2, q2)
        if digest(ev) != digest(ev2):
            print("mock input changed", name)
    rows = []
    for meta in a:
        key = meta["key"]
        x, y = [
            load(p / "runs" / key / "result.json") for p in [root, root / "release"]
        ]
        for arm in ["24", "96"]:
            changes = []
            for before, after in zip(x, y, strict=True):
                left = {tuple(r) for r in before[arm]}
                right = {tuple(r) for r in after[arm]}
                assert len(left) == len(right)
                changes.append(len(left - right))
            rows.append(
                {
                    "key": key,
                    "arm": arm,
                    "queries": len(changes),
                    "changed": sum(i > 0 for i in changes),
                    "lost": sum(changes),
                    "max_lost": max(changes),
                }
            )
    save(new / "release-diff.csv", rows)
    print("changed out of 4000", sum(x["changed"] for x in rows))


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
