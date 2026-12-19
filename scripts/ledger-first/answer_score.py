"""Audit only frozen decisions. Both rubric views see identical answers."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from group_compare import keyed
from hint_duration import compare
from measure import save, sha
from reader import load
from resolve_audit import labels


def dispatch(gn, out):
    truth = keyed(gn / "routes-key.csv", "id")
    totals = defaultdict(Counter)
    for r in csv_rows(out / "routes.csv"):
        key = truth[r["report"],]
        if key["origin"] != r["report"]:
            continue
        for field in ("lead", "answer", "attributed"):
            c = totals[field, r["arm"]]
            c["reports"] += 1
            if field == "lead":
                ids = r[field].split()
                reason = (
                    "unknown"
                    if ids == ["unknown"]
                    else "conflict"
                    if not ids
                    else "ambiguous"
                    if len(ids) > 1
                    else "accepted"
                )
            else:
                reason = r["reason"]
                if reason == "accepted" and not r[field]:
                    reason = "provenance"
            if reason == "accepted":
                c["correct" if r[field] == key["entity"] else "wrong"] += 1
            else:
                c[reason] += 1
                c["abstain"] += 1
    rows = []
    for (field, arm), c in totals.items():
        assert c["reports"] == 18 == c["correct"] + c["wrong"] + c["abstain"]
        rows.append(
            {
                "policy": field,
                "arm": arm,
                **{
                    k: c[k]
                    for k in (
                        "reports",
                        "correct",
                        "wrong",
                        "abstain",
                        "ambiguous",
                        "conflict",
                        "unknown",
                        "mismatch",
                        "provenance",
                    )
                },
            }
        )
    save(out / "dispatch.csv", rows)


def score(b, gn, base, out):
    for row in csv_rows(out / "frozen.csv"):
        assert sha(out / row["file"]) == row["sha256"]
    # Re-read original and corrected rubrics using the exact earlier day/week parser.
    compare(b, base / "corrected", base, base / "output")
    dates = keyed(base / "output/duration-positions.csv", "name", "view")
    pairs = keyed(base / "output/pairs.csv", "name")
    refs = {name: (groups, reference(q)) for name, q, _, groups in labels(b) if groups}
    assert len(refs) == len(pairs) == 195
    rec = {r["uid"]: r for r in load(base / "records.json")}
    summary = defaultdict(Counter)
    counts = defaultdict(Counter)
    stages = defaultdict(Counter)
    for r in csv_rows(out / "decisions.csv"):
        name, arm, method = r["name"], r["arm"], r["method"]
        c = counts[method, arm]
        mapped = name in refs
        hit = mapped and pairs[name,][arm] == "1"
        c["panel"] += 1
        c["mapped"] += mapped
        c["retrieved"] += hit
        c["two_candidates"] += all(int(r["eligible" + s]) == 1 for s in "AB")
        c["both"] += all(int(r["id" + s]) > 0 for s in "AB")
        c["answers"] += bool(r["elapsed"])
        for j, s in enumerate("AB"):
            uid = int(r["id" + s])
            st = r["stage" + s]
            stages[method, arm, "all"][st] += 1
            if hit:
                stages[method, arm, "retrieved"][st] += 1
            if mapped and uid:
                groups, targets = refs[name]
                x = rec[uid]
                c["accepted_mapped"] += 1
                same_turn = x["turn"] in groups[j]
                day = [x[k] for k in ("year", "month", "day")]
                c["matching"] += same_turn and compatible(day, targets[j])
                c["missing_reference"] += not targets[j]
                c["wrong_source"] += not same_turn
        for view in ("original", "corrected-v1"):
            row = dates[name, view]
            target = row["target_days"]
            v = r["elapsed"]
            if v:
                assert v == row[arm]
            group = summary[method, arm, view]
            group["panel"] += 1
            group["answered"] += bool(v)
            if not target:
                group["outside"] += bool(v)
                continue
            group["labels"] += 1
            group["unguarded"] += bool(row[arm])
            group["unguarded_equal"] += row[arm] == target
            group["abstained"] += not v
            if v:
                group["correct" if v == target else "wrong"] += 1
                group["supported_equal"] += v == target and hit
    rows = []
    for (method, arm, view), c in summary.items():
        assert (
            c["panel"] == 200
            and c["labels"] == c["correct"] + c["wrong"] + c["abstained"]
        )
        rows.append(
            {
                "method": method,
                "arm": arm,
                "view": view,
                **{
                    k: c[k]
                    for k in (
                        "panel",
                        "labels",
                        "unguarded",
                        "unguarded_equal",
                        "answered",
                        "outside",
                        "correct",
                        "supported_equal",
                        "wrong",
                        "abstained",
                    )
                },
            }
        )
    save(out / "calendar.csv", rows)
    save(
        out / "coverage.csv",
        [
            {
                "method": m,
                "arm": a,
                **{
                    k: c[k]
                    for k in (
                        "panel",
                        "mapped",
                        "retrieved",
                        "accepted_mapped",
                        "matching",
                        "missing_reference",
                        "wrong_source",
                        "two_candidates",
                        "both",
                        "answers",
                    )
                },
            }
            for (m, a), c in counts.items()
        ],
    )
    save(
        out / "stages.csv",
        [
            {
                "method": m,
                "arm": a,
                "subset": s,
                **{
                    k: c[k]
                    for k in (
                        "no_lead",
                        "source",
                        "no_role",
                        "wrong_role",
                        "identity",
                        "ambiguous",
                        "partial",
                        "full",
                    )
                },
            }
            for (m, a, s), c in stages.items()
        ],
    )
    dispatch(gn, out)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
