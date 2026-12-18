"""Post-freeze audit. Reconcile controls and check matched text and exposure."""

import sys
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from partial_audit import verify_panel, verify_selection
from premise_panel import ALL
from reader import load
from request_audit import compare

PAIRS = [
    ("guarded_roles", "guarded_one"),
    ("guarded_roles", "guarded_two"),
    ("split", "guarded_one"),
    ("specific_one", "guarded_one"),
    ("pool", "guarded_one"),
    ("roles", "one"),
    ("roles", "two"),
    ("split", "roles"),
    ("split", "one"),
    ("specific_roles", "specific_one"),
    ("specific_roles", "specific_two"),
    ("split", "specific_roles"),
    ("pool", "specific_one"),
    ("fields", "specific_one"),
]


def audit(lab, prior, base, overlay, notes):
    root = lab / "reader"
    rows = verify_selection(root, prior, base, notes, ALL)
    selection = {(r["name"], r["arm"]): r for r in rows}
    for n, a in selection:
        if a not in ("pool", "split"):
            assert selection[n, a]["pairs"] == selection[n, "fields"]["pairs"]
    compare(
        rows,
        ["complete", "all_dates", "top_one", "top_three"],
        notes,
        "search.csv",
        ALL,
        PAIRS,
    )
    data = verify_panel(root, prior, base, overlay, notes, ALL)
    for file, out in [("grades.csv", "panel.csv"), ("temporal.csv", "reader.csv")]:
        for r in csv_rows(prior / file):
            if r["arm"] == "split":
                assert data[file][r["name"], "split"] == r
        compare(data[file].values(), ["original", "corrected"], notes, out, ALL, PAIRS)
    v = data["temporal.csv"]
    trace = []
    for a, b in PAIRS:
        for n, arm in v:
            if arm != a:
                continue
            x, y = v[n, a], v[n, b]
            if x["packet"] == y["packet"]:
                assert x == y | {"arm": a}
                continue
            trace.append(
                {
                    "name": n,
                    "baseline": a,
                    "arm": b,
                    **{k: float(y[k]) - float(x[k]) for k in ("original", "corrected")},
                }
            )
    save(notes / "deltas.csv", trace)
    for prefix, folder in [
        ("", lab),
        ("specific_", lab / "specific"),
        ("guarded_", lab / "guarded"),
    ]:
        for file in ["inventory.csv", "exposure.csv", "links.csv"]:
            save(notes / (prefix + file), list(csv_rows(folder / file)))
        p = {
            k: load(root / (prefix + k) / "packets.json")
            for k in ("roles", "one", "two")
        }
        for name, base_packet in p["roles"].items():
            original = base_packet["evidence"]
            for k in ("one", "two"):
                changed = p[k][name]["evidence"]
                assert (original != changed) == (
                    int(selection[name, prefix + k][k]) > 0
                )
                assert original == changed.replace(
                    "supported . Other reports:", "unverified. Other reports:"
                )
    save(
        notes / "hashes.csv",
        [
            {"path": f, "sha256": sha(root / f)}
            for f in [
                "grades.csv",
                "temporal.csv",
                "coverage.csv",
                "selection.csv",
                *[a + "/packets.json" for a in ALL],
            ]
        ],
    )
    (notes / "premise-axioms.txt").write_bytes(
        (lab / "build/premise-axioms.txt").read_bytes()
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
