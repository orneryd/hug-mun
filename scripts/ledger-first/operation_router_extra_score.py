"""Score the frozen breadth, dimension and uncertainty extensions."""

import ast
import re
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from competing_audit import interval
from dual_pack import sources
from identity_slots_dates import verify
from measure import files, group_sources, save, unpack
from operation_router_dense import restore_compact
from operation_router_more import SIZES
from operation_router_pack import NAME, restore
from operation_router_trial import compare
from reader import load
from recursive_reports import READERS
from span_read import bag
from span_score import dates, ordering


def score_clocks(notes, lab):
    key = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    results = []
    cases = csv_rows(lab / "intervals.csv")
    for cut, radius in product(("arrival", "final"), ("0", "1", "2", "5")):
        c = Counter()
        for r in cases:
            if r["cut"] != cut or r["epsilon"] != radius:
                continue
            a, b = key[r["a"]], key[r["b"]]
            if a["origin"] != a["id"] or b["origin"] != b["id"]:
                assert r["answer"] == "U"
                continue
            expected = compare(a["truth_minute"], b["truth_minute"])
            c["n"] += 1
            if r["answer"] == "U":
                c["withheld"] += 1
            elif int(r["answer"]) == expected:
                c["correct"] += 1
            else:
                c["wrong"] += 1
        assert c["n"] == 153
        results.append(
            dict(
                cut=cut,
                minutes=radius,
                **{k: c[k] for k in ("n", "correct", "wrong", "withheld")},
            )
        )
    save(lab / "sensitivity.csv", results)


def score_units(s, prior, lab):
    results = []
    for r in csv_rows(lab / "units.csv"):
        if r["raw"] == "U":
            continue
        scope, num = r["name"].rsplit("-", 1)
        for view, p in (
            ("original", s / "beam-full-2026-12-17/data"),
            ("corrected-v1", prior / "corrected"),
        ):
            records = load(p / scope / "rubrics.json")
            text = [q for group in records.values() for q in group][int(num) - 1][
                "rubric"
            ][0]
            result = {"view": view, "name": r["name"]}
            for k in ("raw", "answer"):
                match = re.search(
                    r"\b" + re.escape(r[k]) + r"\s*" + re.escape(r["unit"]) + r"s?\b",
                    text,
                    re.IGNORECASE,
                )
                result[k] = "withheld" if r[k] == "U" else "match" if match else "miss"
            results.append(result)
    save(lab / "unit-check.csv", results)


def stronger(groups, rubric, selected):
    total = 0
    for g, text in zip(groups, rubric, strict=True):
        words = {w for w in bag(text) if len(w) > 2}
        total += any(
            o
            and all(
                any(len(bag(x[2]) & words) >= 2 for x in selected.get(k, [])) for k in o
            )
            for o in g
        )
    return total


def score(s, notes, prior, lab):
    verify(notes, lab, "extra-seal.csv", NAME)
    verify(notes, lab, "dense-seal.csv", NAME)
    score_clocks(notes, lab)
    score_units(s, prior, lab)
    routes = {
        (r["name"], r["arm"]): r
        for r in csv_rows(lab / "routes.csv")
        if r["route"] == "sequence"
    }
    rows = []
    projected = []
    src = s / "beam-full-2026-12-17/sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            scope = f"{split}-{int(raw['conversation_id']):02}"
            file = scope + ".json"
            turns = list(unpack(raw["chat"]))
            index = defaultdict(list)
            for z, t in enumerate(turns, 1):
                index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(z))
            bank = {"u" + k: v for k, v in load(prior / "graph" / file)[1].items()}
            tasks = [
                (cat, q)
                for cat, group in ast.literal_eval(raw["probing_questions"]).items()
                for q in group
            ]
            dense = load(lab / "dense" / file)
            initial = load(prior / "view" / file)
            clips = load(lab / "clips" / file)
            extra = load(lab / "extra" / file)
            for i, (cat, q) in enumerate(tasks, 1):
                n = f"{scope}-{i}"
                if (n, READERS[0]) not in routes:
                    continue
                status, refs = sources(q.get("source_chat_ids"), index)
                if cat in ("event_ordering", "temporal_reasoning"):
                    groups = group_sources(q, turns)
                for arm in READERS:
                    routes.pop((n, arm))
                    original = initial[i - 1][arm][2]
                    original_text = {
                        k: [
                            bank[k][j]
                            for j in ids
                            if any(c.isalnum() for c in bank[k][j][2])
                        ]
                        for k, ids in original.items()
                    }
                    selections = [
                        (
                            "original",
                            192,
                            {k: xs for k, xs in original_text.items() if xs},
                        )
                    ]
                    for limit, method in product((192, *SIZES), ("short", "dense")):
                        _, content = restore_compact(
                            bank, dense.pop(f"{n}_{arm}_{limit}_{method}")
                        )
                        selections.append((method, limit, content))
                    for method, limit, content in selections:
                        if cat == "event_ordering":
                            metrics = ordering(groups, q["rubric"], content)
                            strength = (
                                stronger(groups, q["rubric"], content)
                                if metrics["aligned"]
                                else 0
                            )
                            projected.append(
                                dict(
                                    name=n,
                                    arm=arm,
                                    method=method,
                                    limit=limit,
                                    stronger=strength,
                                    **metrics,
                                )
                            )
                    for limit in (192, *SIZES):
                        parts = (
                            clips[i - 1][arm]
                            if limit == 192
                            else extra.pop(f"{n}_{arm}_{limit}")
                        )
                        cost, selected = restore(bank, parts)
                        r = {
                            "name": n,
                            "split": split,
                            "arm": arm,
                            "limit": limit,
                            "chars": cost,
                            "turns": len(selected),
                            "category": cat,
                            "valid": int(status == "valid"),
                            "all": int(bool(refs) and refs <= selected.keys()),
                            "complete": 0,
                            "hit": 0,
                            "groups": 0,
                            "lexical": 0,
                            "stronger": 0,
                            "calendar": 0,
                        }
                        if cat == "event_ordering":
                            metrics = ordering(groups, q["rubric"], selected)
                            for k in ("complete", "hit", "groups", "lexical"):
                                r[k] = metrics[k]
                            if metrics["aligned"]:
                                r["stronger"] = stronger(groups, q["rubric"], selected)
                        if cat == "temporal_reasoning":
                            r["calendar"] = int(dates(q, groups, selected) or 0)
                        rows.append(r)
            assert not extra and not dense
    assert not routes
    save(lab / "breadth.csv", rows)
    totals = []
    for arm in READERS:
        for limit in (192, *SIZES):
            subset = [r for r in rows if r["arm"] == arm and r["limit"] == limit]
            target = {
                r["name"]: r["complete"]
                for r in subset
                if r["category"] == "event_ordering"
            }
            assert len(target) == 200
            if limit == 192:
                baseline = target
            totals.append(
                dict(
                    arm=arm,
                    limit=limit,
                    **{
                        k: sum(r[k] for r in subset)
                        for k in (
                            "valid",
                            "all",
                            "complete",
                            "hit",
                            "groups",
                            "lexical",
                            "stronger",
                            "calendar",
                        )
                    },
                    **interval(baseline, target),
                )
            )
    save(lab / "extended.csv", totals)
    save(lab / "projected.csv", projected)
    strengths = []
    for arm in READERS:
        base = {
            r["name"]: r["complete"]
            for r in rows
            if r["arm"] == arm
            and r["limit"] == 192
            and r["category"] == "event_ordering"
        }
        for method, limit in [
            ("original", 192),
            *product(("short", "dense"), (192, *SIZES)),
        ]:
            block = [
                r
                for r in projected
                if r["arm"] == arm and r["limit"] == limit and r["method"] == method
            ]
            assert len(block) == 200
            strengths.append(
                dict(
                    arm=arm,
                    method=method,
                    limit=limit,
                    **{
                        k: sum(r[k] for r in block)
                        for k in ("complete", "hit", "lexical", "stronger")
                    },
                    **interval(base, {r["name"]: r["complete"] for r in block}),
                )
            )
    save(lab / "strength.csv", strengths)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
