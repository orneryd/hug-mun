"""Select complete source messages. Ranking hints confer no event status."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from cursor import ASK_REPLY, LIMITS, directory, load_directory, pack, schedule, wire
from dialogue_pack import chats
from inventory import addresses
from pack_source import dump
from page import Reader
from read_slot import words

BASE = ("pair", "size", "whole", "missing", "activity", "symmetric", "remaining")


ARMS = BASE + ("cue", "lead", "hold", "hold_whole", "hold_missing", "hold_match")


def reserve(bank, baseline, protected, suffix, cap):
    prefix = [(k,) for k in baseline["opened"] if k in protected]
    result = pack(bank, prefix + suffix, cap)
    assert {k for (k,) in prefix} <= set(result["opened"])
    return result


def weights(query, hits):
    df = Counter(t for terms in hits.values() for t in terms)
    return {t: 1 + math.log((1 + len(hits)) / (1 + df[t])) for t in sorted(query)}


def share(terms, idf, total):
    return math.fsum(idf[t] for t in sorted(terms)) / total if total else 0.0


def choose(rows, bank, query, vocabulary, activity, cap, cue=False):
    paired = schedule(rows, "pair", False)
    size = schedule(rows, "size", False, bank)
    arms = {"pair": pack(bank, paired, cap), "size": pack(bank, size, cap)}
    top = [(x,) for pair in paired[:3] for x in pair]
    opened = pack(bank, top, cap)["opened"]
    hits = {k: query & vocabulary[k] for (k,) in size}
    covered = set().union(*(hits[k] for k in opened))
    idf = weights(query, hits)
    total = math.fsum(idf.values())
    jobs = {a: [] for a in BASE[2:]}
    linked = changed = 0
    for _, p, u, a, _ in rows[3:]:
        for second, k in enumerate((u, a)):
            if not k:
                continue
            own = hits[k]
            full = share(own, idf, total)
            match = full if second else 0
            gap = share(own - hits[u], idf, total) if second else 0
            parent = (
                share(query & activity.get(u, frozenset()), idf, total) if second else 0
            )
            step = share(own - covered, idf, total) if second else 0
            linked += int(parent > 0 and gap > 0)
            changed += int(match != gap)
            cost = (p - 2) * len(bank[k][1])
            for arm, vote in zip(
                jobs, (match, gap, gap * (1 + parent), full, step), strict=True
            ):
                jobs[arm].append((cost / (1 + 9 * vote), p, second, (k,)))
    orders = {}
    for arm, queue in jobs.items():
        orders[arm] = [entry[-1] for entry in sorted(queue)]
        arms[arm] = pack(bank, top + orders[arm], cap)

    def best(i):
        return max(
            (share(hits[row[i]], idf, total) for row in rows[:20] if row[i]), default=0
        )

    lead = best(3) > best(2)
    arms["cue"] = arms["whole"] if cue else arms["size"]
    arms["lead"] = arms["whole"] if lead else arms["size"]
    protected = {row[2] for row in rows} | {k for (k,) in top}
    for arm, queue in (
        ("hold", size),
        ("hold_whole", orders["whole"]),
        ("hold_missing", orders["missing"]),
    ):
        suffix = [j for j in queue if j[0] not in protected]
        arms[arm] = reserve(bank, arms["size"], protected, suffix, cap)
    by_match = [
        entry[-1]
        for entry in sorted(
            (-share(hits[a], idf, total), p, (a,)) for _, p, u, a, _ in rows[3:] if a
        )
    ]
    arms["hold_match"] = reserve(bank, arms["size"], protected, by_match, cap)
    assert set(arms["hold"]["opened"]) == set(arms["size"]["opened"])
    return {
        "arms": arms,
        "depth": len(rows),
        "refs": len(load_directory(directory(rows, cap // 8))),
        "linked": linked,
        "changed": changed,
        "cue": cue,
        "lead": lead,
        "decision": None,
    }


def select(s, native, out, baseline):
    dest = out / "results"
    dest.mkdir(parents=True)
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        reader = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(ts)
        bank = {}
        for k, msg in docs.items():
            row = [k, msg["role"], msg["time_anchor"], msg["content"]]
            payload = wire(row)
            assert json.loads(payload) == row
            bank[k] = (row, payload)
        questions = json.loads((native / "input" / name).read_text())["questions"]
        with np.load(
            s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")
        ) as data:
            orders = data["mention"]
        activity = defaultdict(set)
        for x in json.loads((native / "bindings" / name).read_text()):
            activity[x["Source"]].update(words(" ".join(p[2] for p in x["Spans"])))
        controls = json.loads((baseline / "results" / name).read_text())
        results = []
        vocabulary = {}
        for q, order, control in zip(questions, orders, controls, strict=True):
            rows = []
            for p, i in enumerate(order[: max(LIMITS) // 128]):
                u, a = reader.keys[i], reader.replies[i] or None
                rows.append([reader.episode[u], p, u, a, 0])
                for k in (u, a):
                    if k and k not in vocabulary:
                        vocabulary[k] = words(bank[k][0][-1])
            query = words(q["text"])
            packets = {}
            for cap in LIMITS:
                packet = choose(
                    rows[: cap // 128],
                    bank,
                    query,
                    vocabulary,
                    activity,
                    cap,
                    bool(ASK_REPLY.search(q["text"])),
                )
                previous = control[str(cap)]
                assert (
                    packet["depth"] == previous["depth"]
                    and packet["refs"] == previous["refs"]
                )
                for arm in ("size", "pair"):
                    assert packet["arms"][arm] == previous["arms"][arm]
                packets[cap] = packet
            results.append(packets)
        assert len(results) == 20
        (dest / name).write_text(dump(results))
        print(scope, flush=True)


if __name__ == "__main__":
    select(*map(Path, sys.argv[1:]))
