"""Reproduce descriptive outcomes and paired conversation bootstrap intervals."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def interval(items):
    # Each row is (conversation, numerator change, denominator).
    grouped = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for key, diff, n in items:
        x = grouped[key.split("-")[0]][key]
        x[0] += diff
        x[1] += n
    rng = np.random.default_rng(20261217)
    resampled = np.zeros((10000, 2))
    for name in sorted(grouped):
        data = np.array(list(grouped[name].values()))
        resampled += data[rng.integers(0, len(data), size=(10000, len(data)))].sum(
            axis=1
        )
    return [
        round(float(v), 2)
        for v in np.percentile(100 * resampled[:, 0] / resampled[:, 1], [2.5, 97.5])
    ]


def paired(rows, control, arm):
    def group(method):
        return {
            (r["key"], r["index"]): r
            for r in rows
            if r["arm"] == method and r["status"] == "valid"
        }

    a, b = group(control), group(arm)
    assert a.keys() == b.keys()
    pairs = [(a[k], b[k]) for k in a]
    stats = [
        (x["key"], int(y["hit"]) - int(x["hit"]), int(x["groups"])) for x, y in pairs
    ]
    return {
        "questions": len(pairs),
        "groups": sum(t[2] for t in stats),
        "hit": sum(int(y["hit"]) for x, y in pairs),
        "complete": sum(y["hit"] == y["groups"] for x, y in pairs),
        "changed": sum(y["evidence_sha"] != x["evidence_sha"] for x, y in pairs),
        "better": sum(t[1] > 0 for t in stats),
        "worse": sum(t[1] < 0 for t in stats),
        "change": sum(t[1] for t in stats),
        "interval_pp": interval(stats),
        "mean_chars": round(sum(int(y["chars"]) for x, y in pairs) / len(pairs), 1),
    }


def summary(folder):
    is_trial = (folder / "queries.csv").exists()
    results = {}
    if is_trial:
        rows = read(folder / "queries.csv")
        ref = "control"
        methods = ["names", "dates", "numbers", "preserve", "expand", "combined"]
    else:
        rows = read(folder / "coverage.csv")
        for r in rows:
            r.update(hit=r["low"], task=r["category"])
        ref = "hybrid"
        methods = ["24", "96"]
        mock = read(folder / "mock.csv")
        assert len(mock) == 64 and all(
            r["reader_stop"] == r["judge_stop"] == "stop"
            and r["credit"] in ("0.0", "0.5", "1.0")
            for r in mock
        )
        scores = {r["name"].rsplit("-", 1)[0]: {} for r in mock}
        for r in mock:
            scores[r["name"].rsplit("-", 1)[0]][r["arm"]] = float(r["credit"])
        diff = [
            (k.rsplit("-", 1)[0], v["events"] - v["hybrid"], 1)
            for k, v in scores.items()
        ]
        results["mock"] = {
            "pairs": len(diff),
            "wins": sum(t[1] > 0 for t in diff),
            "losses": sum(t[1] < 0 for t in diff),
            "interval_pp": interval(diff),
        }
    for task in ("event_ordering", "knowledge_update"):
        sub = [r for r in rows if r["task"] == task]
        results[task] = {arm: paired(sub, ref, arm) for arm in [ref, *methods]}
        if is_trial:
            results[task]["expansion_after_preservation"] = paired(
                sub, "preserve", "combined"
            )
            for arm in methods:
                candidates = [
                    r for r in sub if r["arm"] == arm and r["status"] == "valid"
                ]
                results[task][arm]["affected"] = {
                    field: sum(int(r[field]) > 0 for r in candidates)
                    for field in ["extra", "indexed", "in_cited_text", "in_cited_index"]
                }
    (folder / "summary.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    summary(Path(sys.argv[1]))
