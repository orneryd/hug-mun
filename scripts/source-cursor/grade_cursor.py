"""Audit source costs and grade the frozen selections after every response is sealed."""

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

from cursor import ARMS, LIMITS, wire


def verify(row, docs, prices, limit, arm):
    seen = {}
    count = 0
    cost = row["header"]
    assert 0 <= cost <= limit // 8 and bool(cost) == (arm in ("event", "directory"))
    for key in row["opened"]:
        obj = docs[key]
        text = obj["content"]
        price = prices[key]
        if arm == "reuse" and text in seen:
            alt = len(
                wire([key, obj["role"], obj["time_anchor"], ["repeat", seen[text]]])
            )
            if alt < price:
                price = alt
                count += 1
        seen.setdefault(text, key)
        cost += price
    assert count == row["repeated"] and cost == row["charged"] <= limit
    opened = set(row["opened"])
    assert len(opened) == len(row["opened"])
    return opened


def bootstrap(hist, out):
    rng = np.random.default_rng(20261221)
    keys = list(next(iter(hist.values())))
    samples = np.zeros((5000, len(keys)), dtype=int)
    assert len(hist) == 100
    for part in sorted({k.split("-")[0] for k in hist}):
        v = np.array(
            [
                [hist[k][key] for key in keys]
                for k in sorted(hist)
                if k.split("-")[0] == part
            ]
        )
        samples += v[rng.integers(len(v), size=(5000, len(v)))].sum(axis=1)
    save(
        out / "paired.csv",
        [
            {
                "cap": c,
                "arm": a,
                "control": b,
                "delta": sum(row[c, a, b] for row in hist.values()),
                "low": np.percentile(samples[:, j], 2.5),
                "high": np.percentile(samples[:, j], 97.5),
            }
            for j, (c, a, b) in enumerate(keys)
        ],
    )


def score(
    s,
    out,
    *,
    arms=ARMS,
    controls=("pair", "prefer", "directory", "local", "size"),
    audit=None,
):
    fields = defaultdict(Counter)
    total = defaultdict(Counter)
    route = defaultdict(Counter)
    hist = defaultdict(Counter)
    maps = Counter()
    data = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for graph in map(json.loads, f):
            k = graph["scope"]
            ts, meta = data.pop(k)
            index, docs = addresses(ts)
            file = k + ".json"
            r = Reader(s / "chain-reader-v1/final/chains", k)
            grouped = {
                x: i
                for i, p in enumerate(zip(r.keys, r.replies, strict=True))
                for x in p
                if x
            }
            prices = {
                x: len(wire([x, t["role"], t["time_anchor"], t["content"]]))
                for x, t in docs.items()
            }
            values = defaultdict(set)
            for x in graph["values"]:
                values[x[0]].add(tuple(x[3:5]))
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            traces = json.loads((out / "results" / file).read_text())
            with np.load(s / "distinct-evidence-v1/replay/orders" / (k + ".npz")) as z:
                orders = z["mention"]
            for (cat, q, alt), tr, order in zip(tasks, traces, orders, strict=True):
                ids = q.get("source_chat_ids")
                assert (
                    ids == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, refs = sources(ids, index)
                maps[status] += 1
                mapped = status in ("valid", "nonuser")
                need = {index[x][0] for x in flatten(ids)} if mapped else set()
                options = (
                    [index[x] for x in set(flatten(ids))]
                    if status == "ambiguous"
                    else []
                )
                targets = {}
                if status == "valid":
                    possible = set().union(*(values[x] for x in refs)) - literals(
                        [q["question"]]
                    )
                    for ver, t in (("original", q), ("corrected", alt)):
                        target = possible & literals(t["rubric"])
                        if target:
                            targets[ver] = target
                for cap in LIMITS:
                    packet = tr[str(cap)]
                    assert packet["decision"] is None
                    candidate = set(order[: packet["refs"]])
                    pool = set(order[: packet["depth"]])
                    priced = sum(prices[x] for x in need)
                    outside = any(grouped[x] not in pool for x in need)
                    picked = {
                        a: verify(packet["arms"][a], docs, prices, cap, a) for a in arms
                    }
                    if mapped and audit is not None:
                        audit(k, cap, status, need, picked, packet, grouped, r)
                    for a, opened in picked.items():
                        row = packet["arms"][a]
                        assert all(grouped[x] in pool for x in opened)
                        if a in ("directory", "event", "local", "reuse"):
                            assert all(grouped[x] in candidate for x in opened)
                        route[cap, a].update(
                            n=1,
                            cost=row["charged"],
                            header=row["header"],
                            opened=len(opened),
                            repeated=row["repeated"],
                            skipped=row["skipped"],
                            empty=int(not opened),
                            whole=int(len(opened) == len(docs)),
                            abstain=int(cat == "abstention"),
                            abstain_nonempty=int(cat == "abstention" and bool(opened)),
                            refs=int(packet["refs"]),
                            short_directory=int(packet["refs"] < packet["depth"]),
                            missing_reference=int(
                                mapped
                                and any(grouped[x] not in candidate for x in need)
                            ),
                            outside_pool=int(mapped and outside),
                            expensive=int(mapped and priced > cap),
                            possible=int(
                                mapped
                                and priced + row["header"] <= cap
                                and all(
                                    grouped[x]
                                    in (
                                        candidate
                                        if a in ("directory", "event", "local", "reuse")
                                        else pool
                                    )
                                    for x in need
                                )
                            ),
                            ambiguous_all=int(
                                bool(options) and all(set(x) <= opened for x in options)
                            ),
                            ambiguous_any=int(
                                bool(options)
                                and all(bool(set(x) & opened) for x in options)
                            ),
                        )
                        if not mapped:
                            continue
                        hit = need <= opened
                        before = need <= picked["pair"]
                        partial = max(len(opened), len(picked["pair"])) < len(docs)
                        for label in ("all", status, cat):
                            total[cap, a, label].update(
                                n=1,
                                complete=int(hit),
                                wins=int(hit and not before),
                                losses=int(before and not hit),
                                required=len(need),
                                unlisted=len(opened - need),
                                large_miss=int(not hit and priced > cap),
                                pool_miss=int(not hit and priced <= cap and outside),
                                selection_miss=int(
                                    not hit and priced <= cap and not outside
                                ),
                                got=len(need & opened),
                                opened=len(opened),
                                partial=int(partial),
                                partial_delta=(int(hit) - int(before))
                                if partial
                                else 0,
                            )
                        for b in controls:
                            hist[k][cap, a, b] += int(hit) - int(need <= picked[b])
                        for ver, target in targets.items():
                            got = (
                                set().union(*(values[x] for x in refs & opened))
                                & target
                            )
                            baseline = (
                                set().union(*(values[x] for x in refs & picked["pair"]))
                                & target
                            )
                            fields[ver, cap, a].update(
                                n=1,
                                needed=len(target),
                                found=len(got),
                                complete=int(got == target),
                                wins=int(got == target and baseline != target),
                                losses=int(got != target and baseline == target),
                            )
    assert (
        not data
        and maps["valid"] == 1444
        and maps["nonuser"] == 289
        and maps["ambiguous"] == 41
    )
    assert all(v["n"] == 379 and v["needed"] == 503 for v in fields.values())
    assert all(v["n"] == 2000 for v in route.values())
    save(
        out / "sources.csv",
        [
            dict(cap=c, arm=a, group=g, **v)
            for (c, a, g), v in total.items()
            if g in ("all", "valid", "nonuser")
        ],
    )
    save(
        out / "tasks.csv",
        [
            dict(cap=c, arm=a, task=g, **v)
            for (c, a, g), v in total.items()
            if g not in ("all", "valid", "nonuser")
        ],
    )
    save(out / "routes.csv", [dict(cap=c, arm=a, **v) for (c, a), v in route.items()])
    save(
        out / "fields.csv",
        [dict(version=v, cap=c, arm=a, **d) for (v, c, a), d in fields.items()],
    )
    bootstrap(hist, out)


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
