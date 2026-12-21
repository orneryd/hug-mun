"""Evaluate source retrieval, answer accuracy and abstentions separately."""

import sys
from collections import defaultdict
from itertools import pairwise, permutations
from pathlib import Path

from clauses import csv_rows
from hint_duration import days
from identity_slots_dates import verify
from intact_score import paired
from measure import save
from reader import load
from resolve_audit import labels

from lookup import ARMS


def hit(items, groups, ordered=False):
    if not groups:
        return False
    keys = [int(k[1:]) for k, j in items]
    pairs = pairwise(keys[:2]) if ordered else permutations(keys, 2)
    return any(a != b and a in groups[0] and b in groups[1] for a, b in pairs)


def outcomes(rows):
    correct = sum(a == b for a, b in rows)
    held = sum(a is None for a, b in rows)
    return {
        "n": len(rows),
        "correct": correct,
        "wrong": len(rows) - held - correct,
        "held": held,
    }


def trials(s, out, pred):
    top = {m: {} for m in (*ARMS, "offered")}
    results = defaultdict(dict)
    attempts = defaultdict(list)
    seen = set()
    for key, q, _, groups in labels(s / "beam-full-2026-12-17"):
        scope, idx = key.rsplit("-", 1)
        rows = load(out / "lists" / (scope + ".json"))
        [(n, r)] = [(n, r) for n, r in rows.items() if q["question"] == r["q"]]
        assert n not in seen
        seen.add(n)
        corr = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")[
            "temporal_reasoning"
        ][int(idx) - 1]
        assert q["question"] == corr["question"]
        obj = pred.get(n, {})
        if groups:
            for m in ARMS:
                top[m][n] = int(hit(r["choice"][m], groups))
            top["offered"][n] = int(any(hit(p, groups) for p in r["links"]))
        for version, rubric in [("original", q), ("corrected", corr)]:
            target = days(rubric["rubric"][0])
            if target is None:
                continue
            results[version, "direct", "reader"][n] = (obj.get("gap"), target)
            for m in (*ARMS, "source"):
                rec = obj.get(m, {})
                chosen = rec.get("addresses", [])
                valid = hit(chosen, groups)
                available = hit(r["choice"]["Pair" if m == "source" else m], groups)
                strict = rec.get("days") if rec.get("years") else None
                attempts[version, m].append(
                    {
                        "routed": int(bool(obj)),
                        "mapped": int(bool(groups)),
                        "both_shown": int(bool(obj) and available),
                        "picked": int(bool(rec)),
                        "both_picked": int(valid),
                        "in_label_order": int(hit(chosen, groups, True)),
                        "explicit_selected": int(bool(rec.get("years"))),
                        "both_explicit": int(valid and strict is not None),
                        "both_strict_correct": int(valid and strict == target),
                        "both_conditional_correct": int(
                            valid and rec.get("days") == target
                        ),
                    }
                )
                for policy, value in [
                    ("explicit", strict),
                    ("conditional", rec.get("days")),
                ]:
                    results[version, m, policy][n] = (value, target)
    assert len(seen) == 200 and len(top["single"]) == 195
    save(
        out / "shortlist.csv",
        [
            dict(
                method=m,
                both=sum(rows.values()),
                **paired({n: (top["single"][n], v) for n, v in rows.items()}),
            )
            for m, rows in top.items()
        ],
    )
    save(
        out / "selection.csv",
        [
            dict(
                version=v,
                method=m,
                n=len(rows),
                **{k: sum(r[k] for r in rows) for k in rows[0]},
            )
            for (v, m), rows in attempts.items()
        ],
    )
    save(
        out / "elapsed.csv",
        [
            dict(version=v, method=m, years=y, **outcomes(list(rows.values())))
            for (v, m, y), rows in results.items()
        ],
    )


def police(notes, out, pred):
    key = {
        r["id"]: int(r["truth_minute"])
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    rows = defaultdict(list)
    for pair, methods in pred.items():
        a, b = pair.split("-")
        for m, opts in methods.items():
            rows[m].append((opts[0] if len(opts) == 1 else None, abs(key[a] - key[b])))
    save(out / "minutes.csv", [dict(method=m, **outcomes(v)) for m, v in rows.items()])


def layout(out):
    valid = {
        (r["method"], r["name"]): r
        for r in csv_rows(out / "evidence.csv")
        if r["status"] == "valid"
    }
    names = {n for _, n in valid}
    assert len(names) == 1444
    changes = []
    for m in ARMS:
        for field in ("present", "full"):
            pairs = {
                n: tuple(
                    int(valid[x, n][field] == valid[x, n]["refs"]) for x in ("prior", m)
                )
                for n in names
            }
            changes.append(dict(method=m, field=field, **paired(pairs)))
    save(out / "comparisons.csv", changes)
    routes = csv_rows(out / "routes.csv")
    save(
        out / "search.csv",
        [
            dict(
                questions=len(routes),
                multi=sum(int(r["parts"]) > 1 for r in routes),
                linked=sum(int(r["pairs"]) > 0 for r in routes),
                **{
                    k: sum(int(r[k]) for r in routes)
                    for k in ("day", "pairs", "guided", "different", "different8")
                },
            )
        ],
    )


if __name__ == "__main__":
    s, notes, out = map(Path, sys.argv[1:])
    verify(notes, out, "predictions-seal.csv", "literal-evidence")
    verify(notes, out, "lists-seal.csv", "literal-evidence")
    pred = load(out / "predictions.json")
    trials(s, out, pred["beam"])
    police(notes, out, pred["minutes"])
    layout(out)
