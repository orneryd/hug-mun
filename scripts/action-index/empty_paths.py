"""Explain empty guided results. Keep the one-ended read a separate diagnostic."""

import sys
from pathlib import Path

import numpy as np
from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from measure import save
from packet import bank_for, checks
from reader import load
from reading import unpack_page
from repeated_content import bag, reference, words
from role_match_score import records
from window_pack import matrix

from choose import allocate
from fanout import search
from vehicle_actions import run as vehicles


def inspect(item, result):
    assert not result["Joint"] and not item["joint"]
    live = result["Live"]
    ranks = result["Flat"]
    touched = [i for i in item["flat"] if any(k in ranks for k in live[i])]
    both = [i for i in touched if all(k in ranks for k in live[i])]
    return (
        {
            "pairs": len(live),
            "ranked_nodes": len(ranks),
            "one_end": len(touched) - len(both),
            "both": len(both),
            "within_width": sum(live[i][0] in ranks[:32] for i in both),
        },
        touched,
    )


def audit(s, notes, prior, out):
    verify(notes, out, "winners.csv", "action-index")
    verify(notes, out, "vehicle-seal.csv", "action-index")
    logs = []
    restored = {}
    verify(notes, out, "seal.csv", "action-index")

    def inspect_case(stage, report, item, result):
        if item["joint"]:
            return item
        stats, touched = inspect(item, result)
        logs.append({"stage": stage, "case": report, **stats})
        return dict(item, joint=touched)

    rows = vehicles(s, notes, prior, out, inspect=inspect_case)
    previous = csv_rows(out / "vehicles.csv")
    for r, old in zip(rows, previous, strict=True):
        if old["guided"] == "1":
            assert {k: str(v) for k, v in r.items()} == old
    save(out / "single-end.csv", [r for r in rows if r["method"] == "Pair"])
    graphs, _ = checks(notes)
    with graph(out / "graph") as execute:
        for record in csv_rows(out / "winners.csv"):
            path = out / record["file"]
            for name, item in load(path).items():
                if not item["pairs"] or item["joint"]:
                    continue
                scope, idx = name.rsplit("-", 1)
                bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
                index = load(out / "actions" / path.name)
                obs = load(out / "observations" / path.name)
                q = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")[
                    int(idx) - 1
                ]["question"]
                with np.load(matrix(s, scope)) as data:
                    vec = data["a"]
                loc = {k: i for i, k in enumerate(bank)}
                captured = []

                def track(req, captured=captured):
                    r = execute(req)
                    captured.append(r)
                    return r

                replay = search(
                    track,
                    bank,
                    index,
                    obs,
                    item["pairs"],
                    q,
                    vec[len(bank) + int(idx) - 1].tolist(),
                    lambda k, vec=vec, loc=loc: vec[loc[k]].tolist(),
                )
                assert replay == item
                stats, touched = inspect(item, captured[0])
                original = load(out / "pack" / path.name)[name]["Pair"]
                new, usage, _ = allocate(
                    bank, obs, original["rows"], dict(item, joint=touched), "Pair", q
                )
                restored[name] = (q, original, new, usage)
                logs.append({"stage": "BEAM", "case": name, **stats})
    save(out / "empty.csv", logs)
    # No labels are opened before both layouts and their source addresses exist.
    comparisons = []
    for name, cat, width, _, refs, bank, _, _, rubric in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or name not in restored:
            continue
        q, old, new, stats = restored.pop(name)
        edited = load(
            s / "event-spans-v1/corrected" / name.rsplit("-", 1)[0] / "rubrics.json"
        )
        (alt,) = [r["rubric"] for r in edited[cat] if r["question"] == q]
        for version, lines in (("original", rubric), ("corrected", alt)):
            target = (reference(lines) - bag(q)) & words(bank, refs)
            before = unpack_page(bank, old)[2]
            after = unpack_page(bank, new)[2]
            assert before.keys() == after.keys()
            comparisons.append(
                {
                    "name": name,
                    "category": cat,
                    "version": version,
                    "used": stats["used"],
                    "chars": stats["chars"],
                    "displaced": stats["displaced"],
                    "targets": len(target),
                    "before": len(target & words(before, refs)),
                    "after": len(target & words(after, refs)),
                }
            )
        if not restored:
            break
    assert not restored
    save(out / "empty-beam.csv", comparisons)
    key = {
        r["id"]: int(r["index"])
        for r in csv_rows(notes / "missing-fields/fragments.csv")
    }
    summary = []
    for stage in ("arrival", "final"):
        part = [r for r in rows if r["stage"] == stage and r["method"] == "Pair"]
        assert len(part) == 18
        found = first = extra = 0
        for r in part:
            idx = key[r["report"]]
            hits = list(map(int, r["destinations"].split()))
            correct = idx > 0 and idx in hits
            found += correct
            first += int(correct and hits[0] == idx)
            extra += len(hits) - correct
        summary.append(
            {
                "stage": stage,
                "hidden": sum(v > 0 for v in key.values()),
                "found": found,
                "first": first,
                "extra": extra,
                "max_chars": max(r["chars"] for r in part),
            }
        )
    save(out / "rescued.csv", summary)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
