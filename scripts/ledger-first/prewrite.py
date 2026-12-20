"""Two pages of chronological evidence from the question and report graph alone."""

import json
import math
import sys
from collections import defaultdict
from itertools import zip_longest
from pathlib import Path

import numpy as np
from bridge_reader import sample
from clauses import csv_rows
from layout_reader import SEED, SPLITS, body
from measure import save, sha
from operation_router_dense import short
from prewrite_graph import project
from reader import digest, original
from repeated_pack import trial
from source_inventory import adjacent, arrangement, check, fuse, lexical, order, vocab
from span_read import get_graph, inputs
from timeline_axes import keywords
from window_pack import matrix

STUDY = "temporal-prewrite"
ARMS = ("chain", "rank", "opening")


def cohort(notes):
    pool = sample(notes)
    selected = []
    for split in SPLITS:
        part = [n for n in pool if n.startswith(split + "-")]
        selected.extend(sorted(part, key=lambda n: digest([SEED, n, "prewrite"]))[:3])
    assert len({x.rsplit("-", 1)[0] for x in selected}) == 12
    return set(selected)


def route(rank, opens):
    heads = list(dict.fromkeys(opens[k] for k in rank))
    return list(dict.fromkeys(heads + rank))[:192]


def fill(bank, first, rank, want, idf, *, priority=None, budget=16000, finish=()):
    """Visit one whole span per report per round. Completion pays only new text."""
    if len(rank) > 192 or len(rank) != len(set(rank)):
        raise ValueError("invalid report list")
    cuts = {(k, j): (a, b) for k, j, a, b in first}
    assert len(cuts) == len(first)
    queues = []
    for k in rank:
        candidates = []
        weights = priority(bank[k], want, idf) if priority else None
        for j, (_, _, raw, *_) in enumerate(bank[k]):
            n = len(raw)
            a, b = cuts.get((k, j), (0, 0))
            if b - a == n:
                continue
            if weights is None:
                words = keywords(raw)
                score = sum(idf[w] for w in sorted(words & want)) / math.sqrt(
                    8 + len(words)
                )
            else:
                score = weights[j]
            candidates.append(((k, j) not in finish, -score, j, n))
        queues.append([(k, j, n) for _, _, j, n in sorted(candidates)])
    if not 0 <= budget <= 16000:
        raise ValueError("invalid second page budget")
    left = budget
    for group in zip_longest(*queues):
        for x in group:
            if x is None:
                continue
            k, j, n = x
            if (k, j) in cuts:
                a, b = cuts[k, j]
                price = n - (b - a)
            else:
                price = n + len(short(len(cuts))) + 2
            if 0 < price <= left:
                cuts[k, j] = (0, n)
                left -= price
        if not left:
            break
    return arrangement([[k, j, a, b] for (k, j), (a, b) in cuts.items()]), budget - left


def encode(bank, rows):
    lines = []
    view = defaultdict(list)
    seen = set()
    for i, (k, j, a, b) in enumerate(rows):
        lo, hi, raw, *_ = bank[k][j]
        assert 0 <= a < b <= hi - lo == len(raw) and (k, j) not in seen
        seen.add((k, j))
        piece = raw[a:b]
        assert "␊" not in piece and "␍" not in piece
        lines.append(
            short(i) + " " + piece.replace("\n", "␊").replace("\r", "␍") + "\n"
        )
        view[k].append((lo + a, lo + b, piece))
    assert rows == arrangement(rows)
    text = "".join(lines)
    assert len(text) <= 32000
    return text, dict(view)


def retained(first, rows):
    lookup = {(k, j): (a, b) for k, j, a, b in rows}
    return len(lookup) == len(rows) and all(
        (k, j) in lookup and lookup[k, j][0] <= a < b <= lookup[k, j][1]
        for k, j, a, b in first
    )


def build(s, notes, base, out):
    folder = out / "pack"
    folder.mkdir()
    samples = cohort(notes)
    graph_hash = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    stats = []
    files = []
    prompts = []
    with (
        (out / "windows.jsonl").open("w") as trace,
        (out / "pages.jsonl").open("w") as checks,
    ):
        for scope, docs, blind, sims in inputs(s, notes):
            bank = get_graph(base, scope, docs, graph_hash[scope])
            keys = list(bank)
            clock = [int(k[1:]) for k in keys]
            with np.load(matrix(s, scope)) as data:
                v = data["a"][:-20]
                edges = np.einsum("ij,ij->i", v[:-1], v[1:])
            opens = project(
                base / "probe", out / "episodes.log", clock, edges, max(clock), trace
            )
            assert list(opens) == keys
            terms, idf = vocab(bank)
            cases = {}
            for i, (item, sim) in enumerate(zip(blind, sims, strict=True), 1):
                name = f"{scope}-{i}"
                q = item["question"]
                scores = adjacent(
                    fuse(np.round(sim, 6), lexical(q, terms.values(), idf)), edges
                )
                rank = order(keys, item["ranks"], scores)
                first = arrangement(trial(bank, rank, [q], ("value",))["value"][0])
                cost, _ = check(bank, first)
                result = {"chain": first}
                row = {
                    "name": name,
                    "chars": cost,
                    "reports": len(rank),
                    "episodes": len(set(opens.values())),
                }
                for arm, pool in (("rank", rank), ("opening", route(rank, opens))):
                    rows, paid = fill(bank, first, pool, keywords(q), idf)
                    assert retained(first, rows)
                    text, view = encode(bank, rows)
                    assert len(text) == cost + paid and set(view) <= set(rank + pool)
                    row[arm + "_extra"] = paid
                    row[arm + "_new"] = len(set(view) - set(rank))
                    result[arm] = rows
                    if name in samples:
                        req = body(original(), {"evidence": text, "question": q})
                        h = digest(req)
                        (folder / (h + ".json")).write_text(json.dumps(req))
                        prompts.append({"name": name, "arm": arm, "request": h})

                def addresses(table):
                    return [[int(k[1:]), j, a, b] for k, j, a, b in table]

                print(
                    json.dumps(
                        [
                            [cost, row["rank_extra"], row["opening_extra"]],
                            [addresses(result[x]) for x in ARMS],
                        ],
                        separators=(",", ":"),
                    ),
                    file=checks,
                )
                cases[name] = result
                stats.append(row)
            dest = folder / (scope + ".json")
            dest.write_text(json.dumps(cases, separators=(",", ":")))
            files.append(dest)
            print(scope, flush=True)
    assert len(files) == 100 and len(stats) == 2000 and len(prompts) == 24
    save(out / "routing.csv", stats)
    save(
        out / "reader.csv", sorted(prompts, key=lambda x: digest([x["name"], x["arm"]]))
    )
    files.extend(
        out / f for f in ("routing.csv", "reader.csv", "windows.jsonl", "pages.jsonl")
    )
    files.extend(
        folder / (h + ".json") for h in sorted({r["request"] for r in prompts})
    )
    save(
        out / "seal.csv",
        [{"file": str(f.relative_to(out)), "sha256": sha(f)} for f in files],
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
