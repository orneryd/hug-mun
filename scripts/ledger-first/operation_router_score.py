"""Post-seal evaluation. The question router never reads these references."""

import ast
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from competing_audit import interval
from dual_pack import sources
from elapsed_score import reports
from hint_duration import days
from identity_slots_dates import verify
from measure import files, group_sources, save, sha, unpack
from operation_router_pack import NAME, restore
from operation_router_trial import compare
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS
from source_reader_score import outcome
from span_score import dates, ordering, summarize


def police(notes, lab, inst):
    reports(notes, lab)
    for f in ("motion.csv", "clocks.csv"):
        assert sha(lab / f) == sha(inst / f)
    truth = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    pairs = csv_rows(lab / "pairs.csv")
    totals = []
    for cut, mode, axis in product(
        ("arrival", "final"), ("explicit", "m720"), ("receipt", "observed")
    ):
        c = Counter()
        for r in pairs:
            if r["cut"] != cut or r["mode"] != mode:
                continue
            x, y = truth[r["a"]], truth[r["b"]]
            if x["origin"] != x["id"] or y["origin"] != y["id"]:
                assert r["relay"] == "1" and r[axis] == "U"
                c["relay"] += 1
                continue
            expected = compare(x["truth_minute"], y["truth_minute"])
            actual = r[axis]
            c["n"] += 1
            c["true_ties"] += expected == 0
            if actual == "U":
                c["withheld"] += 1
            else:
                c["predicted_ties"] += int(actual) == 0
                c["correct" if int(actual) == expected else "wrong"] += 1
        assert c["n"] == 153 and c["relay"] == 37
        totals.append(
            dict(
                cut=cut,
                mode=mode,
                axis=axis,
                **{
                    k: c[k]
                    for k in (
                        "n",
                        "correct",
                        "wrong",
                        "withheld",
                        "true_ties",
                        "predicted_ties",
                        "relay",
                    )
                },
            )
        )
    save(lab / "clock-order.csv", totals)


def numeric(s, prior, lab):
    data = csv_rows(lab / "answers.csv")
    lookup = {(r["name"], r["arm"]): r for r in data}
    cols = ["previous", "direct", "routed", *list(data[0])[14:]]
    assert cols[3] == "explicit" and len(lookup) == 400
    summary = []
    changed = []
    for view, base in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", prior / "corrected"),
    ):
        texts = {}
        for n, _ in lookup:
            scope, num = n.rsplit("-", 1)
            texts[n] = load(base / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
        for size, parser in ((150, expanded), (121, days)):
            labels = {n: parser(v) for n, v in texts.items() if parser(v) is not None}
            assert len(labels) == size
            for arm in READERS:
                for col in cols:
                    values = {
                        n: outcome(lookup[n, arm][col], v) for n, v in labels.items()
                    }
                    if col == "previous":
                        before = values
                    c = Counter(values.values())
                    meta = {"view": view, "subset": size, "arm": arm, "policy": col}
                    comp = interval(
                        *(
                            {n: int(v == "right") for n, v in row.items()}
                            for row in (before, values)
                        )
                    )
                    summary.append(
                        dict(
                            **meta,
                            right=c["right"],
                            wrong=c["wrong"],
                            withheld=c["withheld"],
                            **comp,
                        )
                    )
                    if size == 150 and col in ("routed", "explicit", "d90", "same"):
                        for n, v in values.items():
                            if v != before[n]:
                                changed.append(
                                    dict(**meta, name=n, before=before[n], after=v)
                                )
    save(lab / "numeric.csv", summary)
    save(lab / "changes.csv", changed)


def suite(s, notes, prior, lab):
    routes = {(r["name"], r["arm"]): r for r in csv_rows(lab / "routes.csv")}
    src = s / "beam-full-2026-12-17/sources"
    results = []
    orders = []
    temporal = []
    bycat = Counter()
    old = {
        (r["name"], r["arm"]): r
        for r in csv_rows(prior / "orders.csv")
        if r["arm"] in READERS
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
            tasks = [
                (cat, q)
                for cat, group in ast.literal_eval(raw["probing_questions"]).items()
                for q in group
            ]
            blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
            baseline = load(prior / "view" / file)
            clips = load(lab / "clips" / file)
            for i, ((cat, q), question, views, parts) in enumerate(
                zip(tasks, blind, baseline, clips, strict=True), 1
            ):
                assert q["question"] == question["question"]
                n = f"{scope}-{i}"
                status, refs = sources(q.get("source_chat_ids"), index)
                if cat in ("event_ordering", "temporal_reasoning"):
                    groups = group_sources(q, turns)
                for arm in READERS:
                    record = routes.pop((n, arm))
                    if arm == READERS[0]:
                        bycat[cat, record["route"]] += 1
                    size, _, pointers = views[arm]
                    initial = {
                        k: [
                            bank[k][j]
                            for j in js
                            if any(c.isalnum() for c in bank[k][j][2])
                        ]
                        for k, js in pointers.items()
                    }
                    base = (size, {k: v for k, v in initial.items() if v})
                    broad = restore(bank, parts[arm])
                    assert broad[0] == int(record["size"])
                    methods = {
                        "base": base,
                        "broad": broad,
                        "route": broad if record["route"] == "sequence" else base,
                    }
                    for policy, (cost, selected) in methods.items():
                        meta = {"name": n, "arm": arm + "_" + policy}
                        results.append(
                            dict(
                                **meta,
                                category=cat,
                                chars=cost,
                                turns=len(selected),
                                valid=int(status == "valid"),
                                any=int(bool(refs & selected.keys())),
                                all=int(bool(refs) and refs <= selected.keys()),
                            )
                        )
                        if cat == "event_ordering":
                            metrics = ordering(groups, q["rubric"], selected)
                            if policy == "base":
                                prior_row = old.pop((n, arm))
                                assert all(
                                    int(prior_row[k]) == v for k, v in metrics.items()
                                )
                            orders.append({**meta, **metrics})
                        if cat == "temporal_reasoning":
                            flag = dates(q, groups, selected)
                            if flag is not None:
                                temporal.append(dict(**meta, calendar=flag))
    assert not old and not routes and len(results) == 12000 and len(temporal) == 1170
    save(
        lab / "distribution.csv",
        [
            {"category": cat, "route": kind, "n": v}
            for (cat, kind), v in sorted(bycat.items())
        ],
    )
    for arm in READERS:
        dest = lab / arm
        dest.mkdir(exist_ok=True)
        arms = tuple(arm + "_" + x for x in ("base", "broad", "route"))
        blocks = [
            [r for r in rows if r["arm"] in arms]
            for rows in (results, orders, temporal)
        ]
        summarize(dest, *blocks, arms, arms[0], arms[1:])


def score(s, notes, prior, inst, lab):
    verify(notes, lab, "seal.csv", NAME)
    for row in csv_rows(lab / "windows.csv"):
        assert sha(lab / row["file"]) == row["sha256"]
    police(notes, lab, inst)
    numeric(s, prior, lab)
    suite(s, notes, prior, lab)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
