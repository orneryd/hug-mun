"""Use replies for navigation without treating generated text as user testimony."""

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from guided_events import PRIOR, STUDY
from identity_slots_dates import verify
from independent_search import lexical as bm25
from independent_search import terms
from measure import save, sha
from prewrite import encode, fill, retained
from reader import load
from source_inventory import adjacent, fuse, lexical, order, vocab
from span_read import get_graph, inputs
from timeline_axes import keywords
from window_pack import matrix

ARMS = ("continue", "joint", "paired")
READ = """MATCH (u:Report)-[:HAS_REPLY]->(a:Reply)
WHERE u.seq < a.seq AND a.seq <= $cut RETURN u.seq,a.seq"""


def link(exe, docs, log):
    edges = [{"u": i, "a": i + 1} for i, _, _, reply in docs.values() if reply]
    with DB(exe, log) as db:
        write_batches(
            db,
            """UNWIND $batch AS x CREATE
            (:Report {seq:x.u})-[:HAS_REPLY]->(:Reply {seq:x.a})""",
            edges,
        )
        last = max(i[0] + int(bool(i[3])) for i in docs.values())
        assert db.run(READ, {"cut": 0}) == []
        result = sorted(db.run(READ, {"cut": last}))
        assert result == [[r["u"], r["a"]] for r in edges]
    return {f"u{a}": f"a{b}" for a, b in result}


@lru_cache(maxsize=8192)
def sentences(reply):
    parts = []
    for m in re.finditer(r"[^\n.!?]+[.!?]*", reply):
        text = m[0].strip()
        if 25 <= len(text) <= 420:
            a = m.start() + len(m[0]) - len(m[0].lstrip())
            parts.append((a, a + len(text), keywords(text)))
    return parts


def excerpt(docs, visible, links, order, want):
    cost = 0
    rows = []
    for key in order:
        if key not in links or key not in visible:
            continue
        reply = docs[key][3]
        parts = sentences(reply)
        if not parts:
            continue
        a, b, _ = max(parts, key=lambda x: len(want & x[2]))
        price = len(f"[assistant {links[key]} replying to {key}] {reply[a:b]}\n")
        if price + cost <= 8000:
            rows.append([key, links[key], a, b])
            cost += price
    return rows, cost


def run(s, notes, base, prior, root):
    verify(notes, prior, "seal.csv", PRIOR)
    verify(notes, prior / "extra", "seal.csv", PRIOR + "/extra")
    verify(notes, root, "seal.csv", STUDY)
    out = root / "replies"
    folder = out / "pack"
    folder.mkdir(parents=True)
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    costs, files = [], []
    for scope, docs, blind, sims in inputs(s, notes):
        bank = get_graph(base, scope, docs, hashes[scope])
        keys = list(bank)
        links = link(root / "native/probe", docs, out / "graph.log")
        replies = bm25(
            [docs[k][3] if k in links else "" for k in keys],
            [terms(x["question"]) for x in blind],
        )
        with np.load(matrix(s, scope)) as data:
            v = data["a"][:-20]
            edges = np.einsum("ij,ij->i", v[:-1], v[1:])
        words, idf = vocab(bank)
        firsts = load(prior / "pack" / (scope + ".json"))
        baseline = load(prior / "extra/pack" / (scope + ".json"))
        cases = {}
        for i, (item, sim, r) in enumerate(zip(blind, sims, replies, strict=True), 1):
            name = f"{scope}-{i}"
            q = item["question"]
            scores = adjacent(
                fuse(np.round(sim, 6), lexical(q, words.values(), idf)), edges
            )
            rank = order(keys, item["ranks"], scores)
            first = firsts[name]["chain"]
            cost = len(encode(bank, first)[0])
            known = set(rank)
            assert known == {x[0] for x in first} and cost <= 16000
            joint = fuse(scores, r)
            cases[name] = {}
            for arm in ARMS:
                votes = scores if arm == "continue" else joint
                ordered = sorted(range(len(keys)), key=lambda j: -votes[j])
                pool = ([keys[j] for j in ordered if keys[j] not in known] + rank)[:192]
                budget = 8000 if arm == "paired" else 16000
                rows, paid = fill(bank, first, pool, keywords(q), idf, budget=budget)
                assert retained(first, rows)
                if arm == "continue":
                    assert rows == baseline[name][arm]
                text, view = encode(bank, rows)
                assert len(text) == cost + paid and paid <= budget
                extra, charge = [], 0
                if arm == "paired":
                    extra, charge = excerpt(
                        docs, view, links, [keys[j] for j in ordered], keywords(q)
                    )
                assert charge + paid <= 16000
                cases[name][arm] = [rows, extra]
                costs.append(
                    {
                        "name": name,
                        "method": arm,
                        "chars": len(text) + charge,
                        "users": len(view),
                        "replies": len(extra),
                        "edges": len(links),
                    }
                )
        dest = folder / (scope + ".json")
        dest.write_text(json.dumps(cases, separators=(",", ":")))
        files.append(dest)
        print(scope, flush=True)
        sentences.cache_clear()
    assert len(files) == 100 and len(costs) == 6000
    save(out / "routing.csv", costs)
    files.append(out / "routing.csv")
    save(
        out / "seal.csv",
        [{"file": str(p.relative_to(out)), "sha256": sha(p)} for p in files],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
