"""Build and rank a literal evidence pool before opening any labels."""

import json
import math
import re
import sys
from datetime import date
from functools import lru_cache
from itertools import product
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from bridge import mass, retrieve
from build import GENERIC
from clock_dates import ANCHOR, META
from discover import graph
from endpoint_refs import fragments
from field_retain import mentions
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from pools import alternate
from reader import load
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix
from witness_gate import role

ARMS = ("single", "split", "flat", "Pair")
DAY = re.compile(
    r"\b(?:how many (?:days?|weeks?)|how long|how much time|time (?:gap|difference))\b",
    re.IGNORECASE,
)
SPLIT = re.compile(
    r"\s+(?:and|versus|compared (?:to|with)|before|after|while|then)\s+", re.IGNORECASE
)


def parse(q):
    endpoints = fragments(q)
    if endpoints and all(keywords(p) for p in endpoints):
        return tuple(endpoints)
    return tuple(p for p in SPLIT.split(q) if keywords(p))[:4] or (q,)


@lru_cache(maxsize=100000)
def dates(t):
    found = []
    for a, b, m, d, y in mentions(t):
        if META.search(t[:a]) or ANCHOR.search(t[:a]):
            continue
        try:
            date(y or 2000, m, d)
        except ValueError:
            continue
        found.append((y, m, d))
    return tuple(dict.fromkeys(found))


def pairs(order):
    seen = set()
    options = []
    for a, b in product(order[0][:8], order[-1][:8]):
        if a[0] == b[0]:
            continue
        options.append((order[0].index(a) + order[-1].index(b), a, b))
    result = []
    for _, a, b in sorted(options):
        mark = tuple(sorted((a, b)))
        if mark in seen:
            continue
        seen.add(mark)
        result.append((a, b))
        if len(result) == 24:
            break
    return result


def unique_turn(ranked):
    done = set()
    result = []
    for k, j in ranked:
        if k not in done:
            result.append((k, j))
            done.add(k)
    return result


def rank(index, keys, obs, q, sim):
    asks = parse(q)
    temporal = bool(DAY.search(q))
    eligible = []
    for k in keys:
        for j, ws in enumerate(index.terms[k]):
            text = index.bank[k][j][2]
            if ws and len(text) <= 480:
                eligible.append(
                    (
                        (k, j),
                        ws,
                        dates(text) if temporal else (),
                        role(text) if temporal else None,
                    )
                )
    focus = keywords(q) - GENERIC

    def lane(part):
        want = keywords(part) - GENERIC
        desired = role(part)
        ranks = {}
        for a, ws, ds, r in eligible:
            k, j = a
            overlap = want & ws
            other = (focus - want) & ws
            score = (
                mass(overlap, index.idf) + 0.18 * mass(other, index.idf)
            ) / math.sqrt(7 + len(ws))
            score += 0.4 * float(sim[index.idx[k]]) + 0.15 / (1 + j)
            if temporal and ds:
                score += 0.9 + 0.25 * (r == desired) + 0.15 * (len(ds) == 1)
            if obs[k][j]:
                score += 0.08
            ranks[a] = score
        return sorted(ranks, key=lambda k: -ranks[k])

    single = lane(q)
    parts = [lane(t) for t in asks] if asks != (q,) else [single]

    def viable(a):
        return not temporal or len(dates(index.bank[a[0]][a[1]][2])) == 1

    lanes = [unique_turn(a for a in ranked if viable(a)) for ranked in parts]
    shortlist = unique_turn(a for a in single if viable(a))
    if len(lanes) == 1:
        lanes = lanes * 2
    return asks, pairs(lanes), shortlist, lanes, single, alternate(*parts)


def run(s, notes, base, prev, space, out):
    for file, study in [("index", "action-index"), ("inventory", "measure-paths")]:
        verify(notes, base, file + ".csv", study)
    verify(notes, prev, "pool-seal.csv", "evidence-gaps")
    verify(notes, space, "seal.csv", "timeline-space")
    for f in ("inventory.csv", "observations"):
        (out / f).symlink_to(base / f)
    extra = load(prev / "candidates.json")
    graphs, _ = checks(notes)
    (out / "graph").mkdir()
    (out / "graph/probe").symlink_to(base / "graph/probe")
    (out / "lists").mkdir()
    files = []
    rows = []
    with graph(out / "graph") as execute:
        for scope, docs, qs, sims in inputs(s, notes):
            fn = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            assert list(bank) == list(docs)
            obs = load(base / "observations" / fn)
            index = SimpleNamespace(
                bank=bank,
                idx={k: i for i, k in enumerate(bank)},
                terms={k: [keywords(r[2]) for r in v] for k, v in bank.items()},
                cues=load(base / "actions" / fn),
                idf=vocab(bank)[1],
            )
            old = load(space / "pack" / fn)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            saved = {}
            for n, (item, sim) in enumerate(zip(qs, sims, strict=True)):
                q = item["question"]
                name = f"{scope}-{n + 1}"
                kept, _, lists = extra.pop(name)
                assert sorted({r[0] for r in old[name]["prior"]["rows"]}) == kept
                keys = sorted(set(kept) | set(lists["blend"]), key=index.idx.get)
                asks, edges, single, lanes, whole, split = rank(
                    index, keys, obs, q, np.round(sim.astype(float), 6)
                )
                result = retrieve(
                    execute,
                    index,
                    obs,
                    edges,
                    q,
                    vec[len(bank) + n].tolist(),
                    lambda k, index=index, vec=vec: vec[index.idx[k]].tolist(),
                )
                choice = {"single": single[:8], "split": alternate(*lanes)[:8]}
                for m, key in [("flat", "flat"), ("Pair", "joint")]:
                    ends = [a for i in result[key] for a in edges[i]]
                    choice[m] = unique_turn(alternate(ends, alternate(*lanes)))[:8]
                saved[name] = {
                    "q": q,
                    "asks": asks,
                    "day": bool(DAY.search(q) and fragments(q)),
                    "choice": choice,
                    "lanes": [v[:8] for v in lanes],
                    "single": whole[:1024],
                    "split": split[:1024],
                    "links": edges,
                    "flat": result["flat"],
                    "Pair": result["joint"],
                }
                rows.append(
                    {
                        "name": name,
                        "parts": len(asks),
                        "day": int(saved[name]["day"]),
                        "pairs": len(edges),
                        "guided": int(bool(result["joint"])),
                        "different": int(result["joint"] != result["flat"]),
                        "different8": int(set(choice["flat"]) != set(choice["Pair"])),
                    }
                )
            path = out / "lists" / fn
            path.write_text(json.dumps(saved, separators=(",", ":")))
            files.append(path)
            print(scope, flush=True)
    assert not extra and len(files) == 100 and len(rows) == 2000
    save(out / "routes.csv", rows)
    save(
        out / "lists-seal.csv",
        [
            {"file": str(f.relative_to(out)), "sha256": sha(f)}
            for f in files + [out / "routes.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
