"""Unblind frozen assessments and summarize the pair diagnostics."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from reader import load

from clock_audit import direction


def unblind(v, key, possible=False):
    def indices(side):
        vals = v[side].split()
        if possible:
            vals += v["possible_" + side].split()
        assert all(1 <= int(i) <= len(key["positions"]) for i in vals)
        return {key["positions"][int(i) - 1] for i in vals}

    a, b = indices("a"), indices("b")
    if key["flip"]:
        a, b = b, a
    first = direction({min(a)}, {min(b)}) if a and b else "missing"
    return direction(a, b), first


def run(notes, out):
    for r in csv_rows(out / "seal.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    data = csv_rows(out / "neighbors.csv")
    counter = Counter(
        r["axis"] for r in data if r["method"] == "Pair" and r["j"] == "0"
    )
    assert sum(counter.values()) == 200
    save(out / "axes.csv", [{"pattern": k, "n": v} for k, v in sorted(counter.items())])
    table = []
    for m in ("prior", "Pair", "flat", "allCited"):
        for unit in ("one", "pooled"):
            counts = Counter(r[unit] for r in data if r["method"] == m)
            assert counts.total() == 1336
            table.append(
                dict(
                    method=m,
                    window=unit,
                    **{
                        k: counts[k]
                        for k in ("forward", "reverse", "both", "shared", "missing")
                    },
                )
            )
    save(out / "counts.csv", table)
    key = load(out / "key.json")
    votes = notes / "which-clock/votes.csv"
    assert (
        sha(votes) == "9f5f07d842eb74f84c04d6bad3e52c383eedf0dc4b4d083232244c6b59e99987"
    )
    review = []
    reasons = {
        r["name"]: r["reason"] for r in csv_rows(notes / "chain-gaps/limits.csv")
    }
    for v in csv_rows(votes):
        k = key.pop(v["id"])
        source = next(
            r
            for r in data
            if r["method"] == "allCited"
            and r["name"] == k["name"]
            and int(r["j"]) == k["j"]
        )
        narrow, first = unblind(v, k)
        wide, early = unblind(v, k, True)
        review.append(
            {
                "id": v["id"],
                "name": k["name"],
                "j": k["j"],
                "stratum": reasons[k["name"]],
                "lexical": source["one"],
                "semantic": narrow,
                "first": first,
                "wider": wide,
                "wider_first": early,
                "occurrence": v["occurrence"],
            }
        )
    assert not key
    save(out / "review.csv", review)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
