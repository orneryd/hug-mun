"""Evaluate the sealed packet policies and pair observations by conversation."""

import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np
from clauses import csv_rows
from guided_events_score import evaluate
from intact import ARMS, STUDY
from layout_reader import SEED, SPLITS
from measure import save
from session_gap_score import breakdown


def paired(pairs):
    # Denominators vary by conversation because some reports have no usable citations.
    grouped = defaultdict(lambda: [0, 0])
    for name, (before, after) in pairs.items():
        cell = grouped[name.rsplit("-", 1)[0]]
        cell[0] += after - before
        cell[1] += 1
    rng = np.random.default_rng(SEED)
    samples = np.zeros((10000, 2))
    for split in SPLITS:
        rows = np.array(
            [grouped[k] for k in sorted(grouped) if k.startswith(split + "-")]
        )
        assert len(rows) > 0
        draws = rng.integers(len(rows), size=(len(samples), len(rows)))
        samples += rows[draws].sum(axis=1)
    assert (samples[:, 1] > 0).all()
    lo, hi = np.quantile(samples[:, 0] / samples[:, 1], [0.025, 0.975])
    wins = sum(b > a for a, b in pairs.values())
    losses = sum(b < a for a, b in pairs.values())
    return {
        "cases": len(pairs),
        "wins": wins,
        "ties": len(pairs) - wins - losses,
        "losses": losses,
        "delta": sum(b - a for a, b in pairs.values()) / len(pairs),
        "low": lo,
        "high": hi,
    }


def audit(out, old):
    breakdown(out, ARMS)
    rows = list(csv_rows(out / "evidence.csv"))
    for filename in ("ordering.csv", "evidence.csv"):

        def control(p, file=filename):
            return [r for r in csv_rows(p / file) if r["method"] in ARMS[:2]]

        assert control(out) == control(old)
    by_arm = {
        m: {r["name"]: r for r in rows if r["method"] == m and r["status"] == "valid"}
        for m in ARMS
    }
    base = by_arm["both_pages"]
    assert len(base) == 1444
    results = []
    for m, table in by_arm.items():
        assert table.keys() == base.keys()
        for metric in ("present", "full"):
            pairs = {
                k: (v[metric] == v["refs"], table[k][metric] == v["refs"])
                for k, v in base.items()
            }
            results.append({"method": m, "metric": metric, **paired(pairs)})
    save(out / "paired.csv", results)
    allocation = list(csv_rows(out / "allocation.csv"))
    stats = []
    for m in ARMS[1:]:
        group = [r for r in allocation if r["method"] == m]
        assert len(group) == 2000
        stats.append(
            {
                "method": m,
                **{
                    key: mean(int(r[key]) for r in group)
                    for key in ("clipped", "completed", "new", "chars")
                },
            }
        )
    save(out / "means.csv", stats)


if __name__ == "__main__":
    s, notes, base, packets, old, out = map(Path, sys.argv[1:])
    evaluate(
        s,
        notes,
        base,
        packets,
        out,
        study=STUDY,
        arms=ARMS,
        comparisons=(
            ("both_pages", "finish"),
            ("both_pages", "weave"),
            ("both_pages", "linked"),
            ("weave", "linked"),
        ),
    )
    audit(out, old)
