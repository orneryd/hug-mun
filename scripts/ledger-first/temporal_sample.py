"""Blind current-report inspection and reproducible comparison."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import save
from reader import digest, load


def sample(lab):
    pool = []
    for p in (lab / "rules").glob("*.json"):
        if not p.stem[:1].isdigit():
            continue
        rows = [r for r in load(p) if r["review"]]
        if rows:
            r = min(rows, key=lambda x: digest([p.stem, x["turn"]]))
            pool.append((digest(p.stem), p.stem, r))
    return sorted(pool)[:24]


if __name__ == "__main__":
    lab, out = map(Path, sys.argv[1:3])
    subset = sample(lab)
    if len(sys.argv) == 3:
        for i, (_, key, r) in enumerate(subset):
            print(i, digest([key, r["turn"]])[:12], r["literal"], repr(r["text"]))
    else:
        rows = list(csv_rows(out / "inspection.csv"))
        assert len(rows) == len(subset) == 24
        for x, (_, key, r) in zip(rows, subset, strict=True):
            assert x["prefix"] == digest([key, r["turn"]])[:12]
            for arm in sys.argv[3:]:
                (item,) = [
                    j
                    for j in load(lab / arm / (key + ".json"))
                    if j["turn"] == r["turn"]
                ]
                assert item["review"] and item["text"] == r["text"]
                x[arm] = item["role"]
        save(lab / "role-check.csv", rows)
