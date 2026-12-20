"""Offline evaluation of locked packets and masked choices only."""

import ast
import shutil
import sys
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from competing_audit import interval
from dual_pack import sources
from elapsed_score import reports
from identity_slots_dates import verify
from measure import files, group_sources, save, sha, unpack
from operation_router_dense import restore_compact
from operation_router_score import numeric
from operation_router_trial import compare
from reader import load
from recursive_reports import READERS
from reopen_source_allocate import EXTRA
from reopen_source_graph import NAME, STUDY
from span_read import bag
from span_score import ordering

METHODS = ("clips", "short24", "full24", "ranked", "spread", *EXTRA)
CHOICES = ("pick_short", "pick_full")


def positions(groups, rubric, selected):
    rank = {k: i for i, k in enumerate(selected)}
    result = []
    for g, label in zip(groups, rubric, strict=True):
        wanted = {w for w in bag(label) if len(w) > 2}
        opts = [
            max(rank[k] for k in o)
            for o in g
            if o
            and all(
                any(len(bag(x[2]) & wanted) >= 2 for x in selected.get(k, []))
                for k in o
            )
        ]
        result.append(min(opts, default=None))
    return result


def choose_letters(row, content):
    code = row["letters"]
    keys = list(content)[: int(row["n"])]
    if code in ("invalid", "?"):
        return {}
    return {keys[i]: content[keys[i]] for i in (ord(letter) - 65 for letter in code)}


def evaluate(groups, rubric, selected):
    data = ordering(groups, rubric, selected)
    pos = positions(groups, rubric, selected) if data["aligned"] else []
    pairs = [(x, y) for x, y in combinations(pos, 2) if x is not None and y is not None]
    return {
        "turns": len(selected),
        "groups": len(groups),
        "hit": data["hit"],
        "complete": data["complete"],
        "aligned": data["aligned"],
        "eligible": len(pos),
        "supported": sum(x is not None for x in pos),
        "possible": len(pos) * (len(pos) - 1) // 2,
        "correct": sum(x < y for x, y in pairs),
        "reversed": sum(x > y for x, y in pairs),
        "ties": sum(x == y for x, y in pairs),
    }


def police(notes, router, lab):
    reports(notes, lab)
    for f in ("clocks.csv", "motion.csv"):
        assert sha(router / f) == sha(lab / f)
    key = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    out = []
    for cut, mode in product(
        ("arrival", "final"), ("explicit", "radius", "incident", "travel")
    ):
        c = Counter()
        for r in csv_rows(lab / "relation.csv"):
            if (r["cut"], r["mode"]) != (cut, mode):
                continue
            a, b = key[r["a"]], key[r["b"]]
            if a["origin"] != a["id"] or b["origin"] != b["id"]:
                assert r["answer"] == "U"
                c["relay"] += 1
                continue
            expected = compare(a["truth_minute"], b["truth_minute"])
            c["direct"] += 1
            c[
                "withheld"
                if r["answer"] == "U"
                else "correct"
                if int(r["answer"]) == expected
                else "wrong"
            ] += 1
        assert c["direct"] == 153 and c["relay"] == 37
        out.append(
            dict(
                cut=cut,
                mode=mode,
                **{
                    k: c[k] for k in ("direct", "correct", "wrong", "withheld", "relay")
                },
            )
        )
    save(lab / "police-order.csv", out)


def summarize(rows, lab):
    totals = []
    comparisons = []
    for arm in READERS:
        for subset in ("all", "pilot", "other"):
            if arm != READERS[0] and subset != "all":
                continue
            pool = [
                r
                for r in rows
                if r["arm"] == arm and (subset == "all" or r["subset"] == subset)
            ]
            series = {}
            for method in METHODS + (
                CHOICES + ("pick_short_show_full", "pick_full_show_short")
                if arm == READERS[0]
                else ()
            ):
                group = {r["name"]: r for r in pool if r["method"] == method}
                if subset == "all":
                    assert len(group) == 200
                series[method] = group
                totals.append(
                    dict(
                        arm=arm,
                        subset=subset,
                        method=method,
                        n=len(group),
                        **{
                            k: sum(r[k] for r in group.values())
                            for k in list(pool[0])[4:]
                        },
                    )
                )
            contrasts = [
                ("short24", "full24"),
                ("clips", "spread"),
                ("clips", "ranked"),
                *(("clips", x) for x in EXTRA),
                ("equal", "weighted"),
                ("weighted", "neighbors"),
            ]
            if arm == READERS[0]:
                contrasts.extend(
                    [
                        CHOICES,
                        ("pick_short_show_full", "pick_full"),
                        ("pick_short", "pick_full_show_short"),
                        ("full24", "pick_full"),
                        ("short24", "pick_short"),
                    ]
                )
            for a, b in contrasts:
                for col, den in (
                    ("complete", None),
                    ("supported", "eligible"),
                    ("correct", "possible"),
                ):
                    pair = [
                        {
                            k: r[col] / r[den] if den else r[col]
                            for k, r in series[method].items()
                            if not den or r[den]
                        }
                        for method in (a, b)
                    ]
                    if not pair[0]:
                        continue
                    comparisons.append(
                        dict(
                            arm=arm,
                            subset=subset,
                            before=a,
                            after=b,
                            measure=col,
                            delta_pp=round(
                                100
                                * sum(pair[1][k] - v for k, v in pair[0].items())
                                / len(pair[0]),
                                3,
                            ),
                            **interval(*pair),
                        )
                    )
    save(lab / "summary.csv", totals)
    save(lab / "comparisons.csv", comparisons)


def score(s, notes, prior, router, lab):
    verify(notes, lab, "seal.csv", STUDY)
    verify(notes, lab, "reader-seal.csv", STUDY)
    verify(notes, lab, "allocation-seal.csv", STUDY)
    verify(notes, router, "seal.csv", NAME)
    police(notes, router, lab)
    shutil.copyfile(router / "answers.csv", lab / "answers.csv")
    numeric(s, prior, lab)
    for f in ("numeric.csv", "changes.csv"):
        assert sha(lab / f) == sha(router / f)
    pilot = {r["name"] for r in csv_rows(notes / STUDY / "reader-inputs.csv")}
    readers = {(r["name"], r["mode"]): r for r in csv_rows(lab / "reader.csv")}
    packets = load(lab / "packets.json")
    packets.update(load(lab / "elastic.json"))
    src = s / "beam-full-2026-12-17/sources"
    rows = []
    suite = defaultdict(Counter)
    base = {
        (r["name"], r["arm"]): r
        for r in csv_rows(router / "projected.csv")
        if r["method"] == "dense" and r["limit"] == "192"
    }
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
            initial = load(prior / "view" / file)
            tasks = [
                (cat, q)
                for cat, group in ast.literal_eval(raw["probing_questions"]).items()
                for q in group
            ]
            corrected = load(prior / "corrected" / scope / "rubrics.json")
            for i, (cat, q) in enumerate(tasks, 1):
                n = f"{scope}-{i}"
                status, refs = sources(q.get("source_chat_ids"), index)
                if cat == "event_ordering":
                    groups = group_sources(q, turns)
                    assert any(
                        x["question"] == q["question"] and x["rubric"] == q["rubric"]
                        for x in corrected[cat]
                    )
                for arm in READERS:
                    routed = f"{n}_{arm}_clips" in packets
                    if not routed:
                        assert cat != "event_ordering"
                        old = {
                            k
                            for k, js in initial[i - 1][arm][2].items()
                            if any(c.isalnum() for j in js for c in bank[k][j][2])
                        }
                    selections = {}
                    for method in METHODS:
                        if routed:
                            _, content = restore_compact(
                                bank, packets.pop(f"{n}_{arm}_{method}")
                            )
                            selected = {
                                k: content[k]
                                for k in sorted(content, key=lambda k: int(k[1:]))
                            }
                            selections[method] = selected
                        keys = selected.keys() if routed else old
                        counts = suite[arm, method]
                        counts["n"] += 1
                        counts["valid"] += int(status == "valid")
                        counts["any"] += int(bool(refs & keys))
                        counts["all"] += int(bool(refs) and refs <= keys)
                    if arm == READERS[0] and routed:
                        for method, view in zip(
                            CHOICES, ("short24", "full24"), strict=True
                        ):
                            selections[method] = choose_letters(
                                readers.pop((n, view)), selections[view]
                            )
                        for method, view, alt in (
                            ("pick_short", "full24", "show_full"),
                            ("pick_full", "short24", "show_short"),
                        ):
                            selections[method + "_" + alt] = {
                                k: selections[view][k] for k in selections[method]
                            }
                    if cat != "event_ordering":
                        continue
                    for method, selection in selections.items():
                        metrics = evaluate(groups, q["rubric"], selection)
                        if method == "clips":
                            prev = base.pop((n, arm))
                            assert all(
                                int(prev[col]) == metrics[col]
                                for col in ("hit", "complete", "groups", "aligned")
                            )
                            assert int(prev["stronger"]) == metrics["supported"]
                        rows.append(
                            dict(
                                name=n,
                                arm=arm,
                                method=method,
                                subset="pilot" if n in pilot else "other",
                                **metrics,
                            )
                        )
    assert not base and not packets and not readers
    assert all(c["n"] == 2000 and c["valid"] == 1444 for c in suite.values())
    save(
        lab / "citations.csv",
        [dict(arm=a, method=m, **c) for (a, m), c in suite.items()],
    )
    save(lab / "questions.csv", rows)
    summarize(rows, lab)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
