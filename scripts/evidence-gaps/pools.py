"""Explore candidate sources independently of the final 32K layout."""

import hashlib
import json
import math
import random
import re
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date, datetime
from itertools import zip_longest
from pathlib import Path

import numpy as np
from bridge import mass
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from role_match_score import records
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords

from acquire import GENERIC


def diverse(keys, position, n):
    buckets = defaultdict(list)
    for k in keys:
        buckets[position[k] * 24 // n].append(k)
    return alternate(*buckets.values())


def alternate(*lists):
    return list(
        dict.fromkeys(k for row in zip_longest(*lists) for k in row if k is not None)
    )


def near(keys, position, centers):
    if not centers:
        return keys
    points = sorted(position[k] for k in centers)

    def gap(k):
        i = position[k]
        j = bisect_left(points, i)
        return min(
            abs(i - points[max(0, j - 1)]), abs(i - points[min(len(points) - 1, j)])
        )

    return sorted(keys, key=gap)


def bounded(q, keys, dates):
    pairs = re.findall(r"\b(\d{4}-\d\d-\d\d)\b", q)
    if len(pairs) != 2 or not re.search(
        r"\b(?:mention|discuss|talk|convers|brought|bring|ask|said|chat)",
        q,
        re.IGNORECASE,
    ):
        return keys, 0
    try:
        lo, hi = map(date.fromisoformat, pairs)
    except ValueError:
        return keys, 0
    if lo > hi:
        return keys, 0
    return sorted(keys, key=lambda k: not (dates[k] and lo <= dates[k] <= hi)), 1


def build(s, notes, out):
    verify(notes, out, "seal.csv", "evidence-gaps")
    graphs, _ = checks(notes)
    data = {}
    for scope, docs, qs, sims in inputs(s, notes):
        pack = load(out / "pack" / (scope + ".json"))
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        terms, idf = vocab(bank)
        position = {k: i for i, k in enumerate(docs)}
        dates = {}
        anchor = None
        for k, (_, stamp, _, _) in docs.items():
            if stamp:
                try:
                    anchor = datetime.strptime(stamp, "%B-%d-%Y").date()
                except ValueError:
                    anchor = None
            dates[k] = anchor
        for n, (item, sim) in enumerate(zip(qs, sims, strict=True)):
            name = f"{scope}-{n + 1}"
            q = item["question"]
            held = {r[0] for r in pack[name]["prior"]["rows"]}
            outside = [k for k in docs if k not in held]
            sim = np.round(sim.astype(float), 6)
            dense = sorted(outside, key=lambda k: -sim[position[k]])
            want = keywords(q) - GENERIC
            lexical = sorted(
                (k for k in outside if terms[k] & want),
                key=lambda k: (
                    -mass(terms[k] & want, idf) / math.sqrt(len(terms[k]) + 8)
                ),
            )
            scores = Counter()
            for channel in dense, lexical:
                for i, k in enumerate(channel):
                    scores[k] += 30 / (30 + i)
            ranked = sorted(outside, key=lambda k: -scores[k])
            retained = near(ranked, position, held)
            hot = sorted(held, key=lambda k: (-sim[position[k]], position[k]))[:12]
            local = near(ranked, position, hot)
            spread = diverse(ranked, position, len(docs))
            window, flag = bounded(q, ranked, dates)
            blend = alternate(window, local, spread, retained)
            rnd = random.Random(hashlib.sha256(name.encode()).digest()).sample(
                outside, len(outside)
            )
            pools = {
                m: rows[:96]
                for m, rows in zip(
                    (
                        "hybrid",
                        "dense",
                        "adjacent",
                        "local",
                        "spread",
                        "window",
                        "blend",
                        "random",
                    ),
                    (ranked, dense, retained, local, spread, window, blend, rnd),
                    strict=True,
                )
            }
            assert all(
                len(set(v)) == min(len(outside), 96) and not held.intersection(v)
                for v in pools.values()
            )
            data[name] = (sorted(held), flag, pools)
    assert len(data) == 2000
    p = out / "candidates.json"
    p.write_text(json.dumps(data, separators=(",", ":")))
    save(out / "pool-seal.csv", [{"file": p.name, "sha256": sha(p)}])


def grade(s, out):
    assert csv_rows(out / "pool-seal.csv")[0]["sha256"] == sha(out / "candidates.json")
    layout = load(out / "candidates.json")
    agg = defaultdict(Counter)
    paired = defaultdict(lambda: defaultdict(Counter))
    for name, cat, width, status, refs, *_ in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192 or status != "valid":
            continue
        kept, flag, pools = layout[name]
        missing = refs - set(kept)
        if not missing:
            continue
        base = missing.intersection(pools["hybrid"])
        for group in ("all", name.split("-")[0], cat, *(["bounded"] if flag else [])):
            for m, p in pools.items():
                hits = missing.intersection(p)
                if group == "all":
                    paired[m][name.rsplit("-", 1)[0]].update(
                        delta=len(hits) - len(base),
                        missing=len(missing),
                        sets=int(missing == hits) - int(missing == base),
                        n=1,
                    )
                agg[group, m].update(
                    n=1,
                    missing=len(missing),
                    hits=len(hits),
                    complete=int(missing == hits),
                    gains=len(hits - base),
                    losses=len(base - hits),
                    wins=int(len(hits) > len(base)),
                    worse=int(len(hits) < len(base)),
                )
    intervals = []
    for m, groups in sorted(paired.items()):
        rng = np.random.default_rng(20261220)
        draws = np.zeros((10000, 4))
        for length in sorted({k.split("-")[0] for k in groups}):
            rows = np.array(
                [
                    [groups[k][col] for col in ("delta", "missing", "sets", "n")]
                    for k in sorted(groups)
                    if k.startswith(length + "-")
                ]
            )
            draws += rows[rng.integers(len(rows), size=(10000, len(rows)))].sum(axis=1)
        for j, metric in [(0, "references"), (2, "sets")]:
            a, b = np.quantile(100 * draws[:, j] / draws[:, j + 1], [0.025, 0.975])
            intervals.append(
                {
                    "method": m,
                    "metric": metric,
                    "clusters": len(groups),
                    "low_pp": round(a, 3),
                    "high_pp": round(b, 3),
                }
            )
    save(out / "intervals.csv", intervals)
    check = next(
        r
        for r in csv_rows(out / "funnel.csv")
        if r["group"] == "all" and r["stage"] == "pool"
    )
    assert agg["all", "hybrid"]["hits"] == int(check["found"])
    save(
        out / "pools.csv",
        [dict(group=g, method=m, **v) for (g, m), v in sorted(agg.items())],
    )


if __name__ == "__main__":
    s, notes, out = map(Path, sys.argv[1:])
    build(s, notes, out)
    grade(s, out)
