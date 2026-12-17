"""Reproduce all comparisons offline from the auditable, per-question score tables."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
from summary import CATS, SIZES, load, summarize

METHODS = ["keyword", "dense", "hybrid", "events", "timeline"]
PAIRS = [
    ("keyword", "hybrid"),
    ("keyword", "dense"),
    ("dense", "hybrid"),
    ("hybrid", "events"),
    ("events", "timeline"),
    ("keyword", "events"),
    ("keyword", "timeline"),
    ("hybrid", "timeline"),
]
KEY = ("split", "conversation", "category", "question")


def key(r):
    return tuple(r[k] for k in KEY)


def comparison(keys, delta):
    """Resample whole conversations within split. Each conversation has equal weight."""
    assert len(keys) == len(delta)
    buckets = {}
    for i, (size, conv, _, _) in enumerate(keys):
        buckets.setdefault(size, {}).setdefault(conv, []).append(i)
    rng = np.random.default_rng(20261217)
    draws = np.zeros(10000)
    for group in buckets.values():
        a = np.array([delta[indices].sum() for indices in group.values()])
        draws += rng.choice(a, size=(len(draws), len(a))).sum(axis=1)
    low, high = np.quantile(draws * 100 / len(keys), [0.025, 0.975])
    wins = int(np.count_nonzero(delta > 1e-10))
    losses = int(np.count_nonzero(delta < -1e-10))
    return {
        "n": len(keys),
        "delta_pp": round(float(delta.mean() * 100), 4),
        "low": round(float(low), 3),
        "high": round(float(high), 3),
        "wins": wins,
        "ties": len(keys) - wins - losses,
        "losses": losses,
    }


def analyze(folder):
    data = {}
    for method in METHODS:
        path = folder.parent / "beam-full" if method == "keyword" else folder / method
        rows = load(path / "scores.csv")
        assert summarize(rows) == json.loads((path / "summary.json").read_text())
        data[method] = {key(r): r for r in rows}
    keys = list(data["keyword"])
    assert all(set(d) == set(keys) for d in data.values())
    result = []
    for a, b in PAIRS:
        for group in ["combined", *SIZES, *CATS]:
            cases = [k for k in keys if group in ("combined", k[0], k[2])]
            scores = np.array([[data[t][k]["score"] for k in cases] for t in (a, b)])
            result.append(
                {
                    "from": a,
                    "to": b,
                    "group": group,
                    "from_percent": round(float(scores[0].mean() * 100), 4),
                    "to_percent": round(float(scores[1].mean() * 100), 4),
                    **comparison(cases, scores[1] - scores[0]),
                    "same_prompt": sum(
                        data[a][k]["prompt_sha"] == data[b][k]["prompt_sha"]
                        for k in cases
                    ),
                }
            )
    return result


def save(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    save(Path(sys.argv[2]), analyze(Path(sys.argv[1])))
