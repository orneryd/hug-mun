"""Matched observation search for date-bearing prompts, after the frozen comparison."""

import ast
import json
import math
import sys
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from chain_audit import view
from chain_ingest import key
from chain_read import fit
from clauses import LIMIT, NOTES, csv_rows, tokens
from clock_dates import STAMP, civil, dates
from context_audit import compare
from measure import documents, files, save, sha, unpack
from reader import load
from semantic_read import inputs, retrieve

BASE = "semantic_joint"
POLICIES = ("dense", "clock", "range")


def window(question):
    marks = dates(question)
    days = [x[2] for x in marks]
    if len(days) in (1, 2) and None not in days:
        return min(days), max(days)
    return None


def mentioned(text):
    try:
        values = {civil(m[0]) for m in STAMP.finditer(text)}
    except ValueError:
        return None
    return values.pop() if len(values) == 1 else None


def features(day):
    phase = math.tau * (day % 360) / 360
    return math.cos(phase), math.sin(phase)


def bonuses(day, span):
    if day is None:
        return 0.0, 0.0
    nearest = min(max(day, span[0]), span[1])
    if abs(day - nearest) >= 90:
        return 0.0, 0.0
    return math.sumprod(features(day), features(nearest)), float(day == nearest)


def clauses(scope, root):
    source = dict(load(root / "inputs" / (scope + ".json")))
    rows = defaultdict(list)
    with (root / "parsed" / (scope + ".jsonl")).open() as f:
        for line in f:
            raw = json.loads(line)
            t, o = raw["src"], raw["start"]
            rows[t].append((o, source[t][o : raw["stop"]]))
    records = {}
    for t, items in rows.items():
        for o, quote in items:
            records[key(t, o)] = {
                "ID": key(t, o),
                "Turn": t,
                "Offset": o,
                "Quote": quote,
                "Next": "",
            }
        for (a, _), (b, _) in pairwise(items):
            records[key(t, a)]["Next"] = key(t, b)
    return records, {t: [key(t, o) for o, _ in items] for t, items in rows.items()}


def pack(paths, old, ordered, index, question):
    first, second = old
    prefix = first[:72]
    seen = set(prefix)
    words = tokens(question)
    new = []
    for t in ordered:
        choices = [k for k in index.get(t, []) if k not in seen]
        if choices:
            k = max(choices, key=lambda k: len(words & tokens(paths[k]["Quote"])))
            new.append(k)
            seen.add(k)
            if len(new) == 24:
                break
    return (
        prefix,
        new,
        [k for k in first[72:] if k not in seen],
        [k for k in second if k not in seen],
    )


def rank(scope, root, work, args, m3, docs, questions, cases):
    from embed_m3 import check, fingerprint, texts

    with np.load(m3 / "cache" / (scope + ".npz")) as data:
        a = data["a"]
        assert data["digest"].item() == fingerprint(docs, texts(docs, questions))
        check(a, len(docs) + len(questions))
    context = inputs(scope, root, work, *args)
    hits = load(root / "runs" / scope / "result.json")
    paths, index = clauses(scope, root)
    rows = [r[0] for r in docs.values()]
    times = [mentioned(r[2]) for r in docs.values()]
    assert set(index) <= set(rows)
    result = {}
    for i in cases:
        q = questions[i]
        old, arms = retrieve(context, hits[i]["96"], q)
        base = arms[BASE]
        for k in set().union(*base):
            assert all(
                paths[k][col] == old[k][col]
                for col in ("Turn", "Offset", "Quote", "Next")
            )
        span = window(q)
        sims = a[: len(rows)].astype(np.float64) @ a[len(rows) + i].astype(np.float64)
        bonus = np.array([bonuses(day, span) for day in times])
        packets = {BASE: fit(paths, base, len, LIMIT)[1]}
        for arm, b in zip(POLICIES, (0.0, bonus[:, 0], bonus[:, 1]), strict=True):
            order = np.argsort(-(sims + 0.2 * b), kind="stable")
            groups = pack(paths, base, (rows[j] for j in order), index, q)
            packets[arm] = fit(paths, groups, len, LIMIT)[1]
        result[i] = (packets, int((bonus[:, 0] > 0).sum()), int(bonus[:, 1].sum()))
    return paths, result


def audit(work, root, dual, chain, alias, prior, frames, oc, beam, m3, out):
    original = {
        (x["key"], int(x["index"])): x
        for x in csv_rows(work / "coverage.csv")
        if x["arm"] == BASE
    }
    metadata = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    pairs = []
    panel = []
    src = beam / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            scope = f"{split}-{int(doc['conversation_id']):02}"
            questions = load(root / "questions" / (scope + ".json"))
            ids = sorted(i for k, i in original if k == scope)
            active = [i for i in ids if window(questions[i])]
            if active:
                meta = metadata[scope]
                assert sha(root / "parsed" / (scope + ".jsonl")) == meta["hash"]
                assert sha(root / "inputs" / (scope + ".json")) == meta["input_sha"]
                turns = list(unpack(doc["chat"]))
                paths, result = rank(
                    scope,
                    root,
                    work,
                    (dual, chain, alias, prior, frames, oc),
                    m3,
                    documents(turns),
                    questions,
                    active,
                )
                labels = [
                    (cat, q)
                    for cat, bucket in ast.literal_eval(
                        doc["probing_questions"]
                    ).items()
                    for q in bucket
                ]
                print(scope, len(active), flush=True)
            for i in ids:
                orig = original.pop((scope, i))
                info = {
                    "key": scope,
                    "index": i,
                    "task": orig["task"],
                    "primary": int(orig["primary"]),
                }
                if i in active:
                    cat, q = labels[i]
                    assert q["question"] == questions[i] and cat == info["task"]
                    packets, near, inside = result[i]
                    pair = {
                        arm: info | view(arm, paths, chosen, cat, q, turns)
                        for arm, chosen in packets.items()
                    }
                    assert all(str(v) == orig[k] for k, v in pair[BASE].items())
                    panel.extend(
                        r | {"near": near, "inside": inside} for r in pair.values()
                    )
                else:
                    pair = {
                        arm: orig | info | {"arm": arm} for arm in (BASE, *POLICIES)
                    }
                pairs.append(pair)
    assert not original and len(pairs) == 400 and len(panel) == 84
    save(out / "time-packets.csv", panel)
    comparisons = [(a, BASE) for a in POLICIES] + [
        ("clock", "dense"),
        ("range", "dense"),
        ("clock", "range"),
    ]
    stats = compare(pairs, comparisons)
    (out / "time-intervals.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
