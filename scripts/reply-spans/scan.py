"""Index all messages before reading questions. No labels or rubric input."""

import json
import sys
from pathlib import Path

import numpy as np
from cursor import LIMITS
from dialogue_pack import chats
from inventory import addresses
from pack_source import dump
from page import Reader
from read_slot import words

from span_index import Index


def run(s, native, baseline, out):
    dest = out / "results"
    dest.mkdir(parents=True)
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(ts)
        parents = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
        records = {
            k: [k, t["role"], t["time_anchor"], t["content"]] for k, t in docs.items()
        }
        index = Index(records, parents)
        prior = json.loads((baseline / "results" / name).read_text())
        raw = json.loads((native / "input" / name).read_text())
        with np.load(
            s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")
        ) as data:
            sequences = data["mention"]
        result = []
        for question, seq, reference in zip(
            raw["questions"], sequences, prior, strict=True
        ):
            query = words(question["text"])
            hit = index.lookup(query)
            packets = {}
            for cap in LIMITS:
                ref = reference[str(cap)]
                pairs = [(r.keys[i], r.replies[i]) for i in seq[: cap // 128]]
                pool = [k for pair in pairs for k in pair if k]
                assert len(pairs) == ref["depth"] and len(set(pool)) == len(pool)
                fixed = {u for u, _ in pairs} | {a for _, a in pairs[:3]}
                expected = ref["arms"]["hold_whole"]
                prefix = [k for k in ref["arms"]["size"]["opened"] if k in fixed]
                costs = {
                    a: (p - 2) * index.price[a]
                    for p, (_, a) in enumerate(pairs)
                    if p >= 3 and a
                }
                arms = index.select(query, hit, pool, list(costs), costs, prefix, cap)
                assert arms["protected"]["opened"] == expected["opened"]
                assert arms["protected"]["bytes"] == expected["charged"]
                packets[cap] = arms
            result.append(packets)
        assert len(result) == 20
        (dest / name).write_text(dump(result))
        print(scope, len(parents), sum(map(len, index.ranges.values())), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
