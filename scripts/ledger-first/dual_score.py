"""Paired diagnostics for the protected shortlist, controls and source budget."""

import sys
from collections import Counter
from pathlib import Path

from attach_score import compatible, reference
from choice_ingest import rows
from choice_reader import shortlist
from choice_score import paired, score
from clauses import csv_rows
from competing_audit import interval
from dual_pack import ARMS, excerpts
from measure import save
from reader import load
from resolve_audit import labels
from window_pack import questions
from witness_gate import requests


def candidates(s, notes, lab):
    asks = questions(s, notes)
    ledger = load(lab / "ledger.json")
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    hits = []
    for row in rows(notes):
        name = row["name"]
        groups, days = refs[name]
        if not groups:
            continue
        group = ledger[name.rsplit("-", 1)[0]]
        bank = [a for t in row["turns"].split() for a in group[t]]
        dated = [i for i, a in enumerate(bank) if a["dates"]]
        target = requests(asks[name])
        dates = [
            [dated[j] for j in ids]
            for ids in shortlist([bank[i] for i in dated], target, 12)
        ]
        identities = list(shortlist(bank, target, 12))
        union = [
            list(dict.fromkeys(d[:6] + i[:6]))
            for d, i in zip(dates, identities, strict=True)
        ]
        hit = {"name": name}
        for arm, options in (
            ("date6", [d[:6] for d in dates]),
            ("date12", dates),
            ("all12", identities),
            ("union", union),
        ):
            sources = [
                [i for i in ids if bank[i]["turn"] in g]
                for ids, g in zip(options, groups, strict=True)
            ]
            compatible_days = [
                [i for i in ids if any(compatible(t[:3], dt) for t in bank[i]["dates"])]
                for ids, dt in zip(sources, days, strict=True)
            ]
            hit[arm + "_n"] = sum(map(len, options))
            hit[arm + "_source"] = paired(*sources)
            hit[arm + "_calendar"] = paired(*compatible_days)
        hits.append(hit)
    assert len(hits) == 195
    save(lab / "availability.csv", hits)
    comparisons = []

    def compare(metric, arm, before, after):
        comparisons.append(
            dict(
                metric=metric,
                arm=arm,
                before=sum(before.values()),
                after=sum(after.values()),
                **interval(before, after),
            )
        )

    for metric in ("source", "calendar"):
        for arm in ("union", "date12", "all12"):
            compare(
                metric,
                arm,
                *[
                    {r["name"]: r[k + "_" + metric] for r in hits}
                    for k in ("date6", arm)
                ],
            )
    prior = notes / "temporal-assertion-choice"
    for method in ("first", "qwen"):
        compare(
            "selected",
            method,
            *[
                {r["name"]: int(r[method]) for r in csv_rows(path / "hits.csv")}
                for path in (prior, lab)
            ],
        )
    for view in ("original", "corrected-v1"):
        for result in ("right", "wrong"):
            compare(
                view,
                result,
                *[
                    {
                        r["name"]: int(r["qwen_strict"] == result)
                        for r in csv_rows(path / "outcomes.csv")
                        if r["view"] == view and r["mode"] == "expanded"
                    }
                    for path in (prior, lab)
                ],
            )
    save(lab / "changes.csv", comparisons)


def police(notes, lab):
    reports = csv_rows(notes / "temporal-agreement/reports.csv")
    docs = {
        r["id"]: (i, r["received"], r["text"], "") for i, r in enumerate(reports, 1)
    }
    assert len(docs) == 20
    routes = csv_rows(notes / "temporal-origin-intersection/early/distinct.csv")
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    assert csv_rows(lab / "reports.csv") == csv_rows(
        notes / "temporal-assertion-choice/reports.csv"
    )
    results = []
    for cut in ("arrival", "final"):
        counts = Counter()
        for r in routes:
            if r["view"] != "original" or r["cut"] != cut:
                continue
            rid = r["report"]
            visible = [
                k
                for k, d in docs.items()
                if cut == "final" or int(d[1]) <= int(docs[rid][1])
            ]
            for arm in ARMS:
                _, seen, _ = excerpts(docs, visible, arm)
                assert seen == {k: len(docs[k][2]) for k in visible}
            if keys[rid]["origin"] != rid:
                assert r["answer"] == "0"
                counts["relay"] += 1
                continue
            counts["n"] += 1
            counts["withheld"] += r["answer"] == "0"
            counts["in_set"] += keys[rid]["entity"][1:] in r["options"].split()
            counts[
                "correct"
                if keys[rid]["entity"] == "v" + r["answer"]
                else "wrong"
                if int(r["answer"])
                else r["reason"]
            ] += 1
        assert counts["n"] == 18 and counts["relay"] == 2
        results.append(
            dict(
                cut=cut,
                **{
                    k: counts[k]
                    for k in (
                        "n",
                        "correct",
                        "wrong",
                        "ambiguous",
                        "conflict",
                        "unknown",
                        "withheld",
                        "in_set",
                        "relay",
                    )
                },
            )
        )
    for new, old in zip(
        results,
        csv_rows(notes / "temporal-attention-window/results/vehicles.csv"),
        strict=True,
    ):
        assert all(str(new[k]) == v for k, v in old.items())
    save(lab / "vehicles.csv", results)


if __name__ == "__main__":
    s, notes, lab = map(Path, sys.argv[1:])
    score(s, notes, lab, lab / "corrected", study="temporal-dual-evidence")
    candidates(s, notes, lab)
    police(notes, lab)
