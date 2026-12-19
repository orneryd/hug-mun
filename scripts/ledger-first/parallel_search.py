"""Full conversation search. Combine independent rankings before packing evidence."""

import sys
from itertools import zip_longest
from pathlib import Path

import pyarrow.parquet as pq

from clauses import csv_rows
from endpoint_refs import fragments
from independent_search import (
    documents,
    files,
    fuse,
    lexical,
    terms,
    texts,
    top,
    unpack,
)
from independent_trial import TAIL
from measure import save, sha
from neighbor_trial import proof
from question_audit import anchors, proposals, valid
from reader import digest, load

LIMIT = 16000
SLOTS = 24
ARMS = ("whole", "split", "spans", "parallel")


def weave(a, b):
    return [v for pair in zip_longest(a, b) for v in pair if v is not None]


def select(case):
    cost = dict(case["sizes"])
    budget = case["budget"]
    result = []
    for uid in weave(case["left"], case["right"]):
        if len(result) == case["slots"]:
            break
        if uid not in result and cost[uid] <= budget:
            result.append(uid)
            budget -= cost[uid]
    f = case["feasible"]
    answer = f[0] if len(f) == 1 and f[0] in result and not case["conflict"] else None
    return [result, answer]


def combine(
    a, b, sizes, checks, *, slots=SLOTS, budget=LIMIT, feasible=(), conflict=False
):
    case = {
        "left": a,
        "right": b,
        "sizes": [[i, sizes[i]] for i in sorted(set(a + b))],
        "slots": slots,
        "budget": budget,
        "feasible": list(feasible),
        "conflict": conflict,
    }
    checks.append(case)
    return select(case)


def verify(cases):
    for i in range(0, len(cases), 350):
        part = cases[i : i + 350]
        assert proof("ParallelSearch", part) == [select(x) for x in part]
    print(len(cases), "merges matched", flush=True)


def structured(words, data, side, expand):
    x = data[side]
    if not valid(x):
        return ""
    indices = set(range(x["lo"], x["hi"] + 1))
    if x["actor"]:
        indices.add(x["actor"])
    if expand:
        for i, j in anchors(words, data).items():
            token = words[j - 1]
            if i in indices and (
                (token[0].isupper() and len(token) > 1)
                or (
                    words[i - 1].lower() in ("it", "its")
                    and token.isalpha()
                    and len(token) > 2
                )
            ):
                indices.add(j)
    return " ".join(words[i - 1] for i in sorted(indices))


def passage(text):
    return TAIL.sub("", text).strip()[:1000]


def search(s, notes, lab):
    prev = s / "temporal-independent-v1"
    hashes = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes / "temporal-independent/hashes.csv")
    }
    for path in ("ranks.json", "split/packets.json"):
        assert sha(prev / path) == hashes[path]
    original = load(prev / "ranks.json")
    proposals_by_name = {
        n: (q, ws, x)
        for n, q, ws, x in proposals(
            prev / "split/packets.json", notes / "temporal-actions/literal.csv"
        )
    }
    src = s / "beam-full-2026-12-17/sources"
    trace = []
    checks = []
    seen = set()
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            row = batch.to_pylist()[0]
            scope = f"{split}-{int(row['conversation_id']):02}"
            docs = documents(list(unpack(row["chat"])))
            turns = [r[0] for r in docs.values()]
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
            assert set(turns) == set(raw)
            sizes = {t: len(f"[Turn {t}] {passage(raw[t])}\n") for t in turns}
            requests = {}
            for j in (1, 2):
                name = f"{scope}-{j}"
                q, ws, x = proposals_by_name[name]
                requests[name, "whole", "q"] = terms(q)
                for side, ref in zip("ab", fragments(q) or ("", ""), strict=True):
                    requests[name, "split", side] = terms(ref)
                    for arm in ("spans", "parallel"):
                        requests[name, arm, side] = terms(
                            structured(ws, x, side, arm == "parallel")
                        )
            # One scan of the same document collection for all independent channels.
            weights = lexical(texts(docs, []), list(requests.values()))
            ranks = {
                k: top(turns, v, True) for k, v in zip(requests, weights, strict=True)
            }
            for j in (1, 2):
                name = f"{scope}-{j}"
                seen.add(name)
                q = original[name + "Q"]
                assert (
                    ranks[name, "whole", "q"] == q["lex"]
                    and fuse(q["lex"], q["dense"]) == q["rrf"]
                )
                for arm in ARMS:
                    left = q["rrf"]
                    right = []
                    if arm != "whole":
                        a, b = [ranks[name, arm, side] for side in "ab"]
                        right, _ = combine(
                            a, b, dict.fromkeys(a + b, 1), checks, budget=SLOTS
                        )
                    order, _ = combine(left, right, sizes, checks)
                    chars = sum(sizes[t] for t in order)
                    assert chars <= LIMIT and len(order) == len(set(order)) <= SLOTS
                    trace.append(
                        {
                            "name": name,
                            "arm": arm,
                            "chars": chars,
                            "count": len(order),
                            "new": len(set(order) - set(left)),
                            "turns": " ".join(map(str, order)),
                            "context": digest([passage(raw[t]) for t in order]),
                        }
                    )
            if len(seen) % 40 == 0:
                print(len(seen), "questions", flush=True)
    assert len(seen) == 200 and len(trace) == 800
    verify(checks)
    save(lab / "output/retrieval.csv", trace)


if __name__ == "__main__":
    search(*map(Path, sys.argv[1:]))
