"""Post-selection endpoint audit and conditional first-pair scores."""

import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from elapsed_cross import CROSS
from elapsed_score import numeric, reports
from elapsed_trial import STUDY_ID
from identity_slots_dates import verify
from measure import save, sha
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from resolve_audit import labels


def score(s, notes, prior, root, lab):
    dest = lab / "cross"
    verify(notes, dest, "seal.csv", CROSS)
    verify(notes, lab / "anchor", "seal.csv", STUDY_ID + "/anchor")
    reports(notes, dest)
    for f in ("clocks.csv", "motion.csv"):
        assert sha(dest / f) == sha(lab / f)
    cases = defaultdict(list)
    for r in csv_rows(dest / "candidates.csv"):
        cases[r["name"], r["arm"]].append(r)
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    baseline = {
        (r["name"], r["arm"]): int(r["hit"])
        for r in csv_rows(root / "alternatives.csv")
        if r["mode"] == "linked"
    }
    predictions = {
        (r["name"], r["arm"], r["method"]): r for r in csv_rows(lab / "answers.csv")
    }
    flags = {}
    compiled = {}
    details = []
    for n, arm, bank, _, _, _ in prepare(s, notes, prior, STUDY, READERS):
        rows = cases[n, arm]
        winner = rows[0] if rows else None
        assert not winner or winner["rank"] == "1"
        for method in ("first", "qwen"):
            base = predictions[n, arm, method]["d90_eligible"]
            ans = winner["d90"] if winner and winner["eligible"] == "2" else "U"
            compiled[n, arm, method] = {"base": base, "cross": ans}
        groups, points = refs[n]
        if not groups:
            continue
        for r in rows:
            for side, (k, h, g, p) in enumerate(
                zip("ab", "ij", groups, points, strict=True)
            ):
                x = bank[int(r[k]) - 1]
                stamp = x["dates"][int(r[h]) - 1]
                r["turn" + k] = int(x["turn"] in g)
                r["day" + k] = int(compatible(stamp, p))
            r["hit"] = int(all(r[k] for k in ("turna", "turnb", "daya", "dayb")))
        hits = [r for r in rows if r["hit"]]
        before = int(any(r["original"] == "1" for r in hits))
        assert before == baseline[n, arm]
        details.append(
            {
                "name": n,
                "arm": arm,
                "n": len(rows),
                "before": before,
                "two": int(any(int(r["rank"]) <= 2 for r in hits)),
                "all": int(bool(hits)),
                "top": int(bool(winner and winner["hit"])),
                "crossed": int(any(r["original"] == "0" for r in hits)),
            }
        )
        flags[n, arm] = {
            m + "_disjoint": int(any(r[m] == "1" for r in hits))
            for m in ("first", "qwen")
        }
        flags[n, arm]["winner"] = int(bool(winner and winner["hit"]))
    assert len(details) == 390 and len(compiled) == 800
    save(dest / "hits.csv", details)
    totals = []
    for arm, col in product(READERS, ("before", "two", "all")):
        selected = [r for r in details if r["arm"] == arm]
        comp = interval(
            {r["name"]: r["before"] for r in selected},
            {r["name"]: r[col] for r in selected},
        )
        totals.append(
            {
                "arm": arm,
                "selection": col,
                "matched": sum(r[col] for r in selected),
                **comp,
            }
        )
    save(dest / "coverage.csv", totals)
    numeric(s, prior, dest, compiled, flags, [("conditional", ["base", "cross"])])
    failures = []
    for x in csv_rows(lab / "anchor/changes.csv"):
        if x["column"] != "nearest_eligible" or x["after"] != "wrong":
            continue
        n, arm, method = x["name"], x["arm"], x["method"]
        candidates = [r for r in cases[n, arm] if r[method] == "1"]
        assert len(candidates) == 1
        r = candidates[0]
        scope, num = n.rsplit("-", 1)
        source = (
            s / "beam-full-2026-12-17/data"
            if x["view"] == "original"
            else prior / "corrected"
        )
        value = expanded(
            load(source / scope / "rubrics.json")["temporal_reasoning"][int(num) - 1][
                "rubric"
            ][0]
        )
        failures.append(
            {
                "view": x["view"],
                "name": n,
                "arm": arm,
                "method": method,
                **{k: r.get(k, "U") for k in ("turna", "daya", "turnb", "dayb")},
                "possible": int(str(value) in r["gaps"].split()),
                "alternative_hit": int(any(y.get("hit") for y in cases[n, arm])),
            }
        )
    save(dest / "errors.csv", failures)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
