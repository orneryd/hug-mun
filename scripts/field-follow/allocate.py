"""Distribute an identical number of display slots over a batch. No scoring keys."""

import ast
import heapq
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from compare import BROAD
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from page import Reader

CAPS = (120, 192, 384, 768)


def assign(n, cap, weights):
    if n < 0 or cap < 96 or not weights or min(weights) <= 0:
        raise ValueError("invalid budget")
    base = min(n, 96)
    target = min(n, cap)
    if target == n:
        return [n] * len(weights)
    heap = [(-w, i) for i, w in enumerate(weights)]
    heapq.heapify(heap)
    result = [base] * len(weights)
    for _ in range((target - base) * len(weights)):
        _, i = heapq.heappop(heap)
        result[i] += 1
        if result[i] < n:
            heapq.heappush(heap, (-weights[i] / (1 + result[i] - base), i))
    assert (
        sum(result) == target * len(weights)
        and min(result) >= base
        and max(result) <= n
    )
    return result


def read(s, native, out):
    allocations = {}
    for f in sorted((native / "input").glob("*.json")):
        r = Reader(s / "chain-reader-v1/final/chains", f.stem)
        questions = json.loads(f.read_text())["questions"]
        broad = [bool(BROAD.search(q["text"])) for q in questions]
        with np.load(
            s / "distinct-evidence-v1/replay/orders" / (f.stem + ".npz")
        ) as data:
            m = data["mention"]
        weights = {
            "equal": [1] * len(questions),
            "broad": [4 if b else 1 for b in broad],
            "reverse": [1 if b else 4 for b in broad],
            "segments": [len({r.episode[r.keys[i]] for i in x[:96]}) for x in m],
        }
        allocations[f.stem] = {
            cap: {arm: assign(len(r.keys), cap, w) for arm, w in weights.items()}
            for cap in CAPS
        }
    (out / "budgets.json").write_text(json.dumps(allocations))


def grade(s, out):
    allocations = json.loads((out / "budgets.json").read_text())
    totals = defaultdict(Counter)
    history = defaultdict(Counter)
    for k, ts, meta in chats(s, True):
        r = Reader(s / "chain-reader-v1/final/chains", k)
        ids, _ = addresses(ts)
        qlist = [(cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs]
        with np.load(s / "distinct-evidence-v1/replay/orders" / (k + ".npz")) as data:
            m = data["mention"]
        for j, ((cat, q), seq) in enumerate(zip(qlist, m, strict=True)):
            status, _ = sources(q.get("source_chat_ids"), ids)
            mapped = status in ("valid", "nonuser")
            required = (
                {ids[x][0] for x in flatten(q["source_chat_ids"])} if mapped else set()
            )
            pos = {
                src: i
                for i, x in enumerate(seq, 1)
                for src in (r.keys[x], r.replies[x])
                if src
            }
            need = [pos[x] for x in required]
            for cap in CAPS:
                fixed = min(cap, len(seq))
                before = mapped and max(need) <= fixed
                for arm, counts in allocations[k][str(cap)].items():
                    size = counts[j]
                    ok = mapped and max(need) <= size
                    both = size < len(seq) and fixed < len(seq)
                    diff = int(ok) - int(before)
                    history[k][cap, arm] += diff
                    for task in ("all", cat):
                        totals[cap, arm, task].update(
                            queries=1,
                            display=size,
                            mapped=int(mapped),
                            complete=int(ok),
                            wins=int(diff > 0),
                            losses=int(diff < 0),
                            addresses=sum(t <= size for t in need),
                            entire=int(mapped and size == len(seq)),
                            partial=int(mapped and both),
                            net_partial=diff if both else 0,
                        )
    assert totals[120, "equal", "all"]["complete"] == 1259
    keys = list(next(iter(history.values())))
    rng = np.random.default_rng(20261221)
    samples = np.zeros((5000, len(keys)), dtype=int)
    for part in sorted({k.split("-")[0] for k in history}):
        v = np.array(
            [
                [history[k][key] for key in keys]
                for k in sorted(history)
                if k.split("-")[0] == part
            ]
        )
        samples += v[rng.integers(len(v), size=(5000, len(v)))].sum(axis=1)
    for i, (cap, arm) in enumerate(keys):
        c = totals[cap, arm, "all"]
        expected = totals[cap, "equal", "all"]["display"]
        if arm in ("bytes", "tie"):
            assert c["display"] <= expected
        else:
            assert c["display"] == expected
        c.update(
            low=np.percentile(samples[:, i], 2.5),
            high=np.percentile(samples[:, i], 97.5),
        )
    for label, overall in (("budget", True), ("budget-tasks", False)):
        save(
            out / (label + ".csv"),
            [
                dict(cap=c, arm=a, task=t, **v)
                for (c, a, t), v in totals.items()
                if (t == "all") == overall
            ],
        )


if __name__ == "__main__":
    s, native, out = map(Path, sys.argv[1:])
    read(s, native, out)
    grade(s, out)
