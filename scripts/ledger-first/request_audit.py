"""Paired audit after packet freeze. Never feeds the importer or ranking."""

import sys
from pathlib import Path

from clauses import csv_rows
from competing_audit import interval
from measure import save, sha
from partial_audit import verify_panel, verify_selection
from request_trial import ARMS

PAIRS = [
    ("fields", "both"),
    ("pool", "both"),
    ("fields", "split"),
    ("pool", "split"),
    ("fields", "display"),
    ("fields", "third"),
    ("display", "third"),
    ("split", "split_display"),
    ("split_display", "both"),
    ("split", "both"),
    ("third", "both"),
]


def compare(rows, metrics, notes, file, arms=ARMS, pairs=PAIRS):
    items = list(rows)
    summary = []
    tests = []
    for metric in metrics:
        groups = {
            a: {
                r["name"]: float(r[metric])
                for r in items
                if r["arm"] == a and r[metric] != ""
            }
            for a in arms
        }
        for a, values in groups.items():
            summary.append(
                {
                    "metric": metric,
                    "arm": a,
                    "n": len(values),
                    "total": sum(values.values()),
                }
            )
        for a, b in pairs:
            tests.append(
                {
                    "metric": metric,
                    "baseline": a,
                    "arm": b,
                    "delta": sum(groups[b].values()) - sum(groups[a].values()),
                    **interval(groups[a], groups[b]),
                }
            )
    save(notes / file, summary)
    save(notes / ("paired-" + file), tests)


def search(lab, prior, base, notes):
    rows = verify_selection(lab, prior, base, notes, ARMS)
    v = {(r["name"], r["arm"]): r for r in rows}
    old = notes.parent / "temporal-partial"
    for r in csv_rows(old / "alternatives.csv"):
        if r["arm"] == "partial":
            assert r["pairs"] == v[r["name"], "third"]["pairs"]
    for n, a in v:
        if a != "pool":
            continue
        for control, display, extra in [
            ("fields", "display", "third"),
            ("split", "split_display", "both"),
        ]:
            base_pairs = v[n, control]["pairs"].split()
            assert v[n, display]["pairs"].split() == base_pairs
            top = v[n, extra]["pairs"].split()
            assert len(top) <= 3 and top[: min(2, len(base_pairs))] == base_pairs[:2]
            if base_pairs == top:
                assert v[n, extra]["packet"] == v[n, display]["packet"]
    compare(
        rows, ["complete", "all_dates", "top_one", "top_three"], notes, "search.csv"
    )
    save(notes / "inventory.csv", list(csv_rows(lab / "inventory.csv")))
    (notes / "request-axioms.txt").write_bytes(
        (lab / "build/request-axioms.txt").read_bytes()
    )


def score(lab, prior, base, overlay, notes):
    data = verify_panel(lab, prior, base, overlay, notes, ARMS)
    metrics = ["original", "corrected"]
    compare(data["grades.csv"].values(), metrics, notes, "panel.csv")
    panel = data["temporal.csv"]
    compare(panel.values(), metrics, notes, "reader.csv")
    v = {(r["name"], r["arm"]): r for r in csv_rows(notes / "selection.csv")}
    old = notes.parent / "temporal-partial"
    nine = {
        r["name"]
        for r in csv_rows(old / "losses.csv")
        if r["loss"] and "question" in (r["first"] + r["second"])
    }
    assert len(nine) == 9
    trace = []
    for a, b in PAIRS:
        for n, arm in panel:
            if arm != a:
                continue
            x, y = panel[n, a], panel[n, b]
            if x["packet"] == y["packet"]:
                assert x == y | {"arm": a}
                continue
            u, w = v[n, a], v[n, b]
            trace.append(
                {
                    "name": n,
                    "baseline": a,
                    "arm": b,
                    "prior_loss": int(n in nine),
                    "first_changed": int(
                        u["pairs"].split()[:1] != w["pairs"].split()[:1]
                    ),
                    **{k: float(y[k]) - float(x[k]) for k in metrics},
                    **{
                        k: int(w[k]) - int(u[k]) if u[k] else ""
                        for k in ("top_one", "top_three")
                    },
                }
            )
    save(notes / "deltas.csv", trace)
    save(
        notes / "nine.csv",
        [
            v[n, a] | {k: panel[n, a][k] for k in metrics}
            for n in sorted(nine)
            for a in ARMS
        ],
    )
    save(
        notes / "hashes.csv",
        [
            {"path": p, "sha256": sha(lab / p)}
            for p in [
                "selection.csv",
                "inventory.csv",
                "patterns.json",
                "coverage.csv",
                "temporal.csv",
                "grades.csv",
                *[a + "/packets.json" for a in ARMS],
            ]
        ],
    )


if __name__ == "__main__":
    {"search": search, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
