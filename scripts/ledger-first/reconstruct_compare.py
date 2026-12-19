"""Supplementary order audit. Never change an answer or an official source key."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from resolve_audit import labels


def run(s, notes, lab):
    root = lab / "output"
    extra = lab / "alt/output"
    dest = lab / "extension"
    dest.mkdir()
    groups = {name: g for name, _, _, g in labels(s / "beam-full-2026-12-17") if g}
    for check, folder in (("primary", root), ("isolated", extra)):
        assert all(
            sha((folder.parent if r["file"] == "visible.csv" else folder) / r["file"])
            == r["sha256"]
            for r in csv_rows(folder / "frozen.csv")
        )
    totals = []
    for mode, folder in (("primary", root), ("isolated", extra)):
        rows = csv_rows(folder / "predictions.csv")
        baseline = {r["name"]: r for r in rows if r["arm"] == "baseline"}
        for arm in (
            ("baseline", "proposal", "checked") if mode == "primary" else ("checked",)
        ):
            c = Counter()
            for r in rows:
                name = r["name"]
                if name not in groups or r["arm"] != arm:
                    continue
                for j, k in enumerate("ab"):
                    t = int(r[k])
                    old = int(baseline[name][k])
                    if mode == "isolated" and old:
                        assert old == t
                    if t:
                        status = (
                            "ordered"
                            if t in groups[name][j]
                            else "opposite"
                            if t in groups[name][1 - j]
                            else "outside"
                        )
                        c[status] += 1
                        if t != old:
                            c["new_" + status] += 1
                    if old and t != old:
                        c["displaced"] += 1
            totals.append(
                {
                    "run": mode,
                    "arm": arm,
                    **{
                        k: c[k]
                        for k in [
                            "ordered",
                            "opposite",
                            "outside",
                            "displaced",
                            "new_ordered",
                            "new_opposite",
                            "new_outside",
                        ]
                    },
                }
            )
    save(dest / "order.csv", totals)
    for file in ("summary", "dispatch", "controls", "calendar"):
        save(
            dest / (file + ".csv"),
            [r for r in csv_rows(extra / (file + ".csv")) if r["arm"] == "checked"],
        )
    for file in ("claims", "vehicles", "predictions", "audit"):
        changed = []
        for a, b in zip(
            csv_rows(root / (file + ".csv")),
            csv_rows(extra / (file + ".csv")),
            strict=True,
        ):
            if file != "claims" and a["arm"] != "checked":
                continue
            if a != b:
                changed.append(b)
        if changed:
            save(dest / (file + ".csv"), changed)
    sample = csv_rows(lab / "sample.csv")
    assert [(r["uid"], r["slot"]) for r in sample] == [
        (r["uid"], r["slot"])
        for r in csv_rows(notes / "temporal-reconstruction/review.csv")
    ]
    inspected = {
        (r["name"], r["side"])
        for r in csv_rows(notes / "temporal-reconstruction/inspection.csv")
    }
    assert inspected == {
        (r["name"], r["side"])
        for r in csv_rows(root / "audit.csv")
        if r["arm"] == "checked" and r["recovered"] == "1"
    }


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
