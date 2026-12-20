"""Cross-report retrieval using proposal groups. No scoring inputs or trusted writes."""

import json
import math
import sys
from bisect import bisect_left
from collections import defaultdict
from heapq import nlargest
from pathlib import Path

import numpy as np
from bridge import Index, mass, retrieve
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from measured_spans import topics
from packet import bank_for, checks
from reader import load
from session_gap import graph as sections
from session_gap import period
from span_read import inputs
from window_pack import matrix


def anchors(index, rows, sim, want, heads):
    seen = set()
    best = {}
    for k, j, a, b in rows:
        addr = (k, j)
        seen.add(addr)
        if addr not in index.rows or a or b != len(index.bank[k][j][2]):
            continue
        value = mass(index.rows[addr] & want, index.idf)
        if k not in best or value > best[k][0]:
            best[k] = (value, j)
    grouped = defaultdict(list)
    for k in sorted(best, key=index.idx.get):
        strength = sim[k] + best[k][0] / 12
        for h in (None, heads[k]):
            grouped[h].append((index.idx[k], k, best[k][1], strength))
    return seen, grouped


def neighbor(options, i):
    p = bisect_left(options, (i,))
    return max(
        (x for x in options[max(0, p - 1) : p + 2] if x[0] != i),
        key=lambda x: x[3] + 1 / (1 + abs(x[0] - i)),
        default=None,
    )


def candidates(idx, rows, q, sim, heads, stamps):
    want = topics(q)
    seen, groups = anchors(idx, rows, sim, want, heads)
    dates = period(q)
    # Search all topic postings. Dense search also admits paraphrases.
    scope = set(nlargest(96, idx.keys, key=sim.__getitem__))
    for word in sorted(want):
        scope.update(k for k, j in idx.pos[word])
    scores = {}
    for k in sorted(scope, key=idx.idx.get):
        value = 0
        choice = None
        for j in range(len(idx.bank[k])):
            dest = (k, j)
            if dest in seen or dest not in idx.rows:
                continue
            ws = idx.rows[dest]
            detail = mass(want & ws, idx.idf) / math.sqrt(8 + len(ws))
            merit = (
                detail
                + 0.10 * min(3, len(idx.cues[k][j]))
                + 0.07 * math.log(1 + len(ws))
            )
            if choice is None or merit > value:
                value, choice = merit, dest
        if choice is None:
            continue
        day = stamps[heads[k]][1]
        bonus = 1 if dates and dates[0] <= day <= dates[1] else 0
        scores[choice] = value + 4 * sim[k] + bonus
    plans = {}
    for policy in ("open", "group"):
        pairs = []
        for dest in sorted(scores, key=scores.get, reverse=True):
            k = dest[0]
            opts = groups[heads[k] if policy == "group" else None]
            source = neighbor(opts, idx.idx[k])
            if source is None:
                continue
            _, u, v, _ = source
            assert (u, v) in seen and dest not in seen and u != k
            if policy == "group":
                assert heads[k] == heads[u]
            pairs.append(((u, v), dest))
            if len(pairs) == 24:
                break
        plans[policy] = pairs
    return plans


def run(s, notes, base, prior, out):
    verify(notes, prior, "seal.csv", "report-bridge")
    verify(notes, out, "index.csv", "action-index")
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, s / "prewrite-v1", "seal.csv", "temporal-prewrite")
    graphs, _ = checks(notes)
    (out / "paths").mkdir()
    seals = []
    stats = []
    with (
        graph(out / "graph") as execute,
        (s / "prewrite-v1/windows.jsonl").open() as stream,
    ):
        for scope, docs, qs, sims in inputs(s, notes):
            cut, windows = json.loads(next(stream))
            assert cut == windows[-1][0]
            heads, stamps = sections(
                base / "native/probe", out / "blocks.log", docs, windows
            )
            name = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            assert list(bank) == list(docs)
            idx = Index(bank, load(out / "actions" / name))
            obs = load(out / "observations" / name)
            baseline = load(prior / "pack" / name)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            results = {}
            for i, (question, sim) in enumerate(zip(qs, sims, strict=True)):
                key = f"{scope}-{i + 1}"
                q = question["question"]
                rows = baseline[key]["source"]["rows"]
                plans = candidates(
                    idx,
                    rows,
                    q,
                    {k: round(float(sim[j]), 6) for j, k in enumerate(docs)},
                    heads,
                    stamps,
                )
                entry = {}
                for policy, pairs in plans.items():
                    if policy == "group" and pairs == plans["open"]:
                        rec = entry["open"]
                    else:
                        rec = retrieve(
                            execute,
                            idx,
                            obs,
                            pairs,
                            q,
                            vec[len(docs) + i].tolist(),
                            lambda k, idx=idx, vec=vec: vec[idx.idx[k]].tolist(),
                        )
                        rec["pairs"] = pairs
                    entry[policy] = rec
                    stats.append(
                        {
                            "name": key,
                            "policy": policy,
                            "groups": len(stamps),
                            "pairs": len(pairs),
                            "same": sum(heads[x[0]] == heads[y[0]] for x, y in pairs),
                            "joint": int(bool(rec["joint"])),
                            "flat": int(bool(rec["flat"])),
                            "both": rec["both"],
                            "one": rec["one"],
                            "promoted": int(
                                bool(rec["joint"] and rec["joint"][0] != rec["flat"][0])
                            ),
                        }
                    )
                results[key] = entry
            p = out / "paths" / name
            p.write_text(json.dumps(results, separators=(",", ":")))
            seals.append({"file": str(p.relative_to(out)), "sha256": sha(p)})
            print(scope, flush=True)
        assert not stream.read().strip()
    assert len(stats) == 4000 and len(seals) == 100
    save(out / "runs.csv", stats)
    save(
        out / "winners.csv",
        seals + [{"file": "runs.csv", "sha256": sha(out / "runs.csv")}],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
