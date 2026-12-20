"""Explore branch coverage while preserving the first evidence page exactly."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from prewrite import STUDY, encode, fill, retained
from reader import load
from source_inventory import adjacent, check, fuse, lexical, order, vocab
from span_read import get_graph, inputs
from timeline_axes import keywords
from window_pack import matrix

METHODS = ("continue", "episodes", "mixed")


def menus(rank, tail, opens):
    if set(rank) & set(tail) or set(rank + tail) != set(opens):
        raise ValueError("incomplete ranking")
    groups = defaultdict(list)
    known = set(rank)
    for k, head in opens.items():
        if k not in known:
            groups[head].append(k)
    unseen = [x for a in dict.fromkeys(opens[k] for k in rank) for x in groups[a]]
    return [
        list(dict.fromkeys(xs + tail + rank))[:192]
        for xs in ([], unseen, rank[:96] + unseen)
    ]


def build(s, notes, base, out, packing=False):
    from prewrite_pack import dual, police

    verify(notes, out, "seal.csv", STUDY)
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    lab = out / ("packing" if packing else "extra")
    if packing:
        verify(notes, out / "extra", "seal.csv", STUDY + "/extra")
    folder = lab / "pack"
    folder.mkdir(parents=True)
    logs = []
    files = []
    with (out / "windows.jsonl").open() as stream:
        for scope, docs, blind, sims in inputs(s, notes):
            bank = get_graph(base, scope, docs, hashes[scope])
            keys = list(bank)
            _, windows = json.loads(next(stream))
            opens = {f"u{t}": f"u{a}" for t, a, _ in windows}
            assert list(opens) == keys
            with np.load(matrix(s, scope)) as data:
                v = data["a"][:-20]
                edges = np.einsum("ij,ij->i", v[:-1], v[1:])
            terms, idf = vocab(bank)
            original = load(out / "pack" / (scope + ".json"))
            cases = {}
            if packing:
                other = load(out / "extra/pack" / (scope + ".json"))
            for i, (item, sim) in enumerate(zip(blind, sims, strict=True), 1):
                name = f"{scope}-{i}"
                q = item["question"]
                scores = adjacent(
                    fuse(np.round(sim, 6), lexical(q, terms.values(), idf)), edges
                )
                rank = order(keys, item["ranks"], scores)
                known = set(rank)
                tail = [
                    keys[j]
                    for j in sorted(range(len(keys)), key=lambda j: -scores[j])
                    if keys[j] not in known
                ]
                first = original[name]["chain"]
                assert known == {r[0] for r in first}
                cost, _ = check(bank, first)
                result = {"opening": original[name]["opening"]}
                log = {"name": name}
                if packing:
                    result["continue"] = other[name]["continue"]
                    candidates = rank + tail[:192]
                    for key in ("contiguous", "alternating"):
                        layout, x, y = dual(bank, candidates, q, key == "alternating")
                        result[key] = layout
                        log[key + "_first"] = x
                        log[key + "_second"] = y
                else:
                    for arm, pool in zip(
                        METHODS, menus(rank, tail, opens), strict=True
                    ):
                        rows, paid = fill(bank, first, pool, keywords(q), idf)
                        assert retained(first, rows)
                        text, view = encode(bank, rows)
                        assert len(text) == cost + paid and set(view) <= known | set(
                            pool
                        )
                        log[arm + "_extra"] = paid
                        log[arm + "_new"] = len(set(view) - known)
                        result[arm] = rows
                logs.append(log)
                cases[name] = result
            f = folder / (scope + ".json")
            f.write_text(json.dumps(cases, separators=(",", ":")))
            files.append(f)
            print(scope, flush=True)
        assert next(stream, None) is None and len(logs) == 2000
    if packing:
        police(notes, out)
    save(lab / "routing.csv", logs)
    files.append(lab / "routing.csv")
    save(
        lab / "seal.csv",
        [{"file": str(f.relative_to(lab)), "sha256": sha(f)} for f in files],
    )


if __name__ == "__main__":
    assert len(sys.argv) == 5 or (len(sys.argv) == 6 and sys.argv[-1] == "packing")
    build(*map(Path, sys.argv[1:5]), packing=len(sys.argv) == 6)
