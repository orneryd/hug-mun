"""Post-seal diagnostics. Reference IDs and unbudgeted graphs never drive a prediction."""

import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from event_year import inspect
from hint_duration import days
from measure import save, sha
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from resolve_audit import labels
from source_reader_score import outcome
from witness_gate import role


def complete_bank(path):
    _, graph = load(path)
    return [
        {
            "turn": int(turn),
            "start": a,
            "text": text,
            "role": kind,
            "blocked": blocked,
            "dates": dates,
        }
        for turn, items in graph.items()
        for a, _, text, kind, blocked, dates in items
        if len(dates) == 1 and dates[0][0]
    ]


def audit(s, notes, prior, lab):
    out = lab / "pairs"
    assert sha(out / "pair-seal.csv") == sha(
        notes / "temporal-event-year/pairs/pair-seal.csv"
    )
    for x in csv_rows(out / "pair-seal.csv"):
        assert sha(out / x["file"]) == x["sha256"]
    choices = {
        (x["name"], x["arm"]): x
        for x in csv_rows(prior / "answer-decisions.csv")
        if x["method"] == "qwen"
    }
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    oracle = defaultdict(list)
    for r in csv_rows(out / "options.csv"):
        if r["days"] != "U":
            oracle[r["name"], r["arm"]].append(r)
    opportunities = []
    matches = []
    stages = []
    previous = {
        (row["name"], row["arm"]): int(row["shortlist"])
        for row in csv_rows(prior / "answer-hits.csv")
    }
    last = None
    for n, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        scope = n.rsplit("-", 1)[0]
        if scope != last:
            full = complete_bank(prior / "graph" / (scope + ".json"))
            last = scope
        opt = choices[n, arm]
        for k, (side, reason) in enumerate((("a", "left"), ("b", "right"))):
            if opt[reason] != "year":
                continue
            selected = bank[int(opt[side]) - 1]
            state, _, counts, _ = inspect([selected, *full], 0, targets[k])
            opportunities.append(
                {"name": n, "arm": arm, "side": side, "state": state, **counts}
            )
        groups, dates = refs[n]
        if not groups:
            continue
        eligible = [
            [
                i
                for i in seq
                if bank[i]["turn"] in g
                and any(compatible(v, d) for v in bank[i]["dates"])
            ]
            for seq, g, d in zip(lists, groups, dates, strict=True)
        ]
        pairs = [(i, j) for i, j in product(*eligible) if i != j]
        assert int(bool(pairs)) == previous[n, arm]
        flags = {"name": n, "arm": arm, "shortlist": int(bool(pairs))}
        pairs = [
            pair for pair in pairs if all(len(bank[i]["dates"]) == 1 for i in pair)
        ]
        flags["single"] = int(bool(pairs))
        certain = [pair for pair in pairs if all(not bank[i]["blocked"] for i in pair)]
        roles = [
            pair
            for pair in pairs
            if all(
                t and bank[i]["role"] == role(t)
                for i, t in zip(pair, targets, strict=True)
            )
        ]
        flags["clear"] = int(bool(certain))
        flags["roles"] = int(bool(roles))
        flags["both"] = int(bool(set(certain) & set(roles)))
        stages.append(flags)
        for policy in ("anchored", "same_year"):
            hits = []
            for r in oracle[n, arm]:
                if policy == "anchored" and int(r["partial"]):
                    continue
                pair = [bank[int(r[side]) - 1] for side in "ab"]
                hits.append(
                    all(
                        x["turn"] in g and compatible(x["dates"][0], d)
                        for x, g, d in zip(pair, groups, dates, strict=True)
                    )
                )
            matches.append(
                {
                    "name": n,
                    "arm": arm,
                    "policy": policy,
                    "available": int(any(hits)),
                    "selected": int(bool(hits) and hits[0]),
                }
            )
    assert len(matches) == 780 and len(opportunities) == 237
    save(out / "stages.csv", stages)
    save(out / "available.csv", matches)
    save(out / "full-graph.csv", opportunities)
    controls = {
        (x["name"], x["arm"]): x
        for x in csv_rows(lab / "predictions.csv")
        if x["method"] == "first"
    }
    scores = []
    rows = csv_rows(out / "selection.csv")
    for arm in READERS:
        for policy in ("anchored", "same_year"):
            subset = [x for x in rows if x["arm"] == arm and x["policy"] == policy]
            assert len(subset) == 200
            for view, root in (
                ("original", s / "beam-full-2026-12-17/data"),
                ("corrected-v1", prior / "corrected"),
            ):
                for mode, parse, n in (
                    ("expanded", expanded, 150),
                    ("narrow", days, 121),
                ):
                    outcomes = {m: {} for m in ("previous", "first", "unanimous")}
                    for x in subset:
                        name = x["name"]
                        scope, num = name.rsplit("-", 1)
                        target = parse(
                            load(root / scope / "rubrics.json")["temporal_reasoning"][
                                int(num) - 1
                            ]["rubric"][0]
                        )
                        if target is None:
                            continue
                        for m, bucket in outcomes.items():
                            value = (
                                controls[name, arm][policy] if m == "previous" else x[m]
                            )
                            bucket[name] = outcome(value, target)
                    prev = outcomes["previous"]
                    assert len(prev) == n
                    for m, d in outcomes.items():
                        c = Counter(d.values())
                        compare = interval(
                            {k: int(v == "right") for k, v in prev.items()},
                            {k: int(v == "right") for k, v in d.items()},
                        )
                        scores.append(
                            {
                                "arm": arm,
                                "policy": policy,
                                "view": view,
                                "mode": mode,
                                "choice": m,
                                **{k: c[k] for k in ("right", "wrong", "withheld")},
                                "new_errors": sum(
                                    v == "wrong" and prev[k] != "wrong"
                                    for k, v in d.items()
                                ),
                                "errors_removed": sum(
                                    v != "wrong" and prev[k] == "wrong"
                                    for k, v in d.items()
                                ),
                                **compare,
                            }
                        )
    save(out / "scores.csv", scores)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
