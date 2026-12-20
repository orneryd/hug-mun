"""Follow-up. Change which assertions are eligible before ranking, never copy dates."""

import sys
from collections import Counter
from pathlib import Path

from attach_score import compatible, reference
from choice_gate import encode, pair
from choice_ingest import rows
from choice_reader import payload, shortlist, size
from choice_score import paired
from clauses import csv_rows
from competing_audit import interval
from dial_score import movement_counts
from hint_duration import days
from measure import save, sha
from qualified_follow import expanded
from reader import load
from resolve_audit import labels
from source_reader_score import outcome
from window_pack import questions
from witness_gate import requests


def alternate(dated, all_items):
    return list(
        dict.fromkeys(
            x
            for pair in zip(dated + [None] * 6, all_items + [None] * 6)
            for x in pair
            if x is not None
        )
    )[:6]


def rankings(s, notes, lab):
    asks = questions(s, notes)
    ledger = load(lab / "ledger.json")
    for row in rows(notes):
        n = row["name"]
        group = ledger[n.rsplit("-", 1)[0]]
        bank = [a for t in row["turns"].split() for a in group[t]]
        targets = requests(asks[n])
        dated = [i for i, a in enumerate(bank) if a["dates"]]
        original = [
            [dated[j] for j in ids]
            for ids in shortlist([bank[i] for i in dated], targets)
        ]
        whole = list(shortlist(bank, targets))
        blend = [alternate(a, b) for a, b in zip(original, whole, strict=True)]
        for arm, lists in (("dated", original), ("all", whole), ("interleave", blend)):
            chars = sum(
                size(payload(asks[n][0], t, [bank[i] for i in ids], False))
                for t, ids in zip(targets, lists, strict=True)
            )
            assert chars <= 16000
            values = [
                encode(bank, ids[0] if ids else -1, t)[0]
                for t, ids in zip(targets, lists, strict=True)
            ]
            yield n, arm, bank, lists, chars, pair(*values, True)


def run(s, notes, lab, overlay):
    for r in csv_rows(notes / "temporal-assertion-choice/seal.csv"):
        assert sha(lab / r["file"]) == r["sha256"]
    picks = list(rankings(s, notes, lab))
    fixed = {
        r["name"]: r["strict"]
        for r in csv_rows(lab / "decisions.csv")
        if r["arm"] == "first"
    }
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    results = []
    scores = []
    for n, arm, bank, lists, chars, value in picks:
        reply = "U" if value is None else str(value)
        if arm in ("dated", "interleave"):
            assert reply == fixed[n]
        else:
            scope, num = n.rsplit("-", 1)
            for view, root in (
                ("original", s / "beam-full-2026-12-17/data"),
                ("corrected-v1", overlay),
            ):
                text = load(root / scope / "rubrics.json")["temporal_reasoning"][
                    int(num) - 1
                ]["rubric"][0]
                for mode, parser in (("strict", days), ("expanded", expanded)):
                    target = parser(text)
                    if target is not None:
                        scores.append((view, mode, outcome(reply, target)))
        groups, dates = refs[n]
        if not groups:
            continue
        source = [
            [j for j in ids if bank[j]["turn"] in group]
            for ids, group in zip(lists, groups, strict=True)
        ]
        calendar = [
            [j for j in ids if any(compatible(x[:3], dt) for x in bank[j]["dates"])]
            for ids, dt in zip(source, dates, strict=True)
        ]
        first = [
            [ids[0]] if ids and ids[0] in g else []
            for ids, g in zip(lists, source, strict=True)
        ]
        results.append(
            {
                "name": n,
                "arm": arm,
                "chars": chars,
                "source": paired(*source),
                "calendar": paired(*calendar),
                "first": paired(*first),
            }
        )
    stats = []
    for metric in ("source", "calendar", "first"):
        baseline = {r["name"]: r[metric] for r in results if r["arm"] == "dated"}
        assert len(baseline) == 195
        for arm in ("all", "interleave"):
            data = {r["name"]: r[metric] for r in results if r["arm"] == arm}
            stats.append(
                {
                    "metric": metric,
                    "arm": arm,
                    "before": sum(baseline.values()),
                    "after": sum(data.values()),
                    **interval(baseline, data),
                }
            )
    save(lab / "undated.csv", stats)
    totals = []
    for view, mode in sorted({(v, m) for v, m, _ in scores}):
        counts = Counter(c for v, m, c in scores if (v, m) == (view, mode))
        totals.append(
            {
                "view": view,
                "mode": mode,
                "right": counts["right"],
                "wrong": counts["wrong"],
                "withheld": counts["withheld"],
            }
        )
    save(lab / "undated-scores.csv", totals)
    reports = [
        {"cut": cut, **r}
        for cut in ("arrival", "final")
        for r in csv_rows(lab / "reports.csv")
    ]
    assert [
        {k: str(v) for k, v in r.items()}
        for r in movement_counts(notes, reports, ["deterministic", "local", "qwen"])
    ] == csv_rows(lab / "controls.csv")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
