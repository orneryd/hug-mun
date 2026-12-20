"""Relate greedy alignment to evidence availability without changing any answers."""

import sys
from collections import defaultdict
from itertools import combinations, pairwise
from pathlib import Path

from bridge_reader import PRIOR, STUDY, sample
from clauses import csv_rows
from identity_slots_dates import verify
from joint_assignment_citations import measure
from layout_judge import Evaluator, judge
from line_evidence_audit import words
from measure import save, sha
from reader import digest, load
from role_match_score import records
from selective_open import render
from timeline_axes import keywords

ARMS = ("expanded", "linked", "source")


def positions(targets, canonical):
    return [canonical.index(x) + 1 if x in canonical else 0 for x in targets]


def flags(rows, bank, groups, targets):
    _, visible = render(bank, rows, set())
    cited = {k for g in groups for option in g for k in option}
    selected = {k: bank[k] for k in visible}
    lookups = [
        {k: [keywords(row[2]) for row in vs] for k, vs in table.items() if k in cited}
        for table in (bank, selected, visible)
    ]
    all_words = [keywords(row[2]) for parts in visible.values() for row in parts]
    for item in targets:
        graph, full, shown = [measure(groups, [item], x, True)[1] for x in lookups]
        check = words(item)
        minimum = max(2, (len(check) + 1) // 2)
        anywhere = int(any(len(ws & check) >= minimum for ws in all_words))
        assert graph >= full >= shown and anywhere >= shown
        yield graph, full, shown, anywhere


def audit(s, notes, base, packets, prev, out):
    verify(notes, prev, "seal.csv", PRIOR)
    verify(notes, out, "seal.csv", STUDY)
    env = judge.load(s / "beam-full-2026-12-17/upstream")
    names = sample(notes)
    keys = {
        (r["name"], r["arm"]): r
        for phase in ("pair", "source")
        for r in csv_rows(out / phase / "answers.csv")
    }
    grades = {(r["name"], r["arm"]): r for r in csv_rows(out / "grades.csv")}
    rows = []
    summaries = []
    for name, _, width, _, _, bank, _, groups, targets in records(s, base, packets):
        if name not in names or width != 192:
            continue
        cohort = names.pop(name)
        scope = name.rsplit("-", 1)[0]
        plans = (
            load(prev / "pack" / (scope + ".json"))[name]
            | load(out / "pack" / (scope + ".json"))[name]
        )
        outcomes = {}
        for arm in ARMS:
            key = keys.pop((name, arm))
            grade = grades.pop((name, arm))
            f = out / "answers" / (key["request"] + ".json")
            assert sha(f) == key["sha"]
            lines = load(f)["text"].split("\n")
            model = Evaluator(None, None, out / "judgments")
            ref, canon = env["align_with_llm"](
                reference=targets, system=lines, llm=model
            )
            assert digest(model.calls) == grade["trace"] and ref == targets
            seq = positions(ref, canon)
            tp = len(set(ref) & set(canon))
            assert tp / (tp + seq.count(0)) == float(grade["recall"])
            outcomes[arm] = seq
            for j, (p, evidence) in enumerate(
                zip(seq, flags(plans[arm], bank, groups, targets), strict=True), 1
            ):
                a, b, c, d = evidence
                rows.append(
                    {
                        "name": name,
                        "group": cohort,
                        "arm": arm,
                        "item": j,
                        "lines": len(lines),
                        "position": p,
                        "graph": a,
                        "selected": b,
                        "shown": c,
                        "anywhere": d,
                    }
                )
        for first, second in pairwise(ARMS):
            a, b = outcomes[first], outcomes[second]
            common = [i for i in range(len(a)) if a[i] and b[i]]
            pairings = [
                (i, j)
                for i, j in combinations(common, 2)
                if a[i] != a[j] and b[i] != b[j]
            ]
            summaries.append(
                {
                    "name": name,
                    "group": cohort,
                    "from": first,
                    "to": second,
                    "expected": len(a),
                    "kept": len(common),
                    "gain": sum(not x and bool(y) for x, y in zip(a, b, strict=True)),
                    "lost": sum(bool(x) and not y for x, y in zip(a, b, strict=True)),
                    "pairs": len(pairings),
                    "wrong_before": sum(a[i] > a[j] for i, j in pairings),
                    "wrong_after": sum(b[i] > b[j] for i, j in pairings),
                }
            )
    assert not keys and not grades and not names
    save(out / "item-trace.csv", rows)
    save(out / "matched.csv", summaries)
    total = defaultdict(list)
    for r in rows:
        stage = (
            "shown"
            if r["shown"]
            else "clipped"
            if r["selected"]
            else "unselected"
            if r["graph"]
            else "no_match"
        )
        total[r["group"], r["arm"], stage].append(r)
    save(
        out / "stages.csv",
        [
            {
                "group": cohort,
                "arm": arm,
                "stage": stage,
                "items": len(group),
                "recalled": sum(bool(r["position"]) for r in group),
                "anywhere": sum(r["anywhere"] for r in group),
            }
            for (cohort, arm, stage), group in sorted(total.items())
        ],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
