"""Blind breadth vs depth allocation. All links below are retrieval hypotheses."""

import json
import sys
from itertools import zip_longest
from math import ceil, sqrt
from pathlib import Path

import numpy as np
from clauses import csv_rows
from discover import graph as search
from guided_route import time_first
from measure import save, sha
from packet import checks, expense, prior
from prewrite import encode
from session_gap import graph, period, prioritize
from source_inventory import arrangement, fuse, lexical, vocab
from span_read import get_graph, inputs
from timeline_axes import keywords
from window_pack import matrix

PATHS = ("Flat", "Recent", "Joint")
ARMS = ("both_pages", "linked", *PATHS, "focusFlat", "focusJoint")
LIMIT = 32000


def pools(keys):
    count = ceil(len(keys) / 100)
    for i in range(count):
        yield keys[i * len(keys) // count : (i + 1) * len(keys) // count]


def links(keys, vectors, terms, heads):
    # Report order is the only order asserted here. No inferred occurrence dates.
    similarity = np.round(vectors @ vectors.T, 6)
    lookup = set(keys)
    result = []
    for i, k in enumerate(keys):
        if heads[k] != k and heads[k] in lookup:
            result.append([k, heads[k]])
        for j in np.argsort(-similarity[i, :i], kind="stable")[:8]:
            earlier = keys[j]
            if similarity[i, j] < 0.55:
                break
            if any(t.isalpha() for t in terms[k] & terms[earlier]):
                if earlier != heads[k]:
                    result.append([k, earlier])
                break
    return result


def select(execute, pool, docs, heads, terms, positions, a, q, vec):
    orders = {m: [] for m in PATHS}
    counts = {"blocks": 0, "paths": 0, "joint": 0, "adjacent": 0, "different": 0}
    for block in pools(pool):
        v = a[[positions[k] for k in block]]
        paths = links(block, v, terms, heads)
        req = {
            "Query": q,
            "Vector": vec.tolist(),
            "Reports": [
                {
                    "ID": k,
                    "Turn": docs[k][0],
                    "Text": docs[k][2][:2200],
                    "Vector": x.tolist(),
                }
                for k, x in zip(block, v, strict=True)
            ],
            "Links": paths,
            "Adjacent": [[b, c] for b, c in zip(block[1:], block)],
            "Cut": docs[next(reversed(docs))][0],
        }
        r = execute(req)
        assert set(r["Flat"]) <= set(block)
        counts["blocks"] += 1
        counts["paths"] += len(paths)
        counts["joint"] += int(bool(r["Joint"]))
        counts["adjacent"] += int(bool(r["Recent"]))
        counts["different"] += int(bool(r["Joint"]) and r["Joint"][:2] != r["Flat"][:2])
        for m in PATHS:
            ranked = r[m] or r["Flat"]
            assert set(ranked) == set(r["Flat"])
            orders[m].append(ranked)
    return {
        m: [k for group in zip_longest(*parts) for k in group if k]
        for m, parts in orders.items()
    }, counts


def candidates(bank, keys, want, idf):
    choices = {}
    for k in keys:
        scored = []
        for j, (_, _, raw, *_) in enumerate(bank[k]):
            terms = keywords(raw)
            if not terms:
                continue
            hits = sum(idf[t] for t in sorted(terms & want))
            # Prefer the opening over later clauses with no additional query evidence.
            value = (hits + 1 / (j + 1)) * min(1, len(terms) / 4) / sqrt(8 + len(terms))
            scored.append((-value, j, len(raw)))
        choices[k] = [(j, n) for _, j, n in sorted(scored)]
    return choices


def reserve(choices, ranked, budget=LIMIT):
    # Reserve a complete assertion where feasible. Never pay twice for a handle.
    chosen = []
    used = set()
    cost = 0

    def take(k, j, n, cap):
        nonlocal cost
        step = n + expense(len(chosen) + 1) - expense(len(chosen))
        if (k, j) in used or cost + step > budget or step > cap:
            return False
        used.add((k, j))
        chosen.append([k, j, 0, n])
        cost += step
        return True

    for i, k in enumerate(ranked):
        share = (budget - cost) // (len(ranked) - i)
        for j, n in choices[k]:
            if take(k, j, n, share):
                break
    # Fill omitted anchors before taking a second statement from any source.
    present = {r[0] for r in chosen}
    for k in ranked:
        if k not in present:
            for j, n in choices[k]:
                if take(k, j, n, budget):
                    break
    for group in zip_longest(*(choices[k] for k in ranked)):
        if budget - cost <= 3:
            break
        for k, pick in zip(ranked, group, strict=True):
            if pick is not None:
                take(k, *pick, budget)
    return arrangement(chosen), cost


def run(s, notes, out):
    graphs, packets = checks(notes)
    folder = out / "pack"
    folder.mkdir()
    clock = s / "prewrite-v1/windows.jsonl"
    assert sha(clock) == next(
        r["sha256"]
        for r in csv_rows(notes / "temporal-prewrite/seal.csv")
        if r["file"] == "windows.jsonl"
    )
    stats = []
    costs = []
    supplement = {}
    files = []
    with search(out) as execute, clock.open() as trace:
        for scope, docs, blind, sims in inputs(s, notes):
            cut, windows = json.loads(next(trace))
            assert cut == windows[-1][0]
            heads, stamps = graph(
                out / "native/probe", out / "clock.log", docs, windows
            )
            bank = get_graph(s / "event-spans-v1", scope, docs, graphs[scope])
            terms, idf = vocab(bank)
            keys = list(docs)
            pos = {k: j for j, k in enumerate(keys)}
            original = prior(s, scope, packets)
            cases = {}
            with np.load(matrix(s, scope)) as data:
                a = data["a"]
            for i, (item, sim) in enumerate(zip(blind, sims, strict=True)):
                name = f"{scope}-{i + 1}"
                q = item["question"]
                start = original[name]["both_pages"]
                methods = {m: start for m in ARMS}
                if time_first(q) == "opening":
                    methods["linked"] = original[name]["linked"]
                    scores = fuse(np.round(sim, 6), lexical(q, terms.values(), idf))
                    rank = prioritize(
                        sorted(keys, key=lambda k: -scores[pos[k]]),
                        heads,
                        stamps,
                        period(q),
                    )
                    seen = {k for k, *_ in start}
                    extra = [k for k in rank if k not in seen and bank[k]][:64]
                    pool = sorted(seen.union(extra), key=pos.get)
                    orders, counts = select(
                        execute, pool, docs, heads, terms, pos, a, q, a[len(keys) + i]
                    )
                    stats.append(
                        dict(
                            name=name,
                            old=len(seen),
                            pool=len(pool),
                            retrieved=len(orders["Flat"]),
                            **counts,
                        )
                    )
                    choices = candidates(bank, pool, keywords(q), idf)
                    for m in ARMS[2:]:
                        ranking = orders[m.removeprefix("focus")]
                        if m.startswith("focus"):
                            ranking = ranking[:128]
                        rows, n = reserve(choices, ranking)
                        assert len(encode(bank, rows)[0]) == n <= LIMIT
                        methods[m] = rows
                    omitted = [k for k in pool if k not in set(orders["Joint"])]
                    extra_rows, charged = reserve(choices, orders["Joint"] + omitted)
                    assert len(encode(bank, extra_rows)[0]) == charged <= LIMIT
                    supplement[name] = [omitted, extra_rows]
                    for m, rows in methods.items():
                        body, view = encode(bank, rows)
                        costs.append(
                            {
                                "name": name,
                                "method": m,
                                "chars": len(body),
                                "reports": len(view),
                                "added": len(view.keys() - seen),
                                "lost": len(seen - view.keys()),
                            }
                        )
                cases[name] = methods
            file = folder / (scope + ".json")
            file.write_text(json.dumps(cases, separators=(",", ":")))
            files.append(file)
            print(scope, flush=True)
        assert not trace.read().strip()
    assert len(stats) == 221 and len(files) == 100
    (out / "supplement.json").write_text(json.dumps(supplement, separators=(",", ":")))
    save(out / "paths.csv", stats)
    save(out / "costs.csv", costs)
    save(
        out / "seal.csv",
        [
            {"file": str(f.relative_to(out)), "sha256": sha(f)}
            for f in files + [out / "paths.csv", out / "costs.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
