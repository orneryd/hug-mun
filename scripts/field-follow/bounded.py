"""Prevent extra whole histories. Optionally cap gross text bytes as well."""

import heapq
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from compare import BROAD
from dialogue_pack import chats
from measure import save
from page import Reader

from allocate import CAPS, assign, grade


def constrain(cost, cap, w):
    n = cost.shape[1] - 1
    target = min(n, cap)
    limit = max(target, 3 * n // 4)
    if limit == target:
        return [target] * len(w)
    used = [96] * len(w)
    left = int(cost[:, target].sum() - cost[:, 96].sum())
    heap = [(-v, i) for i, v in enumerate(w)]
    heapq.heapify(heap)
    remaining = len(w) * (target - 96)
    while heap and remaining:
        _, i = heapq.heappop(heap)
        p = used[i]
        extra = int(cost[i, p + 1] - cost[i, p])
        if extra > left:
            continue
        used[i] += 1
        remaining -= 1
        left -= extra
        if p + 1 < limit:
            heapq.heappush(heap, (-w[i] / (2 + p - 96), i))
    assert left >= 0
    return used


def read(s, native, out):
    out.mkdir()
    all_counts = {}
    totals = defaultdict(Counter)
    for k, turns, _ in chats(s, False):
        r = Reader(s / "chain-reader-v1/final/chains", k)
        length = {
            t["role"][0] + str(j): len(t["content"].encode("utf-8"))
            for j, t in enumerate(turns, 1)
        }
        costs = np.array(
            [
                length[u] + (length[a] if a else 0)
                for u, a in zip(r.keys, r.replies, strict=True)
            ],
            dtype=np.int64,
        )
        with np.load(s / "distinct-evidence-v1/replay/orders" / (k + ".npz")) as data:
            m = data["mention"]
        cumulative = np.pad(np.cumsum(costs[m], axis=1), ((0, 0), (1, 0)))
        q = json.loads((native / "input" / (k + ".json")).read_text())["questions"]
        w = [4 if BROAD.search(x["text"]) else 1 for x in q]
        n = len(r.keys)
        all_counts[k] = {}
        for cap in CAPS:
            target = min(n, cap)
            limit = max(target, 3 * n // 4)
            arms = {
                "equal": [target] * len(w),
                "bounded": assign(limit, cap, w),
                "bytes": constrain(cumulative, cap, w),
                "tie": constrain(cumulative[::-1], cap, w[::-1])[::-1],
            }
            for arm, counts in arms.items():
                payload = sum(int(cumulative[j, x]) for j, x in enumerate(counts))
                if arm in ("bytes", "tie"):
                    assert payload <= int(cumulative[:, target].sum())
                assert max(counts) <= limit and sum(counts) <= target * len(w)
                totals[cap, arm].update(
                    exchanges=sum(counts),
                    payload=payload,
                    whole=sum(x == n for x in counts),
                )
            all_counts[k][cap] = arms
    (out / "budgets.json").write_text(json.dumps(all_counts))
    save(out / "cost.csv", [dict(cap=c, arm=a, **v) for (c, a), v in totals.items()])


if __name__ == "__main__":
    s, native, out = map(Path, sys.argv[1:])
    read(s, native, out / "bounded")
    grade(s, out / "bounded")
