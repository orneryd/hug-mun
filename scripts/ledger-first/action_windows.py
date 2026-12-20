"""Retrieve report chains by question similarity and local support. No answer keys."""

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from clauses import csv_rows
from measure import save, sha
from operation_router import route, spread
from operation_router_dense import label, restore_compact
from reader import load
from span_read import bag
from window_pack import matrix

ACTION = re.compile(
    r"\b(?:[a-z]{3,}(?:ed|ing)|went|got|gave|made|paid|took|bought|saw|ran|lost|won|met|sent|set|read|broke|found|wrote|built|sold|left|began|drove|chose|spoke)\b",
    re.IGNORECASE,
)
MODES = ("direct", "single", "overlap")
SIZES = (192, 384)


def support(scores, windows):
    """Window evidence is the mean of its two strongest other reports (or fewer)."""
    result = [0.0] * len(scores)
    for w in windows:
        top = sorted(w, key=scores.__getitem__, reverse=True)[:3]
        for i in w:
            peers = [scores[j] for j in top if j != i][:2]
            if peers:
                result[i] = max(result[i], sum(peers) / len(peers))
    return result


def rank(keys, anchors, lexical, similarity, windows):
    assert len(keys) == len(lexical) == len(similarity)
    dense = np.argsort(-similarity, kind="stable")
    inv = np.empty(len(keys), dtype=np.int64)
    inv[dense] = np.arange(len(keys))
    sparse = sorted(range(len(keys)), key=lambda i: -lexical[i])
    weights = [60 / (60 + int(j)) for j in inv]
    for r, i in enumerate(sparse):
        if lexical[i]:
            weights[i] += 60 / (60 + r)
    for mode in MODES:
        bonus = (
            [0.0] * len(keys)
            if mode == "direct"
            else support(weights, windows[::2] if mode == "single" else windows)
        )
        order = sorted(range(len(keys)), key=lambda i: -(weights[i] + 0.5 * bonus[i]))
        yield mode, list(dict.fromkeys([*anchors, *(keys[i] for i in order)]))


def statement(span, query, idf):
    text = span[2]
    terms = bag(text)
    related = sum(1 + idf[w] for w in sorted(terms & query))
    distinct = sum(min(5, idf[w]) for w in sorted(terms) if len(w) > 2)
    # A cue can increase retrieval priority, never change the stored role or blocked flag.
    action = bool(ACTION.search(text))
    return (
        3 * related
        + distinct / math.sqrt(max(1, len(terms)))
        + 3 * action
        + int(not span[4])
    )


def pack(bank, order, q, weights, idf, actions):
    if not actions:
        return spread(bank, order, q, label, weights)
    query = bag(q)
    indices = {
        k: sorted(
            range(len(bank[k])), key=lambda i, k=k: -statement(bank[k][i], query, idf)
        )
        for k in order
    }
    view = {k: [bank[k][i] for i in ids] for k, ids in indices.items()}
    size, ptr = spread(view, order, "", label, weights)
    return size, {
        k: sorted((indices[k][i], a, b) for i, a, b in parts)
        for k, parts in ptr.items()
    }


def predict(s, notes, base, lab):
    windows = load(lab / "index.json")
    graphs = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    cached = {
        r["scope"]: r["cache"]
        for r in csv_rows(notes / "temporal-attention-window/results/inventory.csv")
    }
    folder = lab / "packets"
    folder.mkdir(exist_ok=True)
    saved = []
    counts = []
    for scope in sorted(cached):
        file = scope + ".json"
        assert (
            sha(base / "graph" / file) == graphs[scope]
            and sha(matrix(s, scope)) == cached[scope]
        )
        bank = {"u" + k: v for k, v in load(base / "graph" / file)[1].items()}
        keys = list(bank)
        assert list(dict.fromkeys(i for w in windows[scope] for i in w)) == list(
            range(len(keys))
        )
        terms = [{w for x in xs for w in bag(x[2])} for xs in bank.values()]
        df = Counter(w for words in terms for w in words)
        idf = {w: math.log((1 + len(keys)) / (v + 0.5)) for w, v in df.items()}
        with np.load(matrix(s, scope)) as f:
            vectors = f["a"]
            assert len(vectors) == len(keys) + 20
            sims = vectors[-20:] @ vectors[:-20].T
        outputs = {}
        for i, row in enumerate(
            load(s / "beam-m3-2026-12-17/data" / scope / "blind.json"), 1
        ):
            q = row["question"]
            if route(q) != "sequence":
                continue
            name = f"{scope}-{i}"
            query = bag(q)
            lexical = [sum(idf[w] for w in sorted(query & words)) for words in terms]
            weights = {
                w: 1 + min(5, int(v)) + 6 * int(w in query)
                for w, v in idf.items()
                if len(w) > 2
            }
            for mode, ranked in rank(
                keys, row["ranks"], lexical, sims[i - 1], windows[scope]
            ):
                for n in SIZES:
                    order = ranked[:n]
                    assert (
                        len(order) == min(n, len(keys))
                        and order[: len(row["ranks"])] == row["ranks"]
                    )
                    for actions in (False, True):
                        size, ptr = pack(bank, order, q, weights, idf, actions)
                        width, content = restore_compact(bank, ptr)
                        assert size == width
                        assert all(
                            len({j for j, _, _ in v}) == len(v) for v in ptr.values()
                        )
                        method = mode + ("_action" if actions else "")
                        outputs[f"{name}_{method}_{n}"] = [order, ptr]
                        counts.append(
                            {
                                "name": name,
                                "method": method,
                                "limit": n,
                                "chars": size,
                                "reports": len(content),
                                "spans": sum(map(len, ptr.values())),
                            }
                        )
        path = folder / file
        path.write_text(json.dumps(outputs, separators=(",", ":")))
        saved.append({"file": "packets/" + file, "sha256": sha(path)})
        print(scope, len(outputs), flush=True)
    assert len(counts) == 234 * 12
    save(lab / "counts.csv", counts)
    save(
        lab / "packets-seal.csv",
        saved
        + [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("counts.csv", "graph.csv", "index.json", "windows.jsonl")
        ],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
