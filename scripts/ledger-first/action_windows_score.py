"""Post-seal audit of conversation coverage and synthetic trajectory predictions."""

import ast
import shutil
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

import pyarrow.parquet as pq
from action_windows import MODES, SIZES
from action_windows_graph import STUDY
from action_windows_revision import SIZES as EXTENDED
from action_windows_revision import UNION
from clauses import csv_rows
from competing_audit import interval
from dual_pack import sources
from elapsed_score import reports
from field_retain import mentions
from identity_slots_dates import verify
from measure import files, group_sources, save, sha, unpack
from operation_router_dense import restore_compact
from operation_router_pack import NAME
from operation_router_score import numeric
from operation_router_trial import compare
from reader import load
from reopen_source_score import evaluate
from span_score import dates


def revision(notes, lab):
    key = {
        r["id"]: r
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["id"] == r["origin"]
    }
    counts = defaultdict(Counter)
    baseline = {
        (r["stage"], r["report"]): r["pick"]
        for r in csv_rows(lab / "tracks.csv")
        if r["mode"] == "joint"
    }
    for r in csv_rows(lab / "stress.csv"):
        if r["kind"] == "original" and r["policy"] == "strict":
            assert r["pick"] == baseline[r["stage"], r["report"]]
        c = counts[r["kind"], r["policy"], r["stage"]]
        c["decisions"] += 1
        col = (
            "conflict"
            if r["choices"] == "0"
            else "open"
            if r["pick"] == "U"
            else "right"
            if r["pick"] == key[r["report"]]["entity"]
            else "wrong"
        )
        c[col] += 1
        if r["modified"] == r["report"]:
            c["target_" + col] += 1
        if col == "wrong" and r["pick"] != baseline[r["stage"], r["report"]]:
            c["different_wrong"] += 1
    fields = "decisions right wrong open conflict target_right target_wrong target_open target_conflict different_wrong"
    save(
        lab / "stress-summary.csv",
        [
            dict(kind=k, policy=p, stage=s, **{x: c[x] for x in fields.split()})
            for (k, p, s), c in counts.items()
        ],
    )
    clocks = defaultdict(Counter)
    for r in csv_rows(lab / "revision-pairs.csv"):
        answer = str(compare(key[r["a"]]["truth_minute"], key[r["b"]]["truth_minute"]))
        c = clocks[r["policy"], r["stage"]]
        c[
            "open"
            if r["answer"] == "U"
            else "right"
            if r["answer"] == answer
            else "wrong"
        ] += 1
    save(
        lab / "revision-order.csv",
        [
            {
                "policy": p,
                "stage": s,
                "right": c["right"],
                "wrong": c["wrong"],
                "withheld": c["open"],
            }
            for (p, s), c in clocks.items()
        ],
    )


def police(notes, lab):
    verify(notes, lab, "tracks-seal.csv", STUDY)
    key = {
        r["id"]: r
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        if r["id"] == r["origin"]
    }
    tracks = csv_rows(lab / "tracks.csv")
    pairs = csv_rows(lab / "pairs.csv")
    rows = []
    for stage, mode in product(("arrival", "final"), ("independent", "joint", "extra")):
        counts = Counter()
        for r in tracks:
            if (r["stage"], r["mode"]) != (stage, mode):
                continue
            y = key[r["report"]]
            counts["direct"] += 1
            counts["lost"] += int(y["entity"] not in r["vehicles"].split())
            counts["truth_time_lost"] += int(
                y["truth_minute"] not in r["times"].split()
            )
            counts[
                "conflict"
                if not r["vehicles"]
                else "ambiguous"
                if r["pick"] == "U"
                else "right"
                if r["pick"] == y["entity"]
                else "wrong"
            ] += 1
            counts[
                "open_time"
                if r["clock"] == "U"
                else "right_time"
                if r["clock"] == y["truth_minute"]
                else "wrong_time"
            ] += 1
        for r in pairs:
            if (r["stage"], r["mode"]) != (stage, mode):
                continue
            expected = str(
                compare(key[r["a"]]["truth_minute"], key[r["b"]]["truth_minute"])
            )
            for col in ("answer", "later"):
                counts[
                    col
                    + (
                        "_open"
                        if r[col] == "U"
                        else "_right"
                        if r[col] == expected
                        else "_wrong"
                    )
                ] += 1
        assert (
            counts["direct"] == 18
            and sum(v for k, v in counts.items() if k.startswith("answer_")) == 153
        )
        fields = "direct right wrong ambiguous conflict lost right_time wrong_time open_time truth_time_lost answer_right answer_wrong answer_open later_right later_wrong later_open"
        rows.append(
            dict(stage=stage, mode=mode, **{x: counts[x] for x in fields.split()})
        )
    save(lab / "police-summary.csv", rows)


def totals(rows, lab, variants):
    out = []
    tests = []
    for n, methods in variants.items():
        by = {
            m: {r["name"]: r for r in rows if r["limit"] == n and r["method"] == m}
            for m in methods
        }
        for m, group in by.items():
            assert len(group) == 200
            for split in ("all", "100K", "500K", "1M", "10M"):
                sample = [
                    r
                    for r in group.values()
                    if split == "all" or r["name"].startswith(split + "-")
                ]
                out.append(
                    dict(
                        limit=n,
                        method=m,
                        split=split,
                        n=len(sample),
                        **{k: sum(r[k] for r in sample) for k in list(rows[0])[3:]},
                    )
                )
        contrasts = [("previous", m) for m in methods[1:]]
        if "overlap" in methods:
            contrasts += [
                ("single_action", "overlap_action"),
                ("direct_action", "overlap_action"),
                ("overlap", "overlap_action"),
                ("single", "overlap"),
            ]
        if "union" in methods:
            contrasts.append(("union", "priority"))
        for a, b in contrasts:
            for col, den in (
                ("complete", None),
                ("hit", "groups"),
                ("supported", "eligible"),
                ("correct", "possible"),
            ):
                x, y = [
                    {
                        k: r[col] / r[den] if den else r[col]
                        for k, r in by[m].items()
                        if not den or r[den]
                    }
                    for m in (a, b)
                ]
                tests.append(
                    dict(
                        limit=n,
                        before=a,
                        after=b,
                        field=col,
                        change_pp=round(
                            100 * sum(y[k] - v for k, v in x.items()) / len(x), 3
                        ),
                        **interval(x, y),
                    )
                )
    save(lab / "summary.csv", out)
    save(lab / "paired.csv", tests)


def score(s, notes, prior, router, lab):
    verify(notes, lab, "packets-seal.csv", STUDY)
    verify(notes, lab, "revision-seal.csv", STUDY)
    revision(notes, lab)
    verify(notes, router, "seal.csv", NAME)
    verify(notes, router, "dense-seal.csv", NAME)
    police(notes, lab)
    methods = {
        n: ["previous"]
        + (
            [m + suffix for m in MODES for suffix in ("", "_action")]
            if n in SIZES
            else []
        )
        + (list(UNION) if n in EXTENDED else [])
        for n in sorted(set(SIZES + EXTENDED))
    }
    coverage(s, notes, prior, router, lab, methods, "direct", True)


def coverage(s, notes, prior, router, lab, methods, route_arm, include_union=False):
    """Audit compact report pointers from a sealed sequence retrieval trial."""
    for f in ("police.csv", "answers.csv"):
        shutil.copyfile(router / f, lab / f)
    reports(notes, lab)
    numeric(s, prior, lab)
    for f in ("clocks.csv", "motion.csv", "numeric.csv", "changes.csv"):
        assert sha(lab / f) == sha(router / f)
    prev = {
        (r["name"], int(r["limit"])): r
        for r in csv_rows(router / "projected.csv")
        if r["arm"] == "reserve" and r["method"] == "dense"
    }
    rows = []
    audit = defaultdict(Counter)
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
            for j, t in enumerate(turns, 1):
                index[t["id"]].append(("u" if t["role"] == "user" else "a") + str(j))
            bank = {"u" + k: v for k, v in load(prior / "graph" / file)[1].items()}
            initial = load(prior / "view" / file)
            dense = load(router / "dense" / file)
            packets = load(lab / "packets" / file)
            if include_union:
                packets.update(load(lab / "union" / file))
            tasks = [
                (cat, q)
                for cat, group in ast.literal_eval(raw["probing_questions"]).items()
                for q in group
            ]
            corrected = load(prior / "corrected" / scope / "rubrics.json")
            for i, (cat, q) in enumerate(tasks, 1):
                name = f"{scope}-{i}"
                status, refs = sources(q.get("source_chat_ids"), index)
                if cat == "event_ordering":
                    assert any(
                        x["question"] == q["question"] and x["rubric"] == q["rubric"]
                        for x in corrected[cat]
                    )
                    groups = group_sources(q, turns)
                routed = f"{name}_{route_arm}_192" in packets
                if not routed:
                    assert cat != "event_ordering"
                    content = {
                        k: [
                            bank[k][j]
                            for j in js
                            if any(c.isalnum() for c in bank[k][j][2])
                        ]
                        for k, js in initial[i - 1]["reserve"][2].items()
                    }
                    selected = {k: v for k, v in content.items() if v}
                    calendar = (
                        int(dates(q, group_sources(q, turns), selected) or 0)
                        if cat == "temporal_reasoning"
                        else 0
                    )
                for n, m in [(n, m) for n, ms in methods.items() for m in ms]:
                    if routed:
                        if m == "previous":
                            ptr = dense[f"{name}_reserve_{n}_dense"]
                        else:
                            _, ptr = packets.pop(f"{name}_{m}_{n}")
                        _, content = restore_compact(bank, ptr)
                        selected = {
                            k: content[k]
                            for k in sorted(content, key=lambda x: int(x[1:]))
                        }
                        calendar = 0
                        if cat == "temporal_reasoning":
                            dated = {
                                k: [
                                    (
                                        *x,
                                        None,
                                        None,
                                        [
                                            [year, month, day]
                                            for _, _, month, day, year in mentions(x[2])
                                        ],
                                    )
                                    for x in xs
                                ]
                                for k, xs in selected.items()
                            }
                            calendar = int(
                                dates(q, group_sources(q, turns), dated) or 0
                            )
                    for category in ("all", cat):
                        c = audit[n, m, category]
                        c["n"] += 1
                        c["valid"] += int(status == "valid")
                        c["any"] += int(bool(refs & selected.keys()))
                        c["all"] += int(bool(refs) and refs <= selected.keys())
                        c["calendar"] += calendar
                    if cat == "event_ordering":
                        values = evaluate(groups, q["rubric"], selected)
                        if m == "previous":
                            record = prev[name, n]
                            assert all(
                                values[k] == int(record[k])
                                for k in ("groups", "hit", "complete")
                            ) and values["supported"] == int(record["stronger"])
                        rows.append(dict(name=name, method=m, limit=n, **values))
            assert not packets
    assert all(
        c["n"] == 2000 and c["valid"] == 1444
        for (_, _, cat), c in audit.items()
        if cat == "all"
    )
    assert audit[192, "previous", "all"]["calendar"] == 116
    save(
        lab / "citations.csv",
        [
            dict(limit=n, method=m, category=category, **c)
            for (n, m, category), c in audit.items()
        ],
    )
    save(lab / "questions.csv", rows)
    totals(rows, lab, methods)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
