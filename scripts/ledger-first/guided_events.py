"""Retain original observations and rerank page-two assertions within each report."""

import json
import sys
from functools import partial
from pathlib import Path

import numpy as np

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from prewrite import STUDY as PRIOR
from prewrite import encode, fill, retained, route
from prewrite_graph import project
from reader import load
from source_inventory import adjacent, fuse, lexical, order, overlap, vocab
from span_read import get_graph, inputs
from timeline_axes import keywords
from window_pack import matrix

STUDY = "temporal-guided-events"
ARMS = ("opening", "observed", "neighbor")


def weights(spans, want, idf, *, neighbor):
    """Use local context only when the report has an actual query-term anchor."""
    scores = overlap(want, [keywords(row[2]) for row in spans], idf)
    if not scores:
        return []
    peak = max(range(len(scores)), key=scores.__getitem__)
    high = scores[peak]
    result = []
    for j, (_, _, _, role, blocked, _) in enumerate(spans):
        value = scores[j]
        if role == "O" and not blocked:
            value += high / 2
        if neighbor and abs(j - peak) == 1:
            value += high / 2
        result.append(value)
    return result


def build(s, notes, base, previous, out):
    verify(notes, previous, "seal.csv", PRIOR)
    folder = out / "pack"
    folder.mkdir(exist_ok=True)
    assert not any(folder.iterdir())
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    files = []
    costs = []
    with (out / "windows.jsonl").open("w") as trace:
        for scope, docs, blind, sims in inputs(s, notes):
            bank = get_graph(base, scope, docs, hashes[scope])
            keys = list(bank)
            clock = [int(k[1:]) for k in keys]
            with np.load(matrix(s, scope)) as data:
                v = data["a"][:-20]
                edges = np.einsum("ij,ij->i", v[:-1], v[1:])
            opens = project(
                out / "native/probe",
                out / "episodes.log",
                clock,
                edges,
                max(clock),
                trace,
            )
            assert list(opens) == keys
            terms, idf = vocab(bank)
            old = load(previous / "pack" / (scope + ".json"))
            cases = {}
            for i, (item, sim) in enumerate(zip(blind, sims, strict=True), 1):
                name = f"{scope}-{i}"
                q = item["question"]
                scores = adjacent(
                    fuse(np.round(sim, 6), lexical(q, terms.values(), idf)), edges
                )
                rank = order(keys, item["ranks"], scores)
                pool = route(rank, opens)
                first = old[name]["chain"]
                used = len(encode(bank, first)[0])
                assert used <= 16000
                options = {}
                for arm in ARMS:
                    priority = (
                        None
                        if arm == "opening"
                        else partial(weights, neighbor=arm == "neighbor")
                    )
                    rows, paid = fill(
                        bank, first, pool, keywords(q), idf, priority=priority
                    )
                    if arm == "opening":
                        assert rows == old[name][arm]
                    assert retained(first, rows) and 0 <= paid <= 16000
                    text, view = encode(bank, rows)
                    assert len(text) == used + paid and set(view) <= set(rank + pool)
                    options[arm] = rows
                    costs.append(
                        {
                            "name": name,
                            "method": arm,
                            "chars": len(text),
                            "reports": len(view),
                        }
                    )
                cases[name] = options
            dest = folder / (scope + ".json")
            dest.write_text(json.dumps(cases, separators=(",", ":")))
            files.append(dest)
            print(scope, flush=True)
    assert len(files) == 100 and len(costs) == 2000 * len(ARMS)
    assert sha(out / "windows.jsonl") == sha(previous / "windows.jsonl")
    save(out / "routing.csv", costs)
    files.extend([out / "windows.jsonl", out / "routing.csv"])
    save(
        out / "seal.csv",
        [{"file": str(p.relative_to(out)), "sha256": sha(p)} for p in files],
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
