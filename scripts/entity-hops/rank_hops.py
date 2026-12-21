"""Rank frozen report paths, preserving their roles and every source address."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from bound_search import rank
from compare import BROAD
from field_view import FieldReader
from measure import save
from parent_rank import rr
from search_chain import permute

ARMS = (
    "walk",
    "mention",
    "change",
    "start",
    "via",
    "broad_change",
    "broad_start",
    "broad_via",
)


def postings(data, paths, index):
    lookup = defaultdict(list)
    for j, (group, path) in enumerate(zip(data, paths, strict=True)):
        entries = {}
        assert [item["id"] for item in group["items"]] == path
        for item in group["items"]:
            i = index[item["id"]]
            entries[i] = frozenset(x[2] for x in item["refs"] if x[2])
            lookup[i].append((j, entries))
    return lookup


def associations(w, lookup):
    any_key, change = {}, {}
    for j, raw in enumerate(w[:24]):
        seed = int(raw)
        for slot, entries in lookup.get(seed, ()):
            value = 1 / ((1 + j / 24) * len(entries) ** 0.5)
            for dest, verbs in entries.items():
                if dest == seed:
                    continue
                proposal = (value, -j, -slot)
                if dest not in any_key or proposal > any_key[dest]:
                    any_key[dest] = proposal
                if (
                    verbs
                    and entries[seed]
                    and verbs.isdisjoint(entries[seed])
                    and (dest not in change or proposal > change[dest])
                ):
                    change[dest] = proposal
    return any_key, change


def choose(w, weights):
    priority = rr(w)
    if weights:
        for i, v in weights.items():
            priority[i] *= 1 + v
    return permute(w[:24], w[np.argsort(-priority[w], kind="stable")])


def orders(w, lookup, opener, broad):
    any_key, change = associations(w, lookup)
    starts = {i: 1.0 for i in set(opener)}
    via = {}
    for i, (value, _, _) in change.items():
        k = opener[i]
        via[k] = max(via.get(k, 0), value)
    scores = {
        "mention": {i: v[0] for i, v in any_key.items()},
        "change": {i: v[0] for i, v in change.items()},
        "start": starts,
        "via": via,
    }
    ranked = {"walk": w, **{a: choose(w, v) for a, v in scores.items()}}
    for a in ("change", "start", "via"):
        ranked["broad_" + a] = ranked[a] if broad else w
    return ranked, {
        "broad": broad,
        "mention": any_key,
        "change": change,
        "via": sorted(via),
        "decision": None,
    }


def run(s, graph, out):
    dest = out / "orders"
    dest.mkdir(parents=True)
    (out / "input").symlink_to(graph / "input", target_is_directory=True)
    stats = []
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            file = k + ".json"
            raw = json.loads((graph / "input" / file).read_text())
            native = json.loads((graph / "returned" / file).read_text())
            old_graph = json.loads(
                (s / "name-register-v1/full/projected" / file).read_text()
            )
            assert native["answers"] == old_graph["answers"]
            data = json.loads((graph / "groups" / file).read_text())
            r = FieldReader(s / "chain-reader-v1/final/chains", g)
            assert r.keys == [x["id"] for x in raw["reports"]]
            index = {x: i for i, x in enumerate(r.keys)}
            lookup = postings(data, native["paths"], index)
            opener = [index[r.links["episodes"][r.episode[x]][0]] for x in r.keys]
            prior = json.loads((s / "bound-reader-v1/replay/bound" / file).read_text())
            for a in ARMS[1:]:
                r.orders[a] = np.empty_like(r.orders["walk"])
            records = []
            for qi, (req, old) in enumerate(
                zip(raw["questions"], prior["answers"], strict=True)
            ):
                w = r.orders["walk"][qi]
                ranked, row = orders(w, lookup, opener, bool(BROAD.search(req["text"])))
                row["fields"] = {}
                cache = {tuple(w[:96]): old["ranking"]["bound"]}
                for arm, order in ranked.items():
                    assert np.array_equal(order[:24], w[:24]) and np.array_equal(
                        np.sort(order), np.arange(len(w))
                    )
                    r.orders[arm][qi] = order
                    key = tuple(order[:96])
                    if key not in cache:
                        page = r.fetch(qi, count=96, arm=arm)
                        assert page["decision"] is None
                        cache[key] = rank(
                            old["request"], page, g["values"], prior["frames"]
                        )["ranking"]["bound"]
                    row["fields"][arm] = cache[key]
                records.append(row)
            assert len(records) == 20
            stats.append(
                [
                    len(r.keys),
                    len(data),
                    sum(len(path) - 1 for path in native["paths"]),
                    len(set(opener)),
                    sum(int(x["broad"]) for x in records),
                ]
            )
            (dest / file).write_text(
                json.dumps(records, sort_keys=True, separators=(",", ":"))
            )
            np.savez(dest / (k + ".npz"), **{a: r.orders[a] for a in ARMS})
            print(k, flush=True)
    assert len(stats) == 100
    save(
        out / "links.csv",
        [
            dict(
                zip(
                    ("reports", "keys", "edges", "episodes", "broad"),
                    map(int, np.sum(stats, axis=0)),
                )
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
