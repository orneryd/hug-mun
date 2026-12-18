"""Post hoc, compare the shortlist before and after numbered-object recovery."""

import sys
from collections import Counter
from pathlib import Path

from attribute_gate import assess, decision, index
from attribute_trial import STATES
from clauses import csv_rows
from measure import save
from neighbor_trial import proof
from resolve_audit import labels
from semantic_ingest import cases, prepare, shortlist


def pairs(rows):
    reports = [x for x in rows if x["kind"] == "report"]
    return {
        (p["id"], r["id"])
        for p in rows
        if p["kind"] == "premise"
        for r in shortlist(p, reports)
    }


def run(prev, base, notes):
    known = {
        (x["scope"], int(x["p"]), int(x["r"]))
        for x in csv_rows(prev / "full/links.csv")
        if x["demo"] == "0"
    }
    details = []
    checks = []
    expected = []
    inv = []
    for scope, raw, rows, demo in cases(
        prev / "source", notes.parent / "temporal-semantic/fixtures.csv"
    ):
        if demo:
            continue
        original = prepare(rows, raw)
        before = pairs(original)
        assert before == {(p, r) for s, p, r in known if s == scope}
        found, groups = index(rows, raw)
        after = pairs(list(found.values()))
        additions = after - before
        recovered = Counter(
            x["kind"] for x in original if not x["safe"] and found[x["id"]]["safe"]
        )
        inv.append(
            {
                "scope": scope,
                "new_premises": recovered["premise"],
                "new_reports": recovered["report"],
                "before": len(before),
                "after": len(after),
                "added": len(additions),
                "lost": len(before - after),
            }
        )
        for i, j in sorted(additions):
            p, r = found[i], found[j]
            e = assess(p, r, groups)
            result = decision(e, "-")
            expected.append(result)
            checks.append({"e": e, "vote": "-"})
            details.append(
                {
                    "scope": scope,
                    "p": i,
                    "r": j,
                    "state": STATES[result[2]],
                    "turn_p": p["turn"],
                    "turn_r": r["turn"],
                }
            )
    for start in range(0, len(checks), 250):
        assert (
            proof("Attributes", checks[start : start + 250])
            == expected[start : start + 250]
        )
    gold = {n: g for n, _, _, g in labels(base)}
    for x in details:
        turns = {x["turn_p"], x["turn_r"]}
        for j in (1, 2):
            g = gold[x["scope"] + "-" + str(j)]
            x[f"overlap_{j}"] = sum(bool(turns & ids) for ids in g) if g else ""
    save(notes / "recovery.csv", inv)
    if details:
        save(notes / "added.csv", details)
    print({k: sum(r[k] for r in inv) for k in list(inv[0])[1:]})
    print(
        Counter(r["state"] for r in details),
        Counter((x["overlap_1"], x["overlap_2"]) for x in details),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
