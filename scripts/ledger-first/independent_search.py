"""Blind retrieval over the frozen document snapshot. No reference labels."""

import math
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

import httpx
import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-m3"))
from embed_m3 import check, fingerprint, texts, vectorize
from prepare import STOP

from endpoint_refs import fragments
from fields_ingest import stem
from leads_luna import write
from measure import documents, files, save, sha, unpack
from reader import digest, load


@lru_cache(maxsize=100000)
def normalize(word):
    return stem(word)


def terms(text):
    return Counter(
        normalize(w)
        for w in re.findall(r"[a-z0-9]+", text.casefold())
        if w not in STOP and (len(w) > 1 or w.isdigit())
    )


def lexical(documents, queries):
    wanted = set().union(*queries)
    df = Counter()
    rows = []
    lengths = []
    for doc in documents:
        counts = terms(doc)
        lengths.append(sum(counts.values()))
        hits = {w: counts[w] for w in counts.keys() & wanted}
        df.update(hits.keys())
        rows.append(hits)
    n = len(rows)
    avg = sum(lengths) / n or 1
    weights = {k: math.log((n + 1) / (num + 0.5)) for k, num in df.items()}
    results = []
    for q in queries:
        scores = []
        for i, row in enumerate(rows):
            k = 1.2 * (0.25 + 0.75 * lengths[i] / avg)
            scores.append(
                sum(
                    weights[w] * row[w] * 2.2 / (row[w] + k)
                    for w in sorted(q)
                    if w in row
                )
            )
        results.append(np.asarray(scores))
    return results


def top(turns, scores, positive=False):
    return [
        turns[i]
        for i in np.argsort(-scores, kind="stable")[:24]
        if not positive or scores[i] > 0
    ]


def fuse(a, b):
    votes = Counter()
    for channel in (a, b):
        for i, t in enumerate(channel, 1):
            votes[t] += 1 / (60 + i)
    return sorted(votes, key=lambda t: (-votes[t], t))[:24]


def encode(prev, h, lab):
    keys = []
    inputs = []
    for name, x in load(prev / "split/packets.json").items():
        for k, value in zip("QAB", [x["question"], *(fragments(x["question"]) or [])]):
            keys.append(name + k)
            inputs.append(value.strip())
    path = lab / "vectors.npz"
    if path.exists():
        with np.load(path) as obj:
            assert obj["hash"].item() == digest([keys, inputs])
            a = obj["a"]
    else:
        with httpx.Client(timeout=120, trust_env=False) as c:
            a = np.vstack(
                [vectorize(c, inputs[i : i + 24]) for i in range(0, len(inputs), 24)]
            )
        np.savez(path, a=a, hash=digest([keys, inputs]))
    check(a, len(keys))
    vectors = dict(zip(keys, a, strict=True))
    matches = []
    for key, vec in vectors.items():
        if key.endswith("Q"):
            scope, j = key[:-1].rsplit("-", 1)
            with np.load(h / "cache" / (scope + ".npz")) as old:
                matches.append(
                    {"name": key[:-1], "cosine": float(old["a"][int(j) - 3] @ vec)}
                )
    assert len(matches) == 200 and min(r["cosine"] for r in matches) > 0.999
    save(lab / "cosines.csv", matches)
    print(
        len(a), "vectors, minimum cosine", min(r["cosine"] for r in matches), flush=True
    )
    return vectors


def retrieve(prev, base, h, lab):
    vectors = encode(prev, h, lab)
    result = {}
    trace = []
    src = base / "sources"
    packets = load(prev / "split/packets.json")
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat"]
        ):
            row = batch.to_pylist()[0]
            scope = f"{split}-{int(row['conversation_id']):02}"
            docs = documents(list(unpack(row["chat"])))
            turns = [x[0] for x in docs.values()]
            qs = [x["question"] for x in load(h / "data" / scope / "blind.json")]
            strings = texts(docs, qs)
            cache = h / "cache" / (scope + ".npz")
            with np.load(cache) as old:
                assert old["digest"].item() == fingerprint(docs, strings)
                matrix = old["a"][:-20]
            check(matrix, len(turns))
            ids, query = [], []
            for j in (1, 2):
                name = f"{scope}-{j}"
                q = packets[name]["question"]
                assert q == qs[j - 3]
                for k, x in zip("QAB", [q, *(fragments(q) or [])]):
                    ids.append(name + k)
                    query.append(terms(x))
            kw = lexical(strings[:-20], query)
            dense = matrix @ np.stack([vectors[k] for k in ids]).T
            for i, k in enumerate(ids):
                a, b = top(turns, kw[i], True), top(turns, dense[:, i])
                result[k] = {"lex": a, "dense": b, "rrf": fuse(a, b)}
            trace.append({"scope": scope, "turns": len(docs), "cache_sha": sha(cache)})
            if len(trace) % 10 == 0:
                print("searched", len(trace), flush=True)
    assert set(result) == set(vectors) and len(trace) == 100
    write(lab / "ranks.json", result)
    save(lab / "sources.csv", trace)


if __name__ == "__main__":
    retrieve(*map(Path, sys.argv[1:]))
