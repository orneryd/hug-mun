"""Separate searches for candidate actions on frozen report chains."""

import json
import math
import re
import sys
from itertools import zip_longest
from pathlib import Path

import numpy as np

from clauses import csv_rows
from identity_slots_dates import verify
from layout_reader import SEED, SPLITS, body, text
from measure import save, sha
from reader import digest, load, original
from repeated_pack import assemble, offers
from source_inventory import STUDY as PRIOR
from source_inventory import adjacent, arrangement, check, fuse, order, overlap, vocab
from span_read import get_graph, inputs
from timeline_axes import STUDY as AXES
from timeline_axes import keywords
from window_pack import matrix

STUDY = "temporal-action-dials"
METHODS = ("expanded", "parallel", "linked", "reserve")


def actions(question, lines):
    bits = re.split(
        r"[,;?!]|\b(?:and|then|after|before|while)\b", question, flags=re.IGNORECASE
    )
    values = [frozenset(keywords(x)) for x in [*bits, *lines]]
    return list(dict.fromkeys(x for x in values if len(x) >= 2))


def rotate(queues):
    return [k for row in zip_longest(*queues) for k in row if k is not None]


def select(prior, queues):
    size = len(prior)
    if size > 192 or size != len(set(prior)):
        raise ValueError("invalid seed")
    stream = prior[:96] + rotate([q[:192] for q in queues]) + prior[96:]
    chosen = list(dict.fromkeys(stream))[:size]
    return chosen, stream


def search(parts, terms, idf, edges):
    """A neighboring report can support rank, never create an occurrence."""
    keys = list(terms)
    if len(edges) != max(0, len(keys) - 1):
        raise ValueError("broken chain")
    scores = []
    for part in parts:
        row = overlap(part, terms.values(), idf)
        scores.append(
            {
                i: s
                for i, s in enumerate(row)
                if s > 0 and len(part & terms[keys[i]]) >= 2
            }
        )
    neighbors = {}
    for i, s in enumerate(edges):
        if s >= 0.55 and any(
            idf[w] >= math.log(10) for w in terms[keys[i]] & terms[keys[i + 1]]
        ):
            neighbors.setdefault(i, []).append(i + 1)
            neighbors.setdefault(i + 1, []).append(i)
    linked = []
    for p, row in enumerate(scores):
        linked.append(
            {
                i: v
                + 0.5
                * max(
                    (
                        other.get(j, 0)
                        for j in neighbors.get(i, ())
                        for q, other in enumerate(scores)
                        if q != p
                    ),
                    default=0,
                )
                for i, v in row.items()
            }
        )

    def ordered(data):
        return [[keys[i] for i in sorted(row, key=lambda i: -row[i])] for row in data]

    return ordered(scores), ordered(linked)


def reserve(bank, chosen, parts, queues, idf, normal):
    """Prefer one full source per part if it fits alongside all message handles."""
    first, rest, want = normal
    best = {}
    for part, queue in zip(parts, queues, strict=True):
        for k in queue:
            if k in best or k not in chosen:
                continue
            words = [keywords(x[2]) for x in bank[k]]
            scores = overlap(part, words, idf)
            candidates = [j for j, ws in enumerate(words) if len(ws & part) >= 2]
            if candidates:
                best[k] = max(candidates, key=scores.__getitem__)
                break
    out = []
    spare = []
    for idx, row in enumerate(first + rest):
        _, pos, j, k, n = row
        if k in best:
            if best[k] == j:
                out.append((-math.inf, pos, j, k, n))
            else:
                spare.append(row)
        elif idx < len(first):
            out.append(row)
        else:
            spare.append(row)
    assert len(out) == len(first)
    return sorted(out), sorted(spare), want


def pilot(notes):
    prior = {r["name"] for r in csv_rows(notes / PRIOR / "reader.csv")}
    assert len(prior) == 4
    result = set(prior)
    for split in SPLITS:
        old = {n.rsplit("-", 1)[0] for n in prior if n.startswith(split + "-")}
        choices = [
            r["scope"] + "-" + str(i)
            for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
            if r["scope"].startswith(split + "-") and r["scope"] not in old
            for i in (5, 6)
        ]
        result.add(min(choices, key=lambda name: digest([SEED, name, "actions"])))
    assert len(result) == 8
    return result


def build(s, notes, base, inv, axes, out):
    verify(notes, inv, "peak-lock.csv", PRIOR)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    cases = load(axes / "cases.json")
    selected = pilot(notes)
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    files = []
    stats = []
    prompts = {}
    folder = out / "pack"
    folder.mkdir()
    with (out / "rotation.jsonl").open("w") as turns:
        for scope, docs, blind, sims in inputs(s, notes):
            bank = get_graph(base, scope, docs, hashes[scope])
            terms, idf = vocab(bank)
            with np.load(matrix(s, scope)) as data:
                v = data["a"][:-20]
                edges = np.einsum("ij,ij->i", v[:-1], v[1:])
            prior = load(inv / "peak" / (scope + ".json"))
            result = {}
            for i, (item, sim) in enumerate(zip(blind, sims, strict=True), 1):
                name = f"{scope}-{i}"
                q = item["question"]
                draft = cases.get(name, {}).get("lines", [])
                parts = actions(q, draft)
                target = set().union(*(keywords(x) for x in [q, *draft]))
                lexical = overlap(target, terms.values(), idf)
                keys = order(
                    list(bank),
                    item["ranks"],
                    adjacent(fuse(np.round(sim, 6), lexical), edges),
                )
                raw, linked = (
                    search(parts, terms, idf, edges) if len(parts) > 1 else ([], [])
                )
                baseline = prior[name]["expanded"]
                plans = {"expanded": baseline}
                assert set(keys) == {r[0] for r in baseline}
                row = {
                    "name": name,
                    "parts": len(parts),
                    "active": sum(bool(x) for x in raw),
                    "seed": len(keys),
                }
                for mode, queues in (("parallel", raw), ("linked", linked)):
                    chosen, stream = select(keys, queues)
                    row[mode] = len(set(chosen) - set(keys))

                    def ids(seq):
                        return [int(k[1:]) for k in seq]

                    print(
                        json.dumps(
                            [ids(keys), ids(stream), ids(chosen)], separators=(",", ":")
                        ),
                        file=turns,
                    )
                    if not queues:
                        plans[mode] = baseline
                        plans["reserve"] = baseline
                        continue
                    normal = offers(bank, chosen, [q, *draft])
                    plans[mode] = arrangement(assemble(bank, *normal, "value")[0])
                    if mode == "linked":
                        preferred = reserve(
                            bank, set(chosen), parts, queues, idf, normal
                        )
                        plans["reserve"] = arrangement(
                            assemble(bank, *preferred, "value")[0]
                        )
                result[name] = plans
                for method in METHODS:
                    rows = plans[method]
                    row[method + "_chars"] = check(bank, rows)[0]
                    assert len({r[0] for r in rows}) == len(keys)
                    if name in selected and method in ("expanded", "linked"):
                        prompts[name, method] = body(
                            original(), {"evidence": text(bank, rows), "question": q}
                        )
                stats.append(row)
            f = folder / (scope + ".json")
            f.write_text(json.dumps(result, separators=(",", ":")))
            files.append(f)
            print(scope, flush=True)
    assert len(files) == 100 and len(stats) == 2000 and len(prompts) == 16
    requests = []
    for (name, m), req in sorted(prompts.items(), key=lambda x: digest(x[0])):
        h = digest(req)
        (folder / (h + ".json")).write_text(json.dumps(req))
        requests.append({"name": name, "arm": m, "request": h})
    save(out / "reader.csv", requests)
    save(out / "routing.csv", stats)
    files.extend([out / "reader.csv", out / "routing.csv", out / "rotation.jsonl"])
    save(
        out / "seal.csv",
        [{"file": str(f.relative_to(out)), "sha256": sha(f)} for f in files],
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
