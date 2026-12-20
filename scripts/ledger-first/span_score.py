"""Read reference metadata only after the complete, blind source selection is sealed."""

import ast
import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq
from attach_score import compatible, reference
from choice_gate import code
from choice_score import paired
from clauses import csv_rows
from competing_audit import interval
from dial_score import movement_counts
from dual_pack import sources
from dual_score import police
from measure import files, group_sources, save, sha, unpack
from reader import load
from span_read import ARMS, bag


def ordering(groups, rubric, selected):
    # Resolve each group to the earliest represented alternative. Require every
    # possible occurrence for a repeated identifier. Abstain from ordering ties.
    positions = []
    lexical = 0
    aligned = (
        isinstance(rubric, list)
        and len(rubric) == len(groups)
        and all(isinstance(x, str) for x in rubric)
    )
    for i, g in enumerate(groups):
        options = [o for o in g if o and all(k in selected for k in o)]
        pos = min((max(int(k[1:]) for k in o) for o in options), default=None)
        positions.append(pos)
        if aligned:
            wanted = {w for w in bag(rubric[i]) if len(w) > 2}
            lexical += int(
                any(
                    all(any(bag(x[2]) & wanted for x in selected[k]) for k in o)
                    for o in options
                )
            )
    matches = sum(p is not None for p in positions)
    pairs = list(combinations(positions, 2))
    comparable = [(a, b) for a, b in pairs if a is not None and b is not None]
    return {
        "groups": len(groups),
        "hit": matches,
        "complete": int(matches == len(groups)),
        "aligned": int(aligned),
        "lexical": lexical,
        "pairs": len(pairs),
        "ordered": sum(a < b for a, b in comparable),
        "reversed": sum(a > b for a, b in comparable),
        "tied": sum(a == b for a, b in comparable),
    }


def dates(q, groups, selected):
    if not all(any(g) for g in groups) or any(len(o) > 1 for g in groups for o in g):
        return None
    endpoints = []
    for g, dt in zip(groups, reference(q), strict=True):
        endpoints.append(
            {
                (k, x[0])
                for o in g
                for k in o
                for x in selected.get(k, [])
                if any(compatible(d, dt) for d in x[5])
            }
        )
    return paired(*endpoints)


def compare(results, fn):
    return {r["name"]: fn(r) for r in results}


def summarize(
    lab,
    all_rows,
    orders,
    temporal,
    arms=ARMS,
    baseline_arm="hybrid",
    contrast=("compact", "reserve"),
):
    save(lab / "orders.csv", orders)
    save(lab / "days.csv", temporal)
    totals = []
    changes = []
    for arm in arms:
        rows = [r for r in orders if r["arm"] == arm]
        assert len(rows) == 200
        totals.append(
            {
                "arm": arm,
                **{
                    key: sum(r[key] for r in rows)
                    for key in rows[0]
                    if key not in ("name", "arm")
                },
                "mean_pct": round(100 * mean(r["hit"] / r["groups"] for r in rows), 3),
                "lexical_den": sum(r["groups"] for r in rows if r["aligned"]),
                "calendar": sum(r["calendar"] for r in temporal if r["arm"] == arm),
            }
        )
    for name, panel, fn in (
        ("complete", orders, lambda r: r["complete"]),
        ("coverage", orders, lambda r: r["hit"] / r["groups"]),
        ("ordered", orders, lambda r: r["ordered"] / max(1, r["pairs"])),
        (
            "lexical",
            [r for r in orders if r["aligned"]],
            lambda r: r["lexical"] / r["groups"],
        ),
        ("calendar", temporal, lambda r: r["calendar"]),
        ("suite", [r for r in all_rows if r["valid"]], lambda r: r["all"]),
    ):
        baseline = compare([r for r in panel if r["arm"] == baseline_arm], fn)
        for arm in arms:
            if arm == baseline_arm:
                continue
            data = compare([r for r in panel if r["arm"] == arm], fn)
            changes.append(
                {
                    "arm": arm,
                    "metric": name,
                    "before_pct": round(100 * mean(baseline.values()), 3),
                    "after_pct": round(100 * mean(data.values()), 3),
                    **interval(baseline, data),
                }
            )
    for key, panel, metric in (
        ("complete", orders, "complete"),
        ("calendar", temporal, "calendar"),
        ("suite", [r for r in all_rows if r["valid"]], "all"),
    ):
        a, b = [
            compare([r for r in panel if r["arm"] == arm], lambda r, key=metric: r[key])
            for arm in contrast
        ]
        changes.append(
            {
                "arm": contrast[1] + "_vs_" + contrast[0],
                "metric": key,
                "before_pct": round(100 * mean(a.values()), 3),
                "after_pct": round(100 * mean(b.values()), 3),
                **interval(a, b),
            }
        )
    save(lab / "summary.csv", totals)
    save(lab / "paired.csv", changes)
    cells = []
    for category in ["all"] + sorted({r["category"] for r in all_rows}):
        for arm in arms:
            sub = [
                r
                for r in all_rows
                if r["arm"] == arm and (category == "all" or r["category"] == category)
            ]
            cells.append(
                {
                    "category": category,
                    "arm": arm,
                    "n": len(sub),
                    **{k: sum(r[k] for r in sub) for k in ("valid", "any", "all")},
                    "mean_turns": round(mean(r["turns"] for r in sub), 2),
                    "mean_chars": round(mean(r["chars"] for r in sub), 2),
                    "max_chars": max(r["chars"] for r in sub),
                }
            )
    save(lab / "suite.csv", cells)


def fictional(notes, lab):
    cases = csv_rows(lab / "fiction.csv")
    assert len(cases) == 240 and all(x["intact"] == "1" for x in cases)
    _, bank = load(lab / "graph/fiction.json")
    prior = notes / "temporal-assertion-choice"
    previous = csv_rows(prior / "reports.csv")
    reports = []
    for i, (row, r) in enumerate(
        zip(csv_rows(notes / "temporal-agreement/reports.csv"), previous, strict=True),
        1,
    ):
        assert row["id"] == r["report"]
        parts = bank[str(i)]
        j = int(r["pick"])
        local = code(parts[j - 1][2]) if j else 0
        full = code(row["text"])
        reports.append(
            {
                "report": row["id"],
                "pick": j,
                "deterministic": full,
                "local": local,
                "qwen": local if local == full else 0,
            }
        )
    save(lab / "reports.csv", reports)
    police(notes, lab)
    rows = [{"cut": cut, **r} for cut in ("arrival", "final") for r in reports]
    save(
        lab / "controls.csv",
        movement_counts(notes, rows, ["deterministic", "local", "qwen"]),
    )
    assert sha(lab / "controls.csv") == sha(prior / "controls.csv")


def score(
    s,
    notes,
    lab,
    study="temporal-event-spans",
    arms=ARMS,
    baseline="hybrid",
    contrast=("compact", "reserve"),
):
    seal = notes / study / "extended.csv"
    assert sha(lab / "extended.csv") == sha(seal)
    for r in csv_rows(seal):
        assert sha(lab / r["file"]) == r["sha256"]
    graphs = {r["scope"]: r["sha"] for r in csv_rows(lab / "graphs.csv")}
    views = {r["scope"]: r["sha"] for r in csv_rows(lab / "views.csv")}
    for scope, value in graphs.items():
        assert sha(lab / "graph" / (scope + ".json")) == value
    prior = {
        r["name"]: r for r in csv_rows(notes / "temporal-dual-evidence/pack-hits.csv")
    }
    src = s / "beam-full-2026-12-17/sources"
    results = []
    orders = []
    temporal = []
    with (lab / "check.jsonl").open("w") as proof:
        for level, path in files(src / "100K/data.parquet", src, src / "10M"):
            for batch in pq.ParquetFile(path).iter_batches(
                batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
            ):
                raw = batch.to_pylist()[0]
                scope = f"{level}-{int(raw['conversation_id']):02}"
                turns = list(unpack(raw["chat"]))
                index = defaultdict(list)
                for i, t in enumerate(turns, 1):
                    index[t["id"]].append(
                        ("u" if t["role"] == "user" else "a") + str(i)
                    )
                view = lab / "view" / (scope + ".json")
                assert sha(view) == views.pop(scope)
                _, graph = load(lab / "graph" / (scope + ".json"))
                bank = {"u" + t: xs for t, xs in graph.items()}
                bound = 0
                offsets = {}
                for k, xs in bank.items():
                    offsets[k] = bound
                    bound += len(xs)
                tasks = ast.literal_eval(raw["probing_questions"])
                qs = [(cat, q) for cat, g in tasks.items() for q in g]
                blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
                for num, ((cat, q), record, inputs) in enumerate(
                    zip(qs, load(view), blind, strict=True), 1
                ):
                    name = f"{scope}-{num}"
                    old = prior.pop(name)
                    assert inputs["question"] == q["question"] and list(record) == list(
                        arms
                    )
                    status, refs = sources(q.get("source_chat_ids"), index)
                    assert status == old["status"]
                    if cat in ("event_ordering", "temporal_reasoning"):
                        groups = group_sources(q, turns)
                    for arm, (chars, h, pointers) in record.items():
                        ids = [
                            offsets[k] + i + 1 for k, v in pointers.items() for i in v
                        ]
                        assert all(
                            0 <= i < len(bank[k])
                            for k, v in pointers.items()
                            for i in v
                        )
                        proof.write(json.dumps([bound, [chars, ids]]) + "\n")
                        chosen = {
                            k: [
                                bank[k][i]
                                for i in v
                                if any(c.isalnum() for c in bank[k][i][2])
                            ]
                            for k, v in pointers.items()
                        }
                        selected = {k: v for k, v in chosen.items() if v}
                        r = {
                            "name": name,
                            "arm": arm,
                            "category": cat,
                            "chars": chars,
                            "turns": len(selected),
                            "valid": int(status == "valid"),
                            "any": int(bool(refs & selected.keys())),
                            "all": int(bool(refs) and refs <= selected.keys()),
                        }
                        if arm == "hybrid":
                            assert (
                                h == old["base_digest"]
                                and str(r["all"]) == old["base_all"]
                                and str(r["any"]) == old["base_any"]
                            )
                        results.append(r)
                        if cat == "event_ordering":
                            orders.append(
                                {
                                    "name": name,
                                    "arm": arm,
                                    **ordering(groups, q["rubric"], selected),
                                }
                            )
                        if cat == "temporal_reasoning":
                            got = dates(q, groups, selected)
                            if got is not None:
                                temporal.append(
                                    {"name": name, "arm": arm, "calendar": got}
                                )
    assert not views and not prior and len(results) == 12000 and len(temporal) == 1170
    summarize(lab, results, orders, temporal, arms, baseline, contrast)
    fictional(notes, lab)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
