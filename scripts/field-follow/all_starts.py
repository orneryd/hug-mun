"""Inspect the value of adding starting points after the field reads are sealed."""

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
from page import Reader

from follow import Follow, extend


def leads(graph, starts, pos):
    weight = defaultdict(float)
    count = 0
    for i in starts:
        fresh = sorted({j for j, _ in graph.neighbors(i) if pos[j] >= 96})
        count += len(fresh)
        for j in fresh:
            weight[j] += 1.0 / (16 + pos[i]) / len(fresh)
    return weight, count


def expand(graph, qi, tr):
    order = list(map(int, graph.mention[qi]))
    pos = {j: i for i, j in enumerate(order)}
    page = order[:96]
    previous = list(dict.fromkeys(page[:4] + [graph.src[x] for x in tr["anchors"]]))
    assert set(previous) <= set(page)
    result = {"control": {"ids": order[96:120], "count": 0, "pool": 0}}
    for mode, starts in (("limited", previous), ("full", page)):
        weight, count = leads(graph, starts, pos)
        for kind in ("prior", "vote"):
            queue = sorted(
                weight, key=lambda j: (-weight[j] if kind == "vote" else 0, pos[j])
            )
            chosen = extend(page, order[96:], queue, 24, True)
            result[mode + "_" + kind] = {
                "ids": chosen[96:],
                "count": count,
                "pool": len(queue),
            }
    return result


def run(s, native, out):
    dest = out / "seeds"
    dest.mkdir()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            file = g["scope"] + ".json"
            graph = Follow(s, native, g)
            records = json.loads((out / "reads" / file).read_text())
            results = [expand(graph, i, tr) for i, tr in enumerate(records)]
            (dest / file).write_text(json.dumps(results, separators=(",", ":")))


def grade(s, out):
    totals = defaultdict(Counter)
    potential = defaultdict(Counter)
    hist = defaultdict(Counter)
    for k, ts, meta in chats(s, True):
        ids, _ = addresses(ts)
        r = Reader(s / "chain-reader-v1/final/chains", k)
        idx = {
            x: i
            for i, p in enumerate(zip(r.keys, r.replies, strict=True))
            for x in p
            if x
        }
        tasks = [(c, q) for c, qs in ast.literal_eval(meta).items() for q in qs]
        traces = json.loads((out / "seeds" / (k + ".json")).read_text())
        with np.load(s / "distinct-evidence-v1/replay/orders" / (k + ".npz")) as data:
            m = data["mention"]
        for (cat, q), tr, seq in zip(tasks, traces, m, strict=True):
            status, _ = sources(q.get("source_chat_ids"), ids)
            if status not in ("valid", "nonuser"):
                continue
            need = {ids[x][0] for x in flatten(q["source_chat_ids"])}
            page = set(seq[:96])
            pending = {idx[x] for x in need} - page
            if pending:
                potential[cat].update(
                    n=1,
                    capacity=int(len(pending) <= 24),
                    one=int(len(pending) == 1),
                    all_absent=int(all(idx[x] in pending for x in need)),
                )
            for mode, t in tr.items():
                picked = set(t["ids"])
                assert (
                    len(picked) == len(t["ids"]) == len(seq[96:120])
                    and not page & picked
                )
                hit = pending <= picked
                if mode == "control":
                    assert t["ids"] == list(seq[96:120])
                    ok = hit
                hist[k][mode] += int(hit) - int(ok)
                for name in ("all", cat):
                    totals[mode, name].update(
                        n=1,
                        complete=int(hit),
                        wins=int(hit and not ok),
                        losses=int(ok and not hit),
                        hits=sum(idx[x] in (page | picked) for x in need),
                        changed=int(picked != set(seq[96:120])),
                        edges=t["count"],
                        pool=t["pool"],
                        no_lead=int(not t["pool"]),
                    )
    assert totals["control", "all"]["complete"] == 1259
    assert sum(c["n"] for c in potential.values()) == 522
    save(out / "capacity.csv", [dict(task=t, **v) for t, v in potential.items()])
    save(
        out / "starts.csv", [dict(mode=m, task=t, **v) for (m, t), v in totals.items()]
    )
    modes = list(next(iter(hist.values())))
    samples = np.zeros((5000, len(modes)), dtype=int)
    rng = np.random.default_rng(20261221)
    for part in sorted({k.split("-")[0] for k in hist}):
        v = np.array(
            [
                [hist[k][key] for key in modes]
                for k in sorted(hist)
                if k.split("-")[0] == part
            ]
        )
        samples += v[rng.integers(len(v), size=(5000, len(v)))].sum(axis=1)
    save(
        out / "starts-paired.csv",
        [
            {
                "mode": m,
                "low": np.percentile(samples[:, i], 2.5),
                "high": np.percentile(samples[:, i], 97.5),
            }
            for i, m in enumerate(modes)
        ],
    )


if __name__ == "__main__":
    s, native, out = map(Path, sys.argv[1:])
    run(s, native, out)
    grade(s, out)
