"""Append previously unselected turns to a protected prefix without seeing answers."""

import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from clauses import csv_rows
from independent_search import (
    documents,
    files,
    fingerprint,
    lexical,
    terms,
    texts,
    top,
    unpack,
)
from measure import save, sha
from parallel_search import passage, structured, weave
from question_audit import proposals
from reader import digest, load
from requery import cost

CAPS = {
    "deep16": (16000, None),
    "deep32": (32000, None),
    "base": (16000, 24),
    "chars": (32000, 24),
    "turns": (16000, 48),
    "both": (32000, 48),
}


def extend(prefix, order, sizes, budget, cap):
    kept = list(prefix)
    left = budget - sum(sizes[i] for i in kept)
    assert left >= 0 and len(kept) <= cap and len(set(kept)) == len(kept)
    for turn in order:
        if len(kept) == cap:
            break
        if turn not in kept and sizes[turn] <= left:
            kept.append(turn)
            left -= sizes[turn]
    return kept


def questions(s, notes):
    return {
        n: (q, ws, x)
        for n, q, ws, x in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }


def matrix(s, scope):
    return s / "beam-m3-2026-12-17/cache" / (scope + ".npz")


def prepare(s, notes, lab):
    saved = notes / "temporal-independent"
    prev = s / "temporal-independent-v1"
    hashes = {r["path"]: r["sha256"] for r in csv_rows(saved / "hashes.csv")}
    for f in ("ranks.json", "split/packets.json"):
        assert sha(prev / f) == hashes[f]
    caches = {r["scope"]: r["cache_sha"] for r in csv_rows(saved / "sources.csv")}
    rank = load(prev / "ranks.json")
    requests = questions(s, notes)
    path = notes / "temporal-requery/protected/retrieval.csv"
    assert sha(path) == csv_rows(path.parent / "frozen.csv")[0]["sha256"]
    prefixes = {r["name"]: r for r in csv_rows(path) if r["arm"] == "question"}
    initial = {
        r["name"]: r
        for r in csv_rows(notes / "temporal-parallel/results/retrieval.csv")
        if r["arm"] == "parallel"
    }
    rows = []
    inventory = []
    src = s / "beam-full-2026-12-17/sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            r = batch.to_pylist()[0]
            scope = f"{split}-{int(r['conversation_id']):02}"
            docs = documents(list(unpack(r["chat"])))
            turns = [v[0] for v in docs.values()]
            ip = s / "ledger-first-2026-12-17/inputs" / (scope + ".json")
            raw = dict(load(ip))
            assert list(raw) == turns
            sizes = {i: cost(i, passage(raw[i])) for i in turns}
            corpus = texts(docs, [])
            assert sha(matrix(s, scope)) == caches[scope]
            with np.load(matrix(s, scope)) as v:
                qq = [
                    x["question"]
                    for x in load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
                ]
                assert v["digest"].item() == fingerprint(docs, corpus + qq)
                vectors = v["a"]
                dense = vectors[:-20] @ vectors[-2:].T
                assert len(dense) == len(turns)
            inventory.append(
                {"scope": scope, "inputs": sha(ip), "cache": caches[scope]}
            )
            asks = {}
            for number in (1, 2):
                name = f"{scope}-{number}"
                q, words, x = requests[name]
                assert q == qq[number - 3]
                for k in "ab":
                    asks[name, k] = terms(structured(words, x, k, True))
            weights = lexical(corpus, list(asks.values()))
            ranks = {
                key: top(turns, v, True) for key, v in zip(asks, weights, strict=True)
            }
            for number in (1, 2):
                name = f"{scope}-{number}"
                a, b = [ranks[name, k] for k in "ab"]
                stream = weave(
                    rank[name + "Q"]["rrf"], list(dict.fromkeys(weave(a, b)))[:24]
                )
                assert extend([], stream, sizes, 16000, 24) == list(
                    map(int, initial[name]["turns"].split())
                )
                row = prefixes[name]
                prefix = list(map(int, row["turns"].split()))
                assert digest([passage(raw[i]) for i in prefix]) == row["context"]
                deeper = stream + [
                    turns[i] for i in np.argsort(-dense[:, number - 1], kind="stable")
                ]
                for arm, (budget, cap) in CAPS.items():
                    selected = (
                        prefix
                        if arm == "base"
                        else extend(
                            prefix,
                            stream if cap else deeper,
                            sizes,
                            budget,
                            cap or len(turns),
                        )
                    )
                    rows.append(
                        {
                            "name": name,
                            "arm": arm,
                            "chars": sum(sizes[i] for i in selected),
                            "turns": " ".join(map(str, selected)),
                            "context": digest([passage(raw[i]) for i in selected]),
                        }
                    )
            if len(inventory) % 10 == 0:
                print(len(inventory), flush=True)
    assert len(rows) == len(CAPS) * 200 and len(inventory) == 100
    save(lab / "inventory.csv", inventory)
    save(lab / "windows.csv", rows)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
