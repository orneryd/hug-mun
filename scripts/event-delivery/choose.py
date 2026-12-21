"""Keep the frozen protected reader as a prefix. No question category or reference input."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from cursor import LIMITS, wire
from dialogue_pack import chats
from inventory import addresses
from measure import save, sha
from pack_source import dump
from page import Reader
from read_slot import words

from compact import ARMS, variants


def select(
    control,
    pairs,
    records,
    q,
    index,
    parents,
    disputes,
    actions,
    fields,
    links,
    cap,
    counts,
    cached,
    fees,
):
    prefix = control["opened"]
    chosen = set(prefix)
    assert not control["spans"] and sum(fees[k] for k in prefix) == control["bytes"]
    rest = sorted(
        (max(1, i - 2) * fees[k], i, side, k)
        for i, pair in enumerate(pairs)
        for side, k in enumerate(pair)
        if k and k not in chosen
    )
    result = {a: [] for a in ARMS}
    room = dict.fromkeys(ARMS, cap)
    for k in prefix + [item[-1] for item in rest]:
        if max(room.values()) < 16:
            break
        if k not in cached:
            parent = parents.get(k)
            cached[k] = variants(
                records[k],
                q,
                index,
                parent,
                disputes.get(parent or k, []),
                actions.get(k, ()),
                fields.get(k, ()),
                links.get(k, ()),
            )
        options, audit = cached[k]
        for arm in ARMS:
            price, cut = options[arm]
            if price > room[arm] or (arm == "whole" and k not in chosen):
                continue
            result[arm].append([k, price, cut])
            room[arm] -= price
            if cut:
                pred, values, resp, review = audit[arm]
                counts[cap, arm].update(
                    excerpts=1,
                    predicates=pred,
                    fields=values,
                    response_links=resp,
                    challenged=review,
                )
    assert [row[0] for row in result["whole"]] == prefix
    return result


def run(s, native, prior, linked, out):
    dest = out / "results"
    dest.mkdir(parents=True)
    src = s / "action-rows-v1/replay"
    with (src / "inventory.csv").open() as f:
        hashes = {r["scope"]: r["graph"] for r in csv.DictReader(f)}
    disputes = json.loads((src / "disputes.json").read_text())
    stats = defaultdict(Counter)
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(ts)
        parents = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
        records = {
            k: [k, t["role"], t["time_anchor"], t["content"]] for k, t in docs.items()
        }
        fees = {k: len(wire(row)) for k, row in records.items()}
        path = src / "spans" / name
        assert sha(path) == hashes[scope]
        actions = json.loads(path.read_text())["spans"]
        fields = defaultdict(list)
        for item in json.loads((native / "bindings" / name).read_text()):
            fields[item["Source"]].append(item)
        links = json.loads((linked / "links" / name).read_text())
        assert set(links) == set(parents)
        controls = json.loads((prior / "results" / name).read_text())
        questions = json.loads((native / "input" / name).read_text())["questions"]
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        turns = []
        index = {}
        for control, q, seq in zip(controls, questions, ranks, strict=True):
            cached = {}
            row = {}
            for cap in LIMITS:
                pairs = [(r.keys[i], r.replies[i]) for i in seq[: cap // 128]]
                row[cap] = select(
                    control[str(cap)]["protected"],
                    pairs,
                    records,
                    words(q["text"]),
                    index,
                    parents,
                    disputes[scope],
                    actions,
                    fields,
                    links,
                    cap,
                    stats,
                    cached,
                    fees,
                )
            turns.append(row)
        (dest / name).write_text(dump(turns))
        print(scope, flush=True)
    save(out / "activity.csv", [dict(cap=c, arm=a, **v) for (c, a), v in stats.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
