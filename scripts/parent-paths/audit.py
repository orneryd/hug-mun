"""Compare frozen orders with the two citation maps and literal probes."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from assess import interval
from compare import BROAD
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save
from measure_fields import literals
from page import Reader

from parent_rank import ARMS

CAPS = (24, 48, 96, 192, 384, "broad")


def run(s, out):
    queries = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    counts = defaultdict(Counter)
    fields = defaultdict(Counter)
    status = Counter()
    changes = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            ts, meta = queries.pop(k)
            index = defaultdict(list)
            for j, t in enumerate(ts, 1):
                index[t["id"]].append(t["role"][0] + str(j))
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / k / "rubrics.json").read_text()
            )
            tasks = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            records = json.loads((out / "orders" / (k + ".json")).read_text())
            raw = json.loads((out / "input" / (k + ".json")).read_text())
            r = Reader(s / "chain-reader-v1/final/chains", k)
            back = {
                x: i
                for i, pair in enumerate(zip(r.keys, r.replies, strict=True))
                for x in pair
                if x
            }
            assert len(back) == len(ts)
            n = len(r.keys)
            cost = np.array([1 + bool(a) for a in r.replies])
            by_source = defaultdict(set)
            vals = g["values"]
            for x in vals:
                by_source[x[0]].add(tuple(x[3:5]))
            with np.load(out / "orders" / (k + ".npz")) as f2:
                orders = dict(f2)
            assert np.array_equal(orders["walk"], r.orders["walk"])
            for i, ((cat, q, alt), row, request) in enumerate(
                zip(tasks, records, raw["questions"], strict=True)
            ):
                ids = q.get("source_chat_ids")
                assert q["question"] == alt["question"] == request[
                    "text"
                ] and ids == alt.get("source_chat_ids")
                state, refs = sources(ids, index)
                status[state] += 1
                if state not in ("valid", "nonuser"):
                    continue
                needed = [back[index[x][0]] for x in sorted(set(flatten(ids)))]
                assert len(needed) == len(set(flatten(ids)))
                possible = (
                    set().union(*(by_source[x] for x in refs))
                    - literals([q["question"]])
                    if state == "valid"
                    else set()
                )
                prior = {}
                for arm in ARMS:
                    order = orders[arm][i]
                    inv = np.empty(n, int)
                    inv[order] = np.arange(1, n + 1)
                    ranks = inv[needed]
                    for cap in CAPS:
                        size = min(
                            n,
                            (1536 if BROAD.search(q["question"]) else 384)
                            if cap == "broad"
                            else cap,
                        )
                        hit = int((ranks <= size).sum())
                        ok = int(hit == len(needed))
                        if arm == "walk":
                            prior[cap] = ok
                        delta = ok - prior[cap]
                        read = int(cost[order[:size]].sum())
                        for group in ("all", cat, k.split("-")[0], state):
                            counts[group, cap, arm].update(
                                n=1,
                                complete=ok,
                                found=hit,
                                targets=len(needed),
                                read=read,
                                full=int(size == n),
                                none=int(hit == 0),
                                wins=int(delta > 0),
                                losses=int(delta < 0),
                            )
                        sample = changes[cap, arm][k]
                        sample[0] += delta
                        sample[1] += 1
                    if not possible:
                        continue
                    for ver, m in [("original", q), ("corrected", alt)]:
                        target = possible & literals(m["rubric"])
                        if not target:
                            continue
                        seq = row["fields"][arm]
                        for cap in (12, "all"):
                            shown = seq[:12] if cap == 12 else seq
                            found = {
                                tuple(vals[j][3:5]) for j in shown if vals[j][0] in refs
                            } & target
                            ok = int(found == target)
                            if arm == "walk":
                                prior[ver, cap] = ok
                            delta = ok - prior[ver, cap]
                            fields[ver, cap, arm].update(
                                n=1,
                                complete=ok,
                                found=len(found),
                                targets=len(target),
                                shown=len(shown),
                                wins=int(delta > 0),
                                losses=int(delta < 0),
                            )
    assert not queries and sum(status.values()) == 2000
    save(out / "mapping.csv", [dict(sorted(status.items()))])
    save(
        out / "coverage.csv",
        [dict(group=g, cap=c, arm=a, **v) for (g, c, a), v in counts.items()],
    )
    save(
        out / "fields.csv",
        [dict(version=g, cap=c, arm=a, **v) for (g, c, a), v in fields.items()],
    )
    effects = []
    for (c, a), sample in changes.items():
        lo, hi = interval(sample)
        v = counts["all", c, a]
        effects.append(
            {
                "cap": c,
                "arm": a,
                "delta_pp": round(100 * (v["wins"] - v["losses"]) / v["n"], 3),
                "low": lo,
                "high": hi,
            }
        )
    save(out / "paired.csv", effects)
    assert (
        counts["all", 96, "walk"]["complete"] == 1198
        and fields["original", 12, "walk"]["complete"] == 330
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
