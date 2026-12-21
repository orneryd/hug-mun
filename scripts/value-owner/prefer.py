"""Rerank proposals on a sealed graph. Never filter or adjudicate a value."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from measure import save
from page import Reader
from read_slot import words
from relation import features, scores

ARMS = ("frozen", "clause", "argument")


def bonus(terms, context):
    return min(2, len(terms & context))


def contexts(x, t, doc):
    src, lo, hi, unit, value = x[:5]
    assert [t[k] for k in ("Source", "Lo", "Hi", "Unit", "Value")] == [
        src,
        lo,
        hi,
        unit,
        value,
    ]
    start, end = x[8:10]
    assert doc[lo:hi] == x[10]
    assert all(
        start <= a < b <= end and (b <= lo or a >= hi) for a, b, _, _ in t["Spans"]
    )
    arg = words(" ".join(doc[a:b] for a, b, _, _ in t["Spans"]))
    return words(doc[start:lo] + " " + doc[hi:end]), arg


def rank(order, keys, post, signals, terms, old, values, frames):
    first = []
    tail = []
    for pos, idx in enumerate(order[:192]):
        best = [0, 0]
        for j in post.get(keys[idx], ()):
            f = features(old, values[j], frames[j])
            bumps = [bonus(terms, v) for v in signals[j]]
            if pos < 96:
                base = scores(pos, f)[-1]
                first.append((j, [base, base + bumps[0], base + bumps[1]]))
            elif f[1]:
                best = [max(a, b) for a, b in zip(best, bumps, strict=True)]
        if pos >= 96:
            tail.append(
                (int(idx), [1 / (61 + pos), *((1 + v / 4) / (61 + pos) for v in best)])
            )
    return {
        arm: {
            "fields": [j for j, _ in sorted(first, key=lambda x: -x[1][a])],
            "extra": [i for i, _ in sorted(tail, key=lambda x: -x[1][a])][:24],
        }
        for a, arm in enumerate(ARMS)
    }


def run(s, out):
    dest = out / "ranked"
    dest.mkdir()
    rows = []
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            file = k + ".json"
            raw = json.loads((out / "input" / file).read_text())
            docs = {r["id"]: r["text"] for r in raw["reports"]}
            r = Reader(s / "chain-reader-v1/final/chains", k)
            assert r.keys == list(docs)
            bound = json.loads((s / "bound-reader-v1/replay/bound" / file).read_text())
            vals = g["values"]
            got = json.loads((out / "bindings" / file).read_text())
            post = defaultdict(list)
            contexts_by_id = []
            for j, (x, t) in enumerate(zip(vals, got, strict=True)):
                post[t["Source"]].append(j)
                contexts_by_id.append(contexts(x, t, docs[x[0]]))
            prior = s / "distinct-evidence-v1/replay/orders"
            old = json.loads((prior / file).read_text())
            with np.load(prior / (k + ".npz")) as data:
                m = data["mention"]
            results = []
            for q, seq, b, frozen in zip(
                raw["questions"], m, bound["answers"], old, strict=True
            ):
                ranked = rank(
                    seq,
                    r.keys,
                    post,
                    contexts_by_id,
                    words(q["text"]),
                    b["request"],
                    vals,
                    bound["frames"],
                )
                assert ranked["frozen"]["fields"] == frozen["fields"]["mention"]
                assert ranked["frozen"]["extra"] == list(seq[96:120])
                results.append({"arms": ranked, "decision": None})
            assert len(results) == 20
            (dest / file).write_text(json.dumps(results, separators=(",", ":")))
            rows.append(
                {
                    "scope": k,
                    "observations": len(vals),
                    "linked": sum(bool(t["Spans"]) for t in got),
                    "flags": sum(bool(t["Flags"]) for t in got),
                    "challenges": len(g["disputes"]),
                }
            )
            print(k, flush=True)
    assert len(rows) == 100
    save(out / "inventory.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
