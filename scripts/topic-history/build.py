"""Assemble reader input before opening any reference or review."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from bridge import mass, retrieve
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from repeat import PREFIX, unpack
from shortlist import SEQUENCE
from source_inventory import arrangement, vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

from threads import History

ARMS = ("prose", "roles", "flat", "Pair")
CONTROLS = ("linked", "source", "prior", "direct")
GENERIC = keywords(
    "list only order chronological timeline different mention brought aspects throughout conversation conversations discuss discussions discussed items first focus develop shift progress chronology one two three four five six seven eight nine ten"
)


def build_index(bank, cues):
    h = History()
    for k, rows in bank.items():
        h.ingest(k, rows)
    terms, idf = vocab(bank)
    return SimpleNamespace(
        bank=bank,
        cues=cues,
        keys=list(bank),
        idx={k: i for i, k in enumerate(bank)},
        terms=terms,
        idf=idf,
        h=h,
        parts={k: [keywords(r[2]) for r in rows] for k, rows in bank.items()},
    )


def find(index, query, sim):
    h = index.h
    want = keywords(query) - GENERIC
    scores = defaultdict(float)
    for keys in (
        sorted(index.keys, key=lambda k: -sim[index.idx[k]]),
        sorted(
            (k for k in index.keys if want & index.terms[k]),
            key=lambda k: (
                -mass(want & index.terms[k], index.idf)
                / math.sqrt(12 + len(index.terms[k]))
            ),
        ),
    ):
        for i, k in enumerate(keys):
            scores[k] += 30 / (30 + i)
    best = sorted(index.keys, key=lambda k: -scores[k])[:256]
    paths = {}
    for k in best:
        for a, b, pair, rel in h.links[k]:
            if any(len(index.bank[u][j][2]) > 480 for u, j in (a, b)):
                continue
            value = (
                (scores[k] + scores[b[0]])
                * (1 + len(want.intersection(pair)))
                * (0.5 + mass(pair, index.idf))
                * (1 if rel == "first" else 0.8)
            )
            route = k, b[0]
            if route not in paths or paths[route][0] < value:
                paths[route] = (value, (a, b), rel)
    edges = sorted(paths.values(), key=lambda p: -p[0])[:24]
    return scores, want, best, edges


def order(index, focus, best, weight, role):
    offers = {}
    for k in best:
        for j, words in enumerate(index.parts[k]):
            text = index.bank[k][j][2]
            if not text:
                continue
            label = index.h.roles[k][j]
            boost = (
                1
                + min(2, mass(focus & words, index.idf) / math.sqrt(8 + len(words)))
                + 0.5 / (1 + j)
            )
            if label == "code":
                boost *= 0.06
            if role:
                boost *= {
                    "new": 1.3,
                    "followup": 1.1,
                    "relay": 0.4,
                    "recap": 0.55,
                    "unbound": 0.7,
                }.get(label, 1)
            offers[k, j] = weight[k] * boost / math.sqrt(1 + len(text) / 200)
    return offers


def layout(bank, offers, edges, ordering, cap=32000):
    values = offers.copy()
    # Offer the introduction as well as its later witness, even when the
    # original mention was outside the first-stage pool.
    for i, num in enumerate(ordering):
        _, (later, earlier), _ = edges[num]
        boost = 2 / (1 + i / 4)
        for addr in (later, earlier):
            values[addr] = max(values.get(addr, 0), offers[later] + boost)
    rows = []
    known = set()
    cost = len(PREFIX)
    chosen = set()
    for k, j in sorted(values, key=lambda a: -values[a]):
        text = bank[k][j][2]
        fee = 1 + (5 if text in known and len(text) > 5 else len(text))
        if cost + fee > cap:
            continue
        rows.append([k, j, 0, len(text)])
        known.add(text)
        chosen.add((k, j))
        cost += fee
        if cost + 2 > cap:
            break
    page = {"rows": arrangement(rows), "mode": "repeat", "new": []}
    assert rows and unpack(bank, page)[0] == cost <= cap
    return page, {
        "chars": cost,
        "reports": len({r[0] for r in rows}),
        "intact": sum(a in chosen and b in chosen for _, (a, b), _ in edges),
        "expanded": sum(a not in offers for a in chosen),
    }


def run(s, notes, base, out):
    verify(notes, base, "seal.csv", "chain-gaps")
    verify(notes, base, "index.csv", "action-index")
    verify(notes, base, "inventory.csv", "measure-paths")
    graphs, _ = checks(notes)
    for file in ("observations", "inventory.csv"):
        (out / file).symlink_to(base / file)
    (out / "pack").mkdir()
    (out / "graph").mkdir()
    (out / "graph/probe").symlink_to(base / "graph/probe")
    files = []
    stats = []
    totals = Counter()
    with graph(out / "graph") as execute:
        for scope, docs, qs, sims in inputs(s, notes):
            filename = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            index = build_index(bank, load(base / "actions" / filename))
            assert list(docs) == index.keys and len(index.h.roles) == len(bank)
            totals.update(index.h.counts)
            before = load(base / "pack" / filename)
            obs = load(base / "observations" / filename)
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            pages = {}
            for n, (item, sim) in enumerate(zip(qs, sims, strict=True)):
                name = f"{scope}-{n + 1}"
                q = item["question"]
                pages[name] = {m: before[name][m] for m in CONTROLS}
                route = bool(SEQUENCE.search(q))
                edges = []
                ranked = {"joint": [], "flat": []}
                if route:
                    scores, want, best, edges = find(
                        index, q, np.round(sim.astype(float), 6)
                    )
                    ranked = retrieve(
                        execute,
                        index,
                        obs,
                        [pair for _, pair, _ in edges],
                        q,
                        vec[len(bank) + n].tolist(),
                        lambda k, index=index, vec=vec: vec[index.idx[k]].tolist(),
                    )
                    offers = {
                        r: order(index, want, best, scores, r) for r in (False, True)
                    }
                row = {
                    "name": name,
                    "routed": int(route),
                    "pairs": len(edges),
                    "first": sum(m == "first" for _, _, m in edges),
                    "guided": int(bool(ranked["joint"])),
                    "different": int(ranked["joint"] != ranked["flat"]),
                }
                for m in ARMS:
                    if route:
                        ranking = (
                            ranked[{"Pair": "joint", "flat": "flat"}[m]]
                            if m in ("Pair", "flat")
                            else []
                        )
                        page, cost = layout(bank, offers[m != "prose"], edges, ranking)
                    else:
                        page = before[name]["prior"]
                        cost = {
                            "chars": unpack(bank, page)[0],
                            "reports": len({r[0] for r in page["rows"]}),
                            "intact": 0,
                            "expanded": 0,
                        }
                    pages[name][m] = page
                    row.update({m + "_" + k: v for k, v in cost.items()})
                stats.append(row)
            path = out / "pack" / filename
            path.write_text(json.dumps(pages, separators=(",", ":")))
            files.append(path)
            print(scope, flush=True)
    assert len(files) == 100 and len(stats) == 2000
    save(out / "paths.csv", stats)
    save(out / "roles.csv", [dict(sorted(totals.items()))])
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv", out / "roles.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
