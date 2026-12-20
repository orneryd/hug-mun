"""Reconcile frozen source picks, date distances and report decisions."""

import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from dial_score import movement_counts
from event_year_score import police
from hint_duration import days
from identity_slots_dates import STUDY_ID, verify
from identity_slots_select import ARMS
from measure import save
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from resolve_audit import labels
from source_reader_score import outcome


def concordance(s, notes, prior, lab, arms):
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    picks = {(r["name"], r["arm"], r["side"]): r for r in csv_rows(lab / "picks.csv")}
    rows = []
    for name, arm, bank, _, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        groups, points = refs[name]
        if not groups:
            continue
        ok = [
            {
                i
                for i, x in enumerate(bank)
                if len(x["dates"]) == 1
                and x["turn"] in g
                and compatible(x["dates"][0], p)
            }
            for g, p in zip(groups, points, strict=True)
        ]

        def match(a, b, ok=ok):
            return int(a != b and a in ok[0] and b in ok[1])

        row = {
            "name": name,
            "arm": arm,
            "short": int(any(match(a, b) for a, b in product(*lists))),
            "visible": int(any(match(a, b) for a, b in product(*ok))),
        }
        for method in arms:
            a, b = [int(picks[name, arm, k][method]) - 1 for k in "ab"]
            row[method] = match(a, b)
            row[method + "_both"] = int(a >= 0 and b >= 0 and a != b)
        rows.append(row)
    assert len(rows) == 390
    save(lab / "hits.csv", rows)
    totals = []
    for arm in READERS:
        block = [r for r in rows if r["arm"] == arm]
        for method in arms:
            base = "qwen" if method in ("supported", "agree", "backed") else "first"
            diff = interval(
                {x["name"]: x[base] for x in block},
                {x["name"]: x[method] for x in block},
            )
            totals.append(
                {
                    "arm": arm,
                    "method": method,
                    "vs": base,
                    "short": sum(x["short"] for x in block),
                    "visible": sum(x["visible"] for x in block),
                    "selected": sum(x[method + "_both"] for x in block),
                    "matched": sum(x[method] for x in block),
                    **diff,
                }
            )
    save(lab / "sources.csv", totals)
    return {(x["name"], x["arm"]): x for x in rows}


def validate_baselines(notes, answers):
    scope = notes / "temporal-event-scope"
    for file, policy, keys in (
        (scope / "answers.csv", "baseline", (("checked", "checked"),)),
        (
            scope / "mentions/answers.csv",
            "mention",
            (("explicit", "mention"), ("conditional", "conditional")),
        ),
    ):
        known = {
            (x["name"], x["arm"], x["method"]): x
            for x in csv_rows(file)
            if x["policy"] == policy
        }
        assert len(known) == 800
        for r in answers:
            if r["method"] in ("first", "qwen"):
                old = known.pop((r["name"], r["arm"], r["method"]))
                assert all(old[k] == r[v] for k, v in keys)
        assert not known


def score(s, notes, prior, lab, arms=ARMS, study=STUDY_ID):
    for f in ("seal.csv", "answer-seal.csv"):
        verify(notes, lab, f, study)
    answers = csv_rows(lab / "answers.csv")
    validate_baselines(notes, answers)
    hits = concordance(s, notes, prior, lab, arms)
    police(notes, lab)
    reports = [x for x in csv_rows(lab / "police.csv") if x["mode"] == "explicit"]
    save(lab / "motion.csv", movement_counts(notes, reports, ["move", "checked"]))
    key = {
        x["id"]: x["entity"]
        for x in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    joint = []
    for cut, m in product(("arrival", "final"), ("move", "checked")):
        chosen = [
            x for x in reports if x["cut"] == cut and int(x[m]) and int(x["vehicle"])
        ]
        joint.append(
            {
                "cut": cut,
                "policy": m,
                "identified": len(chosen),
                "vehicle_correct": sum(
                    "v" + x["vehicle"] == key[x["report"]] for x in chosen
                ),
            }
        )
    save(lab / "joint.csv", joint)
    totals = []
    shifts = []
    for view, root in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", prior / "corrected"),
    ):
        texts = {}
        for x in answers:
            name = x["name"]
            if name not in texts:
                scope, num = name.rsplit("-", 1)
                texts[name] = load(root / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
        assert len(texts) == 200
        for mode, parse, count in (("expanded", expanded, 150), ("narrow", days, 121)):
            expected = {k: parse(v) for k, v in texts.items()}
            for arm, column in product(READERS, ("checked", "mention", "conditional")):
                by = defaultdict(dict)
                for r in answers:
                    n = r["name"]
                    if r["arm"] == arm and expected[n] is not None:
                        by[r["method"]][n] = outcome(r[column], expected[n])
                for m, values in by.items():
                    base = "qwen" if m in ("supported", "agree", "backed") else "first"
                    before = by[base]
                    assert len(values) == count
                    meta = {
                        "view": view,
                        "mode": mode,
                        "arm": arm,
                        "column": column,
                        "method": m,
                        "vs": base,
                    }
                    c = Counter(values.values())
                    comp = interval(
                        {k: int(v == "right") for k, v in before.items()},
                        {k: int(v == "right") for k, v in values.items()},
                    )
                    matched = sum(
                        v == "right" and hits.get((k, arm), {}).get(m, 0)
                        for k, v in values.items()
                    )
                    totals.append(
                        {
                            **meta,
                            **{k: c[k] for k in ("right", "wrong", "withheld")},
                            "matched_right": matched,
                            "added_errors": sum(
                                v == "wrong" and before[k] != "wrong"
                                for k, v in values.items()
                            ),
                            "removed_errors": sum(
                                v != "wrong" and before[k] == "wrong"
                                for k, v in values.items()
                            ),
                            **comp,
                        }
                    )
                    if (
                        view == "original"
                        and mode == "expanded"
                        and column == "mention"
                        and arm == "recursive"
                    ):
                        for k, v in values.items():
                            if before[k] != v:
                                shifts.append(
                                    {
                                        "name": k,
                                        "method": m,
                                        "vs": base,
                                        "before": before[k],
                                        "after": v,
                                    }
                                )
    save(lab / "scores.csv", totals)
    save(lab / "changes.csv", shifts)
    new = [
        x
        for x in csv_rows(notes / "temporal-event-scope/mentions/changes.csv")
        if (x["view"], x["mode"], x["arm"], x["method"], x["column"])
        == ("original", "expanded", "recursive", "qwen", "explicit")
    ]
    assert Counter(x["after"] for x in new) == {"right": 6, "wrong": 6}
    vals = {
        (x["name"], x["method"]): x["mention"]
        for x in answers
        if x["arm"] == "recursive"
    }
    save(
        lab / "twelve.csv",
        [
            {
                "name": x["name"],
                "outcome": x["after"],
                **{
                    m: int(vals[x["name"], m] != "U")
                    for m in arms
                    if m in ("supported", "agree", "backed", "vote", "fallback")
                },
            }
            for x in new
        ],
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
