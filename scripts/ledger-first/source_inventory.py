"""Question-first retrieval from a checked NornicDB report chain. No grading inputs."""

import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from clauses import csv_rows
from identity_slots_dates import verify
from layout_reader import STUDY as PRIOR
from layout_reader import body, text
from measure import save, sha
from reader import digest, load, original
from repeated_pack import trial
from repeated_search import STUDY as LAYOUTS
from selective_open import STUDY as PACKETS
from selective_open import render
from selective_open_graph import unpack_packet
from span_read import get_graph, inputs
from timeline_axes import keywords
from window_pack import matrix

STUDY = "temporal-source-inventory"
ARMS = ("draft", "question", "hybrid", "chain", "vocabulary")


def adjacent(scores, edge):
    if len(edge) != max(len(scores) - 1, 0):
        raise ValueError("broken chain")
    out = list(scores)
    for i, similarity in enumerate(edge):
        if similarity >= 0.55:
            for a, b in ((i, i + 1), (i + 1, i)):
                out[a] = max(out[a], scores[a] + 0.5 * scores[b])
    return out


def lexical(q, terms, idf):
    return overlap(keywords(q), terms, idf)


def overlap(want, terms, idf):
    return [
        sum(idf[w] for w in sorted(want & ws)) / math.sqrt(8 + len(ws)) for ws in terms
    ]


def strongest(want, statements, idf):
    return [max(overlap(want, rows, idf), default=0.0) for rows in statements]


def split_terms(bank):
    return [[keywords(row[2]) for row in rows] for rows in bank.values()]


def fuse(dense, lex):
    assert len(dense) == len(lex)
    scores = [0.0] * len(lex)
    for values, positive in ((dense, False), (lex, True)):
        for rank, i in enumerate(sorted(range(len(lex)), key=lambda i: -values[i]), 1):
            if not positive or values[i] > 0:
                scores[i] += 1 / (60 + rank)
    return scores


def order(keys, seed, scores):
    assert len(set(seed)) == len(seed) <= 24 and set(seed) <= set(keys)
    ranked = sorted(range(len(keys)), key=lambda i: -scores[i])
    return list(dict.fromkeys(seed + [keys[i] for i in ranked]))[:192]


def vocab(bank):
    terms = {
        k: set().union(*(keywords(row[2]) for row in spans))
        for k, spans in bank.items()
    }
    freq = Counter(w for ws in terms.values() for w in ws)
    return terms, {w: math.log((len(bank) + 1) / (f + 0.5)) for w, f in freq.items()}


def ranks(bank, terms, idf, edge, sims, item):
    q = item["question"]
    scores = fuse(np.round(sims, 6), lexical(q, terms.values(), idf))
    return (
        order(list(bank), item["ranks"], scores),
        order(list(bank), item["ranks"], adjacent(scores, edge)),
    )


def plans(bank, previous, chosen, terms, idf, edge, sims, item):
    q = item["question"]
    ranked, chain = ranks(bank, terms, idf, edge, sims, item)
    freq = Counter(w for k in chain[:24] for w in terms[k])
    extra = sorted(
        (w for w, n in freq.items() if n >= 2 and w not in keywords(q)),
        key=lambda w: (-freq[w] * idf[w], w),
    )[:32]

    def allocate(keys, query):
        return trial(bank, keys, query, ("value",))["value"][0]

    return {
        "draft": previous,
        "question": allocate(chosen, [q]),
        "hybrid": allocate(ranked, [q]),
        "chain": allocate(chain, [q]),
        "vocabulary": allocate(chain, [q, " ".join(extra)]),
    }


def arrangement(rows):
    return sorted(rows, key=lambda r: (int(r[0][1:]), r[1], r[2]))


def check(bank, rows):
    cost, mat = render(bank, rows, set())
    assert len(mat) <= 192 and rows == arrangement(rows)
    checks = []
    for k, parts in mat.items():
        previous = 0
        for lo, hi, raw in parts:
            assert lo >= previous and hi - lo == len(raw) > 0
            checks.append([int(k[1:]), lo, hi])
            previous = hi
    assert len(checks) == len(rows)
    return cost, checks


def build(s, notes, base, packets, layouts, out):
    folder = out / "pack"
    folder.mkdir(exist_ok=True)
    verify(notes, packets, "seal.csv", PACKETS)
    verify(notes, layouts / "alternative", "packet-seal.csv", LAYOUTS + "/alternative")
    prior = [r for r in csv_rows(notes / PRIOR / "inputs.csv") if r["phase"] == "pilot"]
    selected = {r["name"] for r in prior if r["name"].endswith(("-5", "-6"))}
    assert len(selected) == 4
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    system = original()
    prompts = {}
    costs = []
    files = []
    for scope, docs, blind, sims in inputs(s, notes):
        bank = get_graph(base, scope, docs, hashes[scope])
        assert list(bank) == sorted(bank, key=lambda k: int(k[1:]))
        with np.load(matrix(s, scope)) as data:
            v = data["a"][:-20]
            edges = np.einsum("ij,ij->i", v[:-1], v[1:])
        terms, idf = vocab(bank)
        prev = load(layouts / "alternative/layouts" / (scope + ".json"))
        old = load(packets / "packets" / (scope + ".json"))
        result = {}
        for i, (item, similarity) in enumerate(zip(blind, sims, strict=True), 1):
            name = f"{scope}-{i}"
            key = name + "_192"
            _, material = unpack_packet(bank, old[key], "uncertain")
            raw = plans(
                bank,
                prev[key]["value"],
                list(material),
                terms,
                idf,
                edges,
                similarity,
                item,
            )
            result[name] = {}
            for m in ARMS:
                rows = arrangement(raw[m])
                cost, checks = check(bank, rows)
                assert len(set(map(tuple, checks))) == len(rows)
                result[name][m] = rows
                costs.append(
                    {
                        "name": name,
                        "method": m,
                        "chars": cost,
                        "turns": len({x[0] for x in rows}),
                        "spans": len(rows),
                    }
                )
            if name in selected:
                variants = {
                    "old": raw["draft"],
                    "draft": result[name]["draft"],
                    "chain": result[name]["chain"],
                }
                for m, rows in variants.items():
                    prompts[name, m] = body(
                        system,
                        {"evidence": text(bank, rows), "question": item["question"]},
                    )
                for r in prior:
                    if r["name"] == name:
                        wide = name + "_384"
                        if r["arm"] == "value":
                            e = text(bank, prev[wide]["value"])
                        else:
                            from selective_open import lines

                            e = text(
                                bank,
                                lines(old[wide]["ptr"]),
                                old[wide]["open"]["uncertain"],
                            )
                        assert (
                            digest(
                                body(
                                    system,
                                    {"evidence": e, "question": item["question"]},
                                )
                            )
                            == r["request"]
                        )
        f = folder / (scope + ".json")
        f.write_text(json.dumps(result, separators=(",", ":")))
        files.append(f)
        print(scope, flush=True)
    assert len(files) == 100 and len(costs) == 10000 and len(prompts) == 12
    requests = []
    for (name, m), req in sorted(prompts.items(), key=lambda x: digest(x[0])):
        h = digest(req)
        (folder / (h + ".json")).write_text(json.dumps(req))
        requests.append({"name": name, "arm": m, "request": h})
    save(out / "reader.csv", requests)
    save(out / "costs.csv", costs)
    files.extend([out / "reader.csv", out / "costs.csv"])
    save(
        out / "seal.csv",
        [{"file": str(f.relative_to(out)), "sha256": sha(f)} for f in files],
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
