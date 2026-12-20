"""Test time-band coverage and equal shares of the source budget independently."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from action_dials import AXES, STUDY, actions, search, select
from action_score import report_ranks
from clauses import csv_rows
from identity_slots_dates import verify
from inventory_reports import build as reports
from measure import save, sha
from operation_router import fragment
from operation_router_dense import short
from reader import load
from repeated_pack import assemble, offers
from source_inventory import arrangement, check, vocab
from span_read import LIMIT, get_graph, inputs
from window_pack import matrix

METHODS = ("linked", "spread", "even", "both")


def distribute(queues, keys):
    zone = {k: i * 12 // len(keys) for i, k in enumerate(keys)}

    def reorder(q):
        used = Counter()

        def layer(k):
            z = zone[k]
            used[z] += 1
            return used[z]

        return sorted(q, key=layer)

    return [reorder(q) for q in queues]


def share(bank, first, rest, want, limit=LIMIT):
    remaining = limit - sum(2 + len(short(i)) for i in range(len(first)))
    if remaining < len(first):
        raise ValueError("message handles exceed budget")
    rows = []
    for i, (_, _, j, k, n) in enumerate(sorted(first, key=lambda row: row[4])):
        allowance = remaining // (len(first) - i)
        a, b = fragment(bank[k][j][2], allowance, want)
        if a == b:
            a, b = 0, min(allowance, n)
        rows.append((k, j, a, b))
        remaining -= b - a
    for _, _, j, k, n in rest:
        cost = n + 2 + len(short(len(rows)))
        if cost <= remaining:
            rows.append((k, j, 0, n))
            remaining -= cost
    rows = arrangement(rows)
    assert check(bank, rows)[0] == limit - remaining
    return rows


def build(s, notes, base, axes, windows, root):
    verify(notes, root, "seal.csv", STUDY)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    cases = load(axes / "cases.json")
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    out = root / "bands"
    folder = out / "pack"
    folder.mkdir(parents=True)
    files = []
    with (
        (root / "rotation.jsonl").open() as previous,
        (out / "rotation.jsonl").open("w") as log,
    ):
        for scope, docs, blind, _ in inputs(s, notes):
            old = load(root / "pack" / (scope + ".json"))
            bank = get_graph(base, scope, docs, hashes[scope])
            terms, idf = vocab(bank)
            with np.load(matrix(s, scope)) as data:
                v = data["a"][:-20]
                edges = np.einsum("ij,ij->i", v[:-1], v[1:])
            result = {}
            for i, item in enumerate(blind, 1):
                name = f"{scope}-{i}"
                q = item["question"]
                lines = cases.get(name, {}).get("lines", [])
                parts = actions(q, lines)
                next(previous)
                seed, _, before = json.loads(next(previous))
                keys = [f"u{t}" for t in seed]
                queues = search(parts, terms, idf, edges)[1] if len(parts) > 1 else []
                plans = {"linked": old[name]["linked"]}
                for name1, name2, qs in (
                    ("linked", "even", queues),
                    ("spread", "both", distribute(queues, terms)),
                ):
                    chosen, stream = select(keys, qs)
                    ids = [int(k[1:]) for k in chosen]
                    print(
                        json.dumps(
                            [seed, [int(k[1:]) for k in stream], ids],
                            separators=(",", ":"),
                        ),
                        file=log,
                    )
                    options = offers(bank, chosen, [q, *lines])
                    original = arrangement(assemble(bank, *options, "value")[0])
                    if name1 == "linked":
                        assert ids == before and original == [
                            tuple(r) for r in plans["linked"]
                        ]
                    else:
                        plans[name1] = original
                    plans[name2] = share(bank, *options)
                result[name] = plans
            f = folder / (scope + ".json")
            f.write_text(json.dumps(result, separators=(",", ":")))
            files.append(f)
            print(scope, flush=True)
        assert next(previous, None) is None and len(files) == 100
    files.append(out / "rotation.jsonl")
    save(
        out / "seal.csv",
        [{"file": str(f.relative_to(out)), "sha256": sha(f)} for f in files],
    )

    def rank(target, terms, idf, edges):
        return report_ranks(target, terms, idf, edges, distribute)

    reports(notes, base, windows, out, rank=rank)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
