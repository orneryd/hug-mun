"""Offline duration answers, mapped sources and paired uncertainty."""

import sys
from collections import Counter
from pathlib import Path

from attach_score import compatible, reference
from choice_score import paired
from clauses import csv_rows
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from qualified_follow import expanded
from reader import load
from report_answers import READERS, prepare
from resolve_audit import labels
from source_reader_score import outcome


def parity(lab, notes, study):
    seal = notes / study / "answer-seal.csv"
    assert sha(lab / "answer-seal.csv") == sha(seal)
    for r in csv_rows(seal):
        assert sha(lab / r["file"]) == r["sha256"]
    decisions = csv_rows(lab / "answer-decisions.csv")
    pairs, reports = load(lab / "lean.json")
    assert len(pairs) == len(decisions) == 800 and len(reports) == 20
    assert [
        [None if r[k] == "U" else int(r[k]) for k in ("calendar", "strict")]
        for r in decisions
    ] == pairs
    assert reports == [int(r["qwen"]) for r in csv_rows(lab / "reports.csv")]
    return {(r["name"], r["arm"], r["method"]): r for r in decisions}


def endpoint_hits(s, notes, lab, decisions, study, readers):
    refs = {
        name: (g, reference(q)) for name, q, _, g in labels(s / "beam-full-2026-12-17")
    }
    results = []
    for name, arm, bank, targets, lists, _ in prepare(s, notes, lab, study, readers):
        groups, points = refs[name]
        if not groups:
            continue
        opts = [
            {
                i
                for i, x in enumerate(bank)
                if x["turn"] in g and any(compatible(d, day) for d in x["dates"])
            }
            for g, day in zip(groups, points, strict=True)
        ]
        kept = [o.intersection(ids) for o, ids in zip(opts, lists, strict=True)]
        r = {
            "name": name,
            "arm": arm,
            "visible": paired(*opts),
            "shortlist": paired(*kept),
        }
        for method in ("first", "qwen"):
            choice = decisions[name, arm, method]
            r[method] = paired(
                *[
                    {int(choice[side]) - 1} & allowed
                    for side, allowed in zip("ab", kept, strict=True)
                ]
            )
            r[method + "_checked"] = int(r[method] and choice["strict"] != "U")
        results.append(r)
    assert len(results) == 390
    save(lab / "answer-hits.csv", results)
    totals = []
    for arm in readers:
        rows = [r for r in results if r["arm"] == arm]
        totals.append(
            {
                "arm": arm,
                **{
                    k: sum(r[k] for r in rows)
                    for k in rows[0]
                    if k not in ("name", "arm")
                },
            }
        )
        assert totals[-1]["visible"] == int(
            next(
                r["calendar"] for r in csv_rows(lab / "summary.csv") if r["arm"] == arm
            )
        )
    save(lab / "answer-retrieval.csv", totals)
    return {(r["name"], r["arm"]): r for r in results}


def score(s, notes, lab, study="temporal-event-spans", readers=READERS):
    decisions = parity(lab, notes, study)
    hits = endpoint_hits(s, notes, lab, decisions, study, readers)
    totals = []
    paired_rows = []
    results = []
    for view, root in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", lab / "corrected"),
    ):
        for mode, parse, count in (("expanded", expanded, 150), ("narrow", days, 121)):
            group = []
            for (name, arm, method), r in decisions.items():
                scope, num = name.rsplit("-", 1)
                text = load(root / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
                expected = parse(text)
                if expected is None:
                    continue
                group.append(
                    {
                        "view": view,
                        "mode": mode,
                        "name": name,
                        "arm": arm,
                        "method": method,
                        "calendar": outcome(r["calendar"], expected),
                        "checked": outcome(r["strict"], expected),
                        "matched": hits.get((name, arm), {}).get(method, 0),
                    }
                )
            assert len(group) == count * 4
            results.extend(group)
            for method in ("first", "qwen"):
                for metric in ("calendar", "checked"):
                    for arm in readers:
                        rows = [
                            r
                            for r in group
                            if r["arm"] == arm and r["method"] == method
                        ]
                        counts = Counter(r[metric] for r in rows)
                        assert len(rows) == count
                        totals.append(
                            {
                                "view": view,
                                "mode": mode,
                                "arm": arm,
                                "method": method,
                                "policy": metric,
                                "n": count,
                                **{
                                    k: counts[k] for k in ("right", "wrong", "withheld")
                                },
                                "grounded_right": sum(
                                    r[metric] == "right" and r["matched"] for r in rows
                                ),
                            }
                        )
                    for label in ("right", "wrong"):
                        a, b = [
                            {
                                r["name"]: int(r[metric] == label)
                                for r in group
                                if r["arm"] == arm and r["method"] == method
                            }
                            for arm in readers
                        ]
                        paired_rows.append(
                            {
                                "view": view,
                                "mode": mode,
                                "method": method,
                                "policy": metric,
                                "outcome": label,
                                **interval(a, b),
                            }
                        )
    save(lab / "answer-scores.csv", totals)
    save(lab / "answer-pairs.csv", paired_rows)
    save(lab / "answer-results.csv", results)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
