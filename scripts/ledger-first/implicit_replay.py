"""Reconstruct the previous evidence packets and compare inferred anchors."""

import ast
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from chain_audit import view
from chain_read import fit
from clause_support import value_flags
from clauses import LIMIT, NOTES, csv_rows
from clock_dates import STAMP
from context_audit import compare
from implicit_anchor import describe, lexical_day, ranked
from measure import documents, files, save, sha, unpack
from reader import digest, load
from semantic_read import inputs, retrieve
from semantic_time import BASE, clauses, pack, window

ARMS = ("dense", "event", "topic", "position", "dated")
TRIALS = [
    ("event", "dense"),
    ("topic", "dense"),
    ("position", "dense"),
    ("dated", "dense"),
    ("topic", "position"),
    ("topic", "dated"),
    *((a, BASE) for a in ARMS),
]


CAPPED = ("dense_cap", "topic_cap", "shuffle_cap")
CONTROLS = [
    ("dense_cap", BASE),
    ("topic_cap", BASE),
    ("shuffle_cap", BASE),
    ("topic_cap", "dense_cap"),
    ("dense_cap", "shuffle_cap"),
]


def matched(scope, question, base, paths, turn_ids, index, orders, cap):
    shuffle = sorted(
        range(len(turn_ids)), key=lambda j: digest([scope, question, turn_ids[j]])
    )
    limited = {}
    for name, order in (
        ("dense_cap", orders["dense"]),
        ("topic_cap", orders["topic"]),
        ("shuffle_cap", shuffle),
    ):
        groups = pack(paths, base, (turn_ids[j] for j in order), index, question)
        keys = fit(paths, groups, len, cap)[1]
        assert len(set(keys)) == len(keys)
        limited[name] = keys
        if name == "dense_cap":
            full = set().union(*groups)
            expanded = full.union(*(index[paths[k]["Turn"]] for k in groups[1]))
    return limited, (full, expanded)


def check_numbers(query, turns, paths, selected, pools):
    def records(keys):
        return [(paths[k]["Turn"], paths[k]["Offset"], paths[k]["Quote"]) for k in keys]

    flags = value_flags(
        query, turns, records(selected), records(pools[0]), records(pools[1])
    )
    return {
        "visible": flags["fields"],
        "full_selected_turns": flags["turns"],
        "uncapped": flags["clauses"],
        "uncapped_plus_suggested_turns": flags["all_clauses"],
    }


def select(scope, root, work, args, m3, docs, questions, indices):
    from embed_m3 import check, fingerprint, texts

    reports = [describe(x[2]) for x in docs.values()]
    turn_ids = [x[0] for x in docs.values()]
    masks = {}
    for i in indices:
        if window(questions[i]):
            masked = STAMP.sub(" ", questions[i])
            assert not STAMP.search(masked)
            guess = lexical_day(masked, reports)
            masks[i] = guess
    with np.load(m3 / "cache" / (scope + ".npz")) as data:
        vec = data["a"]
        assert data["digest"].item() == fingerprint(docs, texts(docs, questions))
        check(vec, len(docs) + len(questions))
    ctx = inputs(scope, root, work, *args)
    hits = load(root / "runs" / scope / "result.json")
    paths, index = clauses(scope, root)
    assert set(index) <= set(turn_ids)
    packets = {}
    dates = [r.day for r in reports if r.day]
    for i in indices:
        question = questions[i]
        if i in masks:
            lo, hi = window(question)
            guessed = masks[i]
            masks[i] = {
                "guessed": int(guessed is not None),
                "inside": int(guessed is not None and lo <= guessed <= hi),
                "available": len(dates),
                "in_range": sum(lo <= day <= hi for day in dates),
            }
            continue
        previous, arms = retrieve(ctx, hits[i]["96"], question)
        base = arms[BASE]
        for k in set().union(*base):
            assert all(
                paths[k][col] == previous[k][col]
                for col in ("Turn", "Offset", "Quote", "Next")
            )
        sims = vec[: len(docs)].astype(np.float64) @ vec[len(docs) + i].astype(
            np.float64
        )
        orders, trace = ranked(question, reports, sims)
        _, keys, _, cap = fit(paths, base, len, LIMIT)
        selected = {BASE: keys}
        for arm, order in orders.items():
            if arm != "dense" and np.array_equal(order, orders["dense"]):
                selected[arm] = selected["dense"]
                continue
            positions = pack(paths, base, (turn_ids[j] for j in order), index, question)
            keys = fit(paths, positions, len, LIMIT)[1]
            assert len(set(keys)) == len(keys) and set(selected[BASE][:72]) <= set(keys)
            selected[arm] = keys
        limited, pools = matched(
            scope, question, base, paths, turn_ids, index, orders, cap
        )
        packets[i] = (selected | limited, trace | {"dated_turns": len(dates)}, pools)
    return paths, packets, masks


def audit(work, root, dual, chain, alias, prior, frames, oc, beam, m3, out):
    original = {
        (x["key"], int(x["index"])): x
        for x in csv_rows(work / "coverage.csv")
        if x["arm"] == BASE
    }
    previous = NOTES / "semantics"
    explicit = {
        (x["key"], int(x["index"])): x
        for x in csv_rows(previous / "time-packets.csv")
        if x["arm"] == "range"
    }
    metadata = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    pairs = []
    numbers = []
    masked = []
    dated = []
    traces = []
    seals = []
    src = beam / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            scope = f"{split}-{int(doc['conversation_id']):02}"
            questions = load(root / "questions" / (scope + ".json"))
            ids = sorted(i for k, i in original if k == scope)
            meta = metadata.pop(scope)
            assert (
                len(ids) == 4
                and sha(root / "parsed" / (scope + ".jsonl")) == meta["hash"]
            )
            assert sha(root / "inputs" / (scope + ".json")) == meta["input_sha"]
            assert sha(root / "runs" / scope / "result.json") == meta["reads_sha"]
            turns = list(unpack(doc["chat"]))
            paths, packets, masks = select(
                scope,
                root,
                work,
                (dual, chain, alias, prior, frames, oc),
                m3,
                documents(turns),
                questions,
                ids,
            )
            labels = [
                (cat, q)
                for cat, bucket in ast.literal_eval(doc["probing_questions"]).items()
                for q in bucket
            ]
            assert [q["question"] for _, q in labels] == questions
            seals.append(
                {
                    "scope": scope,
                    "questions": digest(questions),
                    "vectors": sha(m3 / "cache" / (scope + ".npz")),
                }
            )
            for i in ids:
                orig = original.pop((scope, i))
                info = {
                    "key": scope,
                    "index": i,
                    "task": orig["task"],
                    "primary": int(orig["primary"]),
                }
                if i in masks:
                    row = explicit.pop((scope, i))
                    dated.append(
                        {
                            arm: row | info | {"arm": arm}
                            for arm in (BASE, *ARMS, *CAPPED)
                        }
                    )
                    masked.append(info | masks[i])
                    continue
                cat, query = labels[i]
                selected, trace, pools = packets[i]
                pair = {
                    arm: info | view(arm, paths, chosen, cat, query, turns)
                    for arm, chosen in selected.items()
                }
                assert all(str(v) == orig[k] for k, v in pair[BASE].items())
                assert all(r["chars"] <= LIMIT for r in pair.values())
                assert all(pair[a]["chars"] <= pair[BASE]["chars"] for a in CAPPED)
                if pair["dense"]["visible"] != "":
                    checks = check_numbers(
                        query, turns, paths, selected["dense"], pools
                    )
                    assert checks["visible"] == pair["dense"]["visible"]
                    numbers.append(info | checks)
                pairs.append(pair)
                traces.append(info | trace)
            print(scope, flush=True)
    assert (
        not original
        and not explicit
        and not metadata
        and len(pairs) == 379
        and len(dated) == 21
    )
    save(out / "masked.csv", masked)
    save(out / "trace.csv", traces)
    save(out / "inputs.csv", seals)
    save(out / "packets.csv", [p[a] for p in pairs for a in (BASE, *ARMS)])
    save(out / "caps.csv", [p[a] for p in pairs for a in CAPPED])
    save(out / "numbers.csv", numbers)
    sensitivity = {
        "undated": compare(pairs, CONTROLS),
        "full": compare(pairs + dated, CONTROLS),
    }
    (out / "caps.json").write_text(json.dumps(sensitivity, indent=2) + "\n")
    result = {"undated": compare(pairs, TRIALS), "full": compare(pairs + dated, TRIALS)}
    (out / "intervals.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
