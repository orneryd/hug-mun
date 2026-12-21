"""Measure continuation cost. Oracle depth is available only to the evaluator."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from measure_fields import literals
from page import Reader

from prefer import contexts


def defer(order, keys):
    seen = set()
    front = []
    rest = []
    for i in order:
        (rest if keys[i] in seen else front).append(i)
        seen.add(keys[i])
    return front + rest


def project(s, out):
    dest = out / "diverse"
    dest.mkdir()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            file = g["scope"] + ".json"
            docs = {
                r["id"]: r["text"]
                for r in json.loads((out / "input" / file).read_text())["reports"]
            }
            values = g["values"]
            bindings = json.loads((out / "bindings" / file).read_text())
            keys = {"value": [], "specific": [], "source": []}
            for x, t in zip(values, bindings, strict=True):
                pair = tuple(x[3:5])
                keys["value"].append(pair)
                keys["source"].append(x[0])
                keys["specific"].append((pair, contexts(x, t, docs[x[0]])[1]))
            records = []
            for tr in json.loads((out / "ranked" / file).read_text()):
                a = tr["arms"]
                seqs = {arm: a[arm]["fields"] for arm in ("frozen", "argument")}
                for arm, order in list(seqs.items()):
                    for key, values_ in keys.items():
                        perm = defer(order, values_)
                        assert sorted(perm) == sorted(order) and perm[:1] == order[:1]
                        seqs[arm + "_" + key] = perm
                records.append(seqs)
            (dest / file).write_text(json.dumps(records, separators=(",", ":")))


def pages(position, size):
    return (position + size - 1) // size


def grade(s, out):
    histories = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    data = defaultdict(Counter)
    curves = defaultdict(Counter)
    missed = Counter()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            ts, meta = histories.pop(k)
            ids, _ = addresses(ts)
            file = k + ".json"
            r = Reader(s / "chain-reader-v1/final/chains", k)
            with np.load(s / "distinct-evidence-v1/replay/orders" / (k + ".npz")) as d:
                m = d["mention"]
            variants = json.loads((out / "diverse" / file).read_text())
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
            )
            tasks = [
                (q, c)
                for cat, qs in ast.literal_eval(meta).items()
                for q, c in zip(qs, corrected[cat], strict=True)
            ]
            vals = g["values"]
            bank = defaultdict(set)
            for x in vals:
                bank[x[0]].add(tuple(x[3:5]))
            for row, seq, (q, c) in zip(variants, m, tasks, strict=True):
                status, refs = sources(q.get("source_chat_ids"), ids)
                if status not in ("valid", "nonuser"):
                    continue
                need = {ids[x][0] for x in flatten(q["source_chat_ids"])}
                positions = {
                    key: j
                    for j, i in enumerate(seq, 1)
                    for key in (r.keys[i], r.replies[i])
                    if key
                }
                assert len(set(seq)) == len(seq) == len(r.keys)
                missing = need - positions.keys()
                if missing:
                    missed[k.split("-")[0]] += 1
                else:
                    curves["sources", "mention"][
                        pages(max(positions[x] for x in need), 96)
                    ] += 1
                if status != "valid":
                    continue
                possible = set().union(*(bank[x] for x in refs)) - literals(
                    [q["question"]]
                )
                for ver, item in (("original", q), ("corrected", c)):
                    target = possible & literals(item["rubric"])
                    if not target:
                        continue
                    depth = max(
                        min(positions[src] for src in refs if v in bank[src])
                        for v in target
                    )
                    curves[ver, "exchanges"][pages(depth, 96)] += 1
                    for arm, order in row.items():
                        first = {}
                        for j, i in enumerate(order, 1):
                            x = vals[i]
                            v = tuple(x[3:5])
                            if x[0] in refs and v in target:
                                first.setdefault(v, j)
                        complete = target == first.keys()
                        size = pages(max(first.values()), 12) if complete else 0
                        assert complete == (depth <= 96)
                        if complete:
                            curves[ver, arm][size] += 1
                        one = size == 1
                        if arm == "frozen":
                            baseline = one
                        data[ver, arm].update(
                            n=1,
                            complete=int(one),
                            wins=int(one and not baseline),
                            losses=int(baseline and not one),
                            available=int(complete),
                            total_pages=size,
                            hits=sum(v <= 12 for v in first.values()),
                        )
    assert not histories
    save(
        out / "depth.csv",
        [
            {
                "panel": v,
                "arm": a,
                "n": sum(cnt.values()),
                "one": cnt[1],
                "two": cnt[1] + cnt[2],
                "four": sum(n for j, n in cnt.items() if j <= 4),
                "eight": sum(n for j, n in cnt.items() if j <= 8),
                "beyond": sum(n for j, n in cnt.items() if j > 8),
                "max_pages": max(cnt),
            }
            for (v, a), cnt in curves.items()
        ],
    )
    save(
        out / "variants.csv",
        [dict(panel=v, arm=a, **cnt) for (v, a), cnt in data.items()],
    )
    assert sum(curves["sources", "mention"].values()) + sum(missed.values()) == 1733
    print("unreachable", dict(missed))


if __name__ == "__main__":
    s, out = map(Path, sys.argv[1:])
    project(s, out)
    grade(s, out)
