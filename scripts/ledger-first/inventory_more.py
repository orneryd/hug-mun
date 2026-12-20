"""Retain message coverage while sharing space among all candidate statements."""

import json
import math
import sys
from pathlib import Path

import numpy as np

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from operation_router import fragment
from operation_router_dense import short
from reader import load
from repeated_pack import assemble, offers
from selective_open import STUDY as PACKETS
from selective_open import render
from selective_open_graph import unpack_packet
from source_inventory import (
    STUDY,
    adjacent,
    arrangement,
    check,
    fuse,
    order,
    overlap,
    ranks,
    split_terms,
    strongest,
    vocab,
)
from span_read import LIMIT, get_graph, inputs
from timeline_axes import STUDY as AXES
from window_pack import matrix

NEW = ("expanded", "peak")
MORE = ("combined", "draft_multi", "chain_multi")


def compete(bank, first, rest, target, limit=LIMIT):
    rows = []
    left = limit
    offers = []
    for i, (score, p, j, k, n) in enumerate(first):
        a, b = fragment(bank[k][j][2], 16, target)
        if a == b:
            a, b = 0, min(n, 16)
        left -= b - a + len(short(i)) + 2
        rows.append((k, j, a, b))
        cost = n - b + a
        if cost:
            offers.append((score / math.sqrt(cost), p, j, k, n, i))
    if left < 0:
        raise ValueError("cannot fit reserved excerpts")
    for score, p, j, k, n in rest:
        offers.append(
            (score / math.sqrt(n + 2 + len(short(len(first)))), p, j, k, n, None)
        )
    for _, _, j, k, n, i in sorted(offers):
        if i is None:
            cost = n + len(short(len(rows))) + 2
        else:
            cost = n - rows[i][3] + rows[i][2]
        if cost <= left:
            left -= cost
            if i is None:
                rows.append((k, j, 0, n))
            else:
                rows[i] = (k, j, 0, n)
    rows = arrangement(rows)
    assert render(bank, rows, set())[0] == limit - left
    return rows


def fiction(notes, base, out):
    bank = {"u" + t: r for t, r in load(base / "graph/fiction.json")[1].items()}
    records = csv_rows(notes / "temporal-agreement/reports.csv")
    summary = []
    for stage in ("arrival", "final"):
        for r in records:
            keys = [
                k
                for k, v in zip(bank, records, strict=True)
                if stage == "final" or int(v["received"]) <= int(r["received"])
            ]
            rows = compete(bank, *offers(bank, keys, [r["text"]]))
            size, view = render(bank, rows, set())
            assert view == {k: [tuple(x[:3]) for x in bank[k]] for k in keys}
            summary.append(
                {
                    "stage": stage,
                    "report": r["id"],
                    "messages": len(keys),
                    "spans": len(rows),
                    "size": size,
                }
            )
    save(out / "intact.csv", summary)


def build(s, notes, base, packets, axes, out):
    verify(notes, out, "seal.csv", STUDY)
    verify(notes, packets, "seal.csv", PACKETS)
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
    (out / "peak").mkdir()
    extra_files = []
    folder = out / "more"
    folder.mkdir(exist_ok=True)
    files = []
    for scope, docs, blind, sims in inputs(s, notes):
        bank = get_graph(base, scope, docs, hashes[scope])
        terms, idf = vocab(bank)
        sentences = split_terms(bank)
        extra = {}
        with np.load(matrix(s, scope)) as data:
            v = data["a"][:-20]
            edge = np.einsum("ij,ij->i", v[:-1], v[1:])
        old = load(packets / "packets" / (scope + ".json"))
        locked = load(out / "pack" / (scope + ".json"))
        result = {}
        for i, (item, sim) in enumerate(zip(blind, sims, strict=True), 1):
            name = f"{scope}-{i}"
            q = item["question"]
            _, chosen = unpack_packet(bank, old[name + "_192"], "uncertain")
            _, chain = ranks(bank, terms, idf, edge, sim, item)
            draft = cases.get(name, {}).get("lines", [])
            a = offers(bank, list(chosen), [q, *draft])
            b = offers(bank, chain, [q, *draft])

            def prior(inputs, bank=bank):
                return arrangement(assemble(bank, *inputs, "value")[0])

            assert prior(a) == [tuple(x) for x in locked[name]["draft"]]
            assert prior(offers(bank, chain, [q])) == [
                tuple(x) for x in locked[name]["chain"]
            ]
            plans = {
                "combined": prior(b),
                "draft_multi": compete(bank, *a),
                "chain_multi": compete(bank, *b),
            }
            for m, rows in plans.items():
                assert {k for k, *_ in rows} == set(
                    chosen if m == "draft_multi" else chain
                )
                check(bank, rows)
            result[name] = plans
            extra[name] = {}
            want = b[2]
            for mode, scores in zip(
                NEW,
                (overlap(want, terms.values(), idf), strongest(want, sentences, idf)),
                strict=True,
            ):
                keys = order(
                    list(bank),
                    item["ranks"],
                    adjacent(fuse(np.round(sim, 6), scores), edge),
                )
                rows = prior(offers(bank, keys, [q, *draft]))
                assert {r[0] for r in rows} == set(keys)
                check(bank, rows)
                extra[name][mode] = rows
        f = out / "peak" / (scope + ".json")
        f.write_text(json.dumps(extra, separators=(",", ":")))
        extra_files.append(f)
        path = folder / (scope + ".json")
        path.write_text(json.dumps(result, separators=(",", ":")))
        files.append(path)
        print(scope, flush=True)
    assert len(files) == 100
    save(
        out / "peak-lock.csv",
        [{"file": str(p.relative_to(out)), "sha256": sha(p)} for p in extra_files],
    )
    fiction(notes, base, out)
    save(
        out / "more-lock.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in [*files, out / "intact.csv"]
        ],
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
