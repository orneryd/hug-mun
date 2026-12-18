"""Evaluate endpoint retrieval and answer credit only after the selections freeze."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from clauses import csv_rows
from competing_audit import interval
from independent_panel import ALL
from measure import save, sha
from partial_audit import verify_panel, verify_selection
from reader import load
from request_audit import compare
from resolve_audit import labels

PAIRS = [
    ("fields", "separate"),
    ("pool", "separate"),
    ("split", "separate"),
    ("split", "chain"),
    ("separate", "chain"),
    ("separate", "qualified_search"),
    ("qualified_search", "qualified_chain"),
    ("chain", "qualified_chain"),
    ("split", "qualified_chain"),
]


def audit_search(lab, prior, base, notes):
    with TemporaryDirectory(dir=lab) as tmp:
        root = Path(tmp)
        for key in [*ALL, "coverage.csv"]:
            (root / key).symlink_to(lab / key)
        (root / "selection.csv").symlink_to(lab / "joined.csv")
        rows = verify_selection(root, prior, base, notes, ALL)
    compare(
        rows,
        ["complete", "all_dates", "top_one", "top_three"],
        notes,
        "search.csv",
        ALL,
        PAIRS,
    )
    ranks = load(lab / "ranks.json")
    gold = {n: g for n, _, _, g in labels(base)}
    decisions = {}
    for variant, folder in [("primary", lab), ("revised", lab / "adjust")]:
        items = list(csv_rows(folder / "decisions.csv"))
        assert len(items) == 200
        for r in items:
            g = gold[r["name"]]
            for j, k in enumerate("ab"):
                turn = r["turn_" + k]
                r["cited_" + k] = int(int(turn) in g[j]) if turn and g else ""
        decisions[variant] = items
        save(notes / (variant + ".csv"), items)
    raw = []
    for name, g in gold.items():
        if not g or name + "A" not in ranks:
            continue
        for channel in ("lex", "dense", "rrf"):
            for method, keys in [("whole", "QQ"), ("independent", "AB")]:
                a, b = [ranks[name + k][channel] for k in keys]
                for depth in (1, 2, 5, 12, 24):
                    left = int(bool(set(a[:depth]) & g[0]))
                    right = int(bool(set(b[:depth]) & g[1]))
                    # Whole-query control has one shared result list.
                    raw.append(
                        {
                            "name": name,
                            "method": method,
                            "channel": channel,
                            "depth": depth,
                            "left": left,
                            "right": right,
                            "both": left * right,
                        }
                    )
    summary = []
    for channel in ("lex", "dense", "rrf"):
        for depth in (1, 2, 5, 12, 24):
            for metric in ("left", "right", "both"):
                groups = [
                    {
                        r["name"]: r[metric]
                        for r in raw
                        if r["method"] == method
                        and r["channel"] == channel
                        and r["depth"] == depth
                    }
                    for method in ("whole", "independent")
                ]
                a, b = groups
                summary.append(
                    {
                        "channel": channel,
                        "depth": depth,
                        "metric": metric,
                        "n": len(a),
                        "whole": sum(a.values()),
                        "independent": sum(b.values()),
                        **interval(a, b),
                    }
                )
    save(notes / "channels.csv", summary)
    save(
        notes / "retrieval.csv",
        [
            {"name": n, "channel": k, "ranks": " ".join(map(str, v))}
            for n, x in ranks.items()
            for k, v in x.items()
        ],
    )
    for filename in ("cosines.csv", "sources.csv"):
        (notes / filename).write_bytes((lab / filename).read_bytes())
    (notes / "endpoints-axioms.txt").write_bytes(
        (lab / "build/endpoints-axioms.txt").read_bytes()
    )
    print([r for r in summary if r["channel"] == "rrf" and r["depth"] == 5])


def grades(lab, prior, base, overlay, notes):
    data = verify_panel(lab, prior, base, overlay, notes, ALL)
    for file, dest in (("grades.csv", "panel.csv"), ("temporal.csv", "reader.csv")):
        scores = data[file]
        compare(scores.values(), ["original", "corrected"], notes, dest, ALL, PAIRS)
        for x in csv_rows(prior / file):
            if x["arm"] == "split":
                assert scores[x["name"], "split"] == x
        for (name, k), x in scores.items():
            if k != "split":
                continue
            for a, b in PAIRS:
                y, z = scores[name, a], scores[name, b]
                if y["packet"] == z["packet"]:
                    assert y == z | {"arm": a}
    files = [
        "coverage.csv",
        "grades.csv",
        "temporal.csv",
        "joined.csv",
        "cases.json",
        "adjust/cases.json",
        "vectors.npz",
        "ranks.json",
        *[a + "/packets.json" for a in ALL],
    ]
    save(notes / "hashes.csv", [{"path": k, "sha256": sha(lab / k)} for k in files])


if __name__ == "__main__":
    if sys.argv[1] == "search":
        audit_search(*map(Path, sys.argv[2:]))
    else:
        assert sys.argv[1] == "scores"
        grades(*map(Path, sys.argv[2:]))
