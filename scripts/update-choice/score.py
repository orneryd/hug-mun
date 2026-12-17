"""Recompute source selection and masked numeric comparison, clustered by conversation."""

import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def paired(rows, left, right):
    # A conversation can lose one question to a missing or ambiguous annotation.
    groups = defaultdict(list)
    for row in rows:
        groups[row["case"].rsplit("-", 1)[0]].append(int(right(row)) - int(left(row)))
    clusters = [(sum(v), len(v)) for v in groups.values()]
    if not clusters:
        return None
    rng = random.Random(20261217)

    def diff(items):
        delta, n = zip(*items)
        return round(100 * sum(delta) / sum(n), 2)

    sims = sorted(diff(rng.choices(clusters, k=len(clusters))) for _ in range(10000))
    return {
        "pp": diff(clusters),
        "low": sims[249],
        "high": sims[9749],
        "clusters": len(groups),
        "gained": sum(not left(r) and right(r) for r in rows),
        "lost": sum(left(r) and not right(r) for r in rows),
    }


def choice(r, key):
    if key == "first":
        return "A"
    if key in ("latest", "cue"):
        return (r["chronological" if key == "latest" else "cues"] or "?")[-1]
    return r[key]


def hit(r, key):
    return choice(r, key) in r["updated"]


def exact(r, key, field="numbers"):
    return (
        r["numeric"] == "1"
        and r[key + "_status"] == "stop"
        and r[key + "_" + field] == r["reference"]
    )


def summarize(rows):
    ok = [r for r in rows if r["eligibility"] == "valid"]
    seen = [r for r in ok if r["updated"]]
    numeric = [r for r in rows if r["numeric"] == "1"]
    unique = [r for r in ok if r["shared"] == "0"]
    for r in rows:
        assert set(r["updated"]) <= set(r["chronological"])
        assert bool(r["reference"]) == (r["numeric"] == "1")
        for k in ("rank", "time", "point"):
            assert r[k] in list("ABCDEF?")
            assert re.fullmatch("[0-9a-f]{64}", r[k + "_sha"])
            assert exact(r, k) == bool(int(r[k + "_match"]))

    def counts(group):
        return {
            "n": len(group),
            **{
                k: sum(hit(r, k) for r in group)
                for k in ["first", "latest", "cue", "rank", "time", "db", "point"]
            },
        }

    return {
        "total": len(rows),
        "eligibility": dict(Counter(r["eligibility"] for r in rows)),
        "source": counts(ok),
        "different_ids": counts(unique),
        "retrieved": counts(seen),
        "shared": counts([r for r in ok if r["shared"] == "1"]),
        "point_delta": paired(ok, lambda r: hit(r, "time"), lambda r: hit(r, "point")),
        "source_delta": paired(ok, lambda r: hit(r, "rank"), lambda r: hit(r, "time")),
        "numeric_delta": paired(
            numeric, lambda r: exact(r, "rank"), lambda r: exact(r, "time")
        ),
        "numeric_n": len(numeric),
        "digits_visible": sum(int(r["visible"]) for r in numeric),
        "readers": {
            k: {
                "exact": sum(exact(r, k) for r in numeric),
                "split_commas": sum(exact(r, k, "split") for r in numeric),
                "grounded_exact": sum(
                    exact(r, k) and r[k + "_grounded"] == "1" for r in numeric
                ),
                "abstained": sum(r[k] == "?" for r in rows),
                "incomplete": sum(r[k + "_status"] != "stop" for r in rows),
                "input_tokens": sum(int(r[k + "_input"]) for r in rows),
                "output_tokens": sum(int(r[k + "_output"]) for r in rows),
            }
            for k in ("rank", "time", "point")
        },
    }


def report(file):
    with file.open() as f:
        rows = list(csv.DictReader(f))
    assert {r["case"] for r in rows} == {
        f"{s}-{i:02}-{j}"
        for s in ["500K", "1M", "10M"]
        for i in range(1, 11 if s == "10M" else 36)
        for j in [1, 2]
    }
    assert len(rows) == 160
    return {
        s: summarize([r for r in rows if r["case"].startswith(s + "-")])
        for s in ["500K", "1M", "10M"]
    }


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=2))
