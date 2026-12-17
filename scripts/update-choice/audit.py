"""Independent arithmetic and topic order check against pinned public records."""

import ast
import hashlib
import json
import math
import re
import sys
from itertools import combinations
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq

from ten import shards


def ordering(left, right):
    def ranks(order):
        return {x: i for i, x in enumerate(order)}

    a, b = ranks(left), ranks(right)
    dot = aa = bb = 0
    for x, y in combinations(a.keys() | b.keys(), 2):

        def direction(indices, x=x, y=y):
            delta = indices.get(x, math.inf) - indices.get(y, math.inf)
            return int(delta > 0) - int(delta < 0)

        i, j = direction(a), direction(b)
        dot += i * j
        aa += i * i
        bb += j * j
    return (1 + dot / math.sqrt(aa * bb)) / 2 if aa * bb else 0.0


def load(paths):
    tasks = {}
    for path in paths:
        for item in pq.read_table(path, columns=["probing_questions"]).to_pylist():
            for category, qs in ast.literal_eval(item["probing_questions"]).items():
                for q in qs:
                    key = (category, q["question"])
                    tasks.setdefault(key, []).append(q)
    return tasks


def audit(results, paths):
    rows = [
        json.loads(line)
        for line in (results / "results.jsonl").read_text().splitlines()
    ]
    summary = json.loads((results / "summary.json").read_text())
    assert len({r["questionId"] for r in rows}) == len(rows) == summary["questions"]
    assert all(
        math.isclose(
            mean(r["score"] for r in rows if r["category"] == cat), data["mean"]
        )
        for cat, data in summary["categories"].items()
    )
    assert math.isclose(mean(r["score"] for r in rows), summary["microAverage"])
    tasks = load(paths)
    copy = []
    reverse = []
    ordinal = 0
    count = 0
    for r in rows:
        judge = r["judge"]
        if judge["method"] == "rubric":
            scores = []
            for item in judge["items"]:
                if "rawScore" in item:
                    value = item["rawScore"]
                    assert item["score"] == (
                        1 if value >= 0.75 else 0.5 if value >= 0.25 else 0
                    )
                scores.append(item["score"])
            check = mean(scores)
        else:
            assert r["category"] == "event_ordering"
            ref = judge["reference"]
            check = ordering(ref, judge["answer"])
            count += 1
            q = tasks[(r["category"], r["question"])]
            if len(q) == 1 and q[0].get("ordering_tested") == ref:
                offered = q[0]["ordering_tested"]
                ordinal += int(
                    all(
                        re.match(r"^\s*\d+(?:st|nd|rd|th)\b", s, re.IGNORECASE)
                        for s in offered
                    )
                )
                copy.append(ordering(ref, offered))
                reverse.append(ordering(ref, list(reversed(offered))))
        assert math.isclose(check, r["score"], abs_tol=1e-10), r["questionId"]
    return {
        "sha256": hashlib.sha256((results / "results.jsonl").read_bytes()).hexdigest(),
        "n": len(rows),
        "mean": summary["microAverage"],
        "full_credit": sum(math.isclose(r["score"], 1) for r in rows),
        "event_ordering": count,
        "identical_order": len(copy),
        "ordinal_prefix_all": ordinal,
        "copy": mean(copy),
        "reverse": mean(reverse),
        "category": {k: v["mean"] for k, v in summary["categories"].items()},
    }


if __name__ == "__main__":
    repo, small, regular, large = map(Path, sys.argv[1:])
    paths = {
        "100k": [small],
        "500k": [regular / "500K/data.parquet"],
        "1m": [regular / "1M/data.parquet"],
        "10m": list(shards(large)),
    }
    out = {k: audit(repo / "beam" / "results" / k, v) for k, v in paths.items()}
    print(json.dumps(out, indent=2))
