"""Post-seal scoring. Reference turns never enter selection or time arithmetic."""

import sys
from collections import Counter
from itertools import product
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from date_links_trial import ARMS, METHODS, NAME
from event_year_score import police
from hint_duration import days
from identity_slots_dates import verify
from identity_slots_score import validate_baselines
from measure import save, sha
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from resolve_audit import labels
from source_reader_score import outcome


def any_pair(groups):
    return int(any(a != b for a, b in product(*groups)))


def audit(s, notes, prior, lab, policies):
    picks = {
        (r["name"], r["arm"], r["method"], r["policy"]): r
        for r in csv_rows(lab / "picks.csv")
    }
    ceiling = {
        (r["name"], r["arm"]): r
        for r in csv_rows(notes / "temporal-identity-check/vote/ceiling.csv")
    }
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    hits = {}
    rows = []
    lost = []
    for name, arm, bank, _, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        groups, points = refs[name]
        if not groups:
            continue
        base = ceiling[name, arm]
        ok = [
            {
                (i, j)
                for i, x in enumerate(bank, 1)
                for j, d in enumerate(x["dates"], 1)
                if x["turn"] in group and compatible(d, p)
            }
            for group, p in zip(groups, points, strict=True)
        ]
        visible = [{i for i, j in slots} for slots in ok]
        short = [
            {i for i in ix if i - 1 in sel}
            for ix, sel in zip(visible, lists, strict=True)
        ]
        row = {
            "name": name,
            "arm": arm,
            "available": any_pair(visible),
            "short": any_pair(short),
        }
        assert int(base["visible"]) <= row["available"] <= int(base["any"])
        assert int(base["short"]) <= row["short"] <= row["available"]
        for method, policy in product(METHODS, policies):
            p = picks[name, arm, method, policy]
            a, b, i, j = [int(p[k]) for k in ("a", "b", "i", "j")]
            if policy == "single":
                row[method + "_possible"] = int(
                    a != b and a in visible[0] and b in visible[1]
                )
            val = int(bool(int(p["allowed"]) and (a, i) in ok[0] and (b, j) in ok[1]))
            row[method + "_" + policy] = val
            if policy == "shared":
                row[method + "_shared_same"] = int(val and a == b)
            hits[name, arm, method, policy] = val
        assert row["first_single"] == int(base["first"])
        if int(base["any"]) and not int(base["single"]):
            lost.append(row)
        rows.append(row)
    assert len(rows) == 390 and len(lost) == 40
    save(lab / "hits.csv", rows)
    save(lab / "twenty.csv", lost)
    totals = []
    for arm, method, policy in product(READERS, METHODS, policies):
        block = [r for r in rows if r["arm"] == arm]
        earlier = {r["name"]: r[method + "_single"] for r in block}
        now = {r["name"]: r[method + "_" + policy] for r in block}
        prior_match = next(
            r
            for r in csv_rows(notes / "temporal-identity-check/sources.csv")
            if r["arm"] == arm and r["method"] == method
        )
        assert sum(earlier.values()) == int(prior_match["matched"])
        totals.append(
            {
                "arm": arm,
                "method": method,
                "policy": policy,
                "visible": sum(x["available"] for x in block),
                "short": sum(x["short"] for x in block),
                "possible": sum(x[method + "_possible"] for x in block),
                "matched": sum(now.values()),
                **interval(earlier, now),
            }
        )
    save(lab / "sources.csv", totals)
    return hits


def score(s, notes, prior, lab, policies=ARMS, study=NAME):
    for file in ("seal.csv", "answer-seal.csv"):
        verify(notes, lab, file, study)
    rows = csv_rows(lab / "answers.csv")
    validate_baselines(notes, [x for x in rows if x["policy"] == "single"])
    hits = audit(s, notes, prior, lab, policies)
    police(notes, lab)
    old = notes / "temporal-event-scope/local/police.csv"
    assert sha(lab / "police.csv") == sha(notes / study / "police.csv")
    prev = csv_rows(old)
    diff = [
        (a, b)
        for a, b in zip(prev, csv_rows(lab / "police.csv"), strict=True)
        if a != b
    ]
    print(
        len(diff),
        "clock row changes",
        sum(a["minute"] != b["minute"] for a, b in diff),
        "changed times",
    )
    totals = []
    changes = []
    for view, root in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", prior / "corrected"),
    ):
        text = {}
        for r in rows:
            n = r["name"]
            if n not in text:
                scope, num = n.rsplit("-", 1)
                text[n] = load(root / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
        assert len(text) == 200
        for mode, parse, count in (("expanded", expanded, 150), ("narrow", days, 121)):
            truth = {n: parse(t) for n, t in text.items()}
            for arm, method, column in product(
                READERS, METHODS, ("checked", "mention", "conditional")
            ):
                current = [
                    x
                    for x in rows
                    if x["arm"] == arm
                    and x["method"] == method
                    and truth[x["name"]] is not None
                ]
                for policy in policies:
                    values = {
                        x["name"]: outcome(x[column], truth[x["name"]])
                        for x in current
                        if x["policy"] == policy
                    }
                    if policy == "single":
                        base = values
                    assert len(values) == count
                    meta = {
                        "view": view,
                        "mode": mode,
                        "arm": arm,
                        "method": method,
                        "column": column,
                        "policy": policy,
                    }
                    c = Counter(values.values())
                    paired = interval(
                        {n: int(v == "right") for n, v in base.items()},
                        {n: int(v == "right") for n, v in values.items()},
                    )
                    totals.append(
                        {
                            **meta,
                            **{v: c[v] for v in ("right", "wrong", "withheld")},
                            "matched_right": sum(
                                v == "right" and hits.get((n, arm, method, policy), 0)
                                for n, v in values.items()
                            ),
                            "new_errors": sum(
                                v == "wrong" and base[n] != v for n, v in values.items()
                            ),
                            **paired,
                        }
                    )
                    for n, v in values.items():
                        if base[n] != v:
                            changes.append(
                                {
                                    **meta,
                                    "name": n,
                                    "before": base[n],
                                    "after": v,
                                    "matched": hits.get((n, arm, method, policy), 0),
                                }
                            )
    save(lab / "scores.csv", totals)
    if changes:
        save(lab / "changes.csv", changes)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
