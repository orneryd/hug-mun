"""Read scoring keys only after retrieval. Targets never enter the reader."""

import ast
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from assess import interval
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade import clocks
from measure import save

from page import Reader

CAPS = (24, 48, 96, 192, 384, 768, 1536)
ARMS = ("dense", "user", "direct", "walk")


def quantile(values):
    return sorted(values)[min(len(values) - 1, math.ceil(0.95 * (len(values) + 1)) - 1)]


def depth(n, q):
    return min(n, 24 * max(1, math.ceil(round(q * n, 9) / 24)))


def score_police(notes, out):
    with (notes / "temporal-agreement/routes-key.csv").open() as f:
        origins = {r["id"]: r["origin"] for r in csv.DictReader(f)}
    totals = defaultdict(Counter)
    for r in json.loads((out / "reports.json").read_text()):
        goal = origins[r["source"]]
        relay = r["source"] != goal
        for name in ("explicit", "direct", "walk"):
            candidates = r[name]
            totals[r["stage"], name].update(
                reports=1,
                relay=int(relay),
                first=int(relay and goal in candidates[:1]),
                top3=int(relay and goal in candidates),
                wrong_first=int(
                    relay and bool(candidates) and goal not in candidates[:1]
                ),
                no_hit=int(not candidates),
                unrelated_with_options=int(not relay and bool(candidates)),
            )
    save(
        out / "references.csv",
        [dict(stage=stage, arm=m, **x) for (stage, m), x in totals.items()],
    )
    clocks(notes, out)


def evaluate(s, notes, out):
    hist = []
    audit = Counter()
    rates = defaultdict(Counter)
    for scope, turns, labels in chats(s, True):
        r = Reader(out / "chains", scope)
        n = len(r.keys)
        index = defaultdict(list)
        positions = {}
        for j, t in enumerate(turns, 1):
            address = t["role"][0] + str(j)
            index[t["id"]].append(address)
            positions[address] = j
        lookup = {
            src: i
            for i, pair in enumerate(zip(r.keys, r.replies, strict=True))
            for src in pair
            if src
        }
        assert len(lookup) == n + sum(map(bool, r.replies))
        assert set(lookup) <= set(positions)
        assert all(
            not a or positions[u] + 1 == positions[a]
            for u, a in zip(r.keys, r.replies, strict=True)
        )
        audit.update(
            turns=len(turns),
            covered_turns=len(lookup),
            unpaired_turns=len(turns) - len(lookup),
        )
        loaded = json.loads((out / "input" / (scope + ".json")).read_text())
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        tasks = [
            (c, q, alt)
            for c, qs in ast.literal_eval(labels).items()
            for q, alt in zip(qs, corrected[c], strict=True)
        ]
        costs = np.array([1 + bool(x) for x in r.replies])
        for j, ((cat, q, alt), request) in enumerate(
            zip(tasks, loaded["questions"], strict=True)
        ):
            raw = q.get("source_chat_ids")
            assert q["question"] == alt["question"] == request[
                "text"
            ] and raw == alt.get("source_chat_ids")
            status, _ = sources(raw, index)
            audit[status] += 1
            first = r.fetch(j)
            assert first["next_offset"] == 24 and first["decision"] is None
            for arm in ARMS:
                order = r.orders[arm][j]
                assert np.array_equal(np.sort(order), np.arange(n))
                assert np.array_equal(order[:24], r.orders["prior"][j, :24])
            if status not in ("valid", "nonuser"):
                continue
            needed = {index[i][0] for i in flatten(raw)}
            rec = {
                "scope": scope,
                "question": j + 1,
                "n": n,
                "category": cat,
                "targets": len(needed),
                "valid": status == "valid",
                "available": len(turns),
            }
            for name, all_orders in r.orders.items():
                order = all_orders[j]
                inverse = np.full(n, n + 1, dtype=int)
                inverse[order] = np.arange(1, len(order) + 1)
                hits = sorted(
                    [int(inverse[lookup[x]]) if x in lookup else n + 1 for x in needed]
                )
                rec[name] = hits
                # Two user reports have no reply, so count exact addresses.
                rec[name + "_unpaired"] = inverse[costs == 1].tolist()
            hist.append(rec)
    assert len(hist) == 1733 and sum(x["targets"] for x in hist) == 9894
    save(out / "inventory.csv", [dict(sorted(audit.items()))])
    folds = {}
    for level in sorted({r["scope"].split("-")[0] for r in hist}):
        for fold in range(5):
            training = [
                r
                for r in hist
                if r["scope"].split("-")[0] == level
                and int(r["scope"].split("-")[1]) % 5 != fold
            ]
            for arm in ARMS:
                folds[level, fold, arm] = quantile(
                    [min(1.0, max(r[arm]) / r["n"]) for r in training]
                )
    save(
        out / "folds.csv",
        [
            {"split": k, "fold": f, "arm": a, "fraction": x}
            for (k, f, a), x in folds.items()
        ],
    )
    sample = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    detail = []
    for r in hist:
        k = r["scope"]
        level, num = k.split("-")
        n = r["n"]
        groups = ["all", r["category"], level] + (["user_only"] if r["valid"] else [])
        detail.append(
            dict(
                scope=k,
                question=r["question"],
                exchanges=n,
                targets=r["targets"],
                **{a: max(r[a]) for a in ARMS},
            )
        )
        for cap in (*CAPS, "calibrated", "all"):
            for a in (*ARMS, "prior"):
                if a == "prior" and cap != 48:
                    continue
                size = (
                    depth(n, folds[level, int(num) % 5, a])
                    if cap == "calibrated"
                    else (n if cap == "all" else min(n, cap))
                )
                cost = size * 2 - sum(i <= size for i in r[a + "_unpaired"])
                hits = sum(i <= size for i in r[a])
                whole = int(hits == r["targets"])
                base = int(max(r["direct"]) <= size)
                for group in groups:
                    rates[group, cap, a].update(
                        n=1,
                        complete=whole,
                        found=hits,
                        targets=r["targets"],
                        read=cost,
                        extra=cost - hits,
                        available=r["available"],
                        full=int(cost == r["available"]),
                        none=int(hits == 0),
                    )
                    if cap == 96 and a == "walk":
                        x = sample[group][k]
                        x[0] += whole - base
                        x[1] += 1
                        rates[group, cap, a].update(
                            wins=int(whole > base), losses=int(whole < base)
                        )
    comparisons = []
    for group, values in sample.items():
        lo, hi = interval(values)
        row = rates[group, 96, "walk"]
        comparisons.append(
            {
                "group": group,
                "eligible": row["n"],
                "wins": row["wins"],
                "losses": row["losses"],
                "lo_pp": lo,
                "hi_pp": hi,
            }
        )
    save(out / "paired.csv", comparisons)
    save(out / "depth.csv", detail)
    save(
        out / "coverage.csv",
        [
            dict(
                group=g,
                cap=cap,
                arm=a,
                **{
                    key: c[key]
                    for key in (
                        "n",
                        "complete",
                        "found",
                        "targets",
                        "read",
                        "extra",
                        "available",
                        "full",
                        "none",
                    )
                },
            )
            for (g, cap, a), c in rates.items()
        ],
    )
    score_police(notes, out)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
