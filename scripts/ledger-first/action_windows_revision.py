"""Exploratory controls after observing the main trial. No truth keys."""

import json
import math
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from action_windows_graph import STUDY
from action_windows_tracks import (
    compare,
    conflicts,
    consensus,
    domains,
    inputs,
    summarize,
    worlds,
)
from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from operation_router_more import order
from reader import load
from reopen_source_allocate import allocate
from span_read import bag

SIZES = (288, 384)
UNION = ("union", "priority")
WARNING = re.compile(
    r"\b(?:glare|blurred|obscured|smudged|unreliable|distorted|poor visibility|could barely see)\b",
    re.IGNORECASE,
)


def union(s, notes, prior, lab):
    saved = []
    sizes = []
    folder = lab / "union"
    folder.mkdir(exist_ok=True)
    for r in csv_rows(notes / "temporal-event-requery/views.csv"):
        scope = r["scope"]
        file = scope + ".json"
        assert sha(prior / "pool" / file) == r["pool"]
        bank = {"u" + k: v for k, v in load(prior / "graph" / file)[1].items()}
        pools = load(prior / "pool" / file)
        earlier = load(lab / "packets" / file)
        terms = {
            k: {w for x in xs for w in bag(x[2]) if len(w) > 2}
            for k, xs in bank.items()
        }
        freq = Counter(w for words in terms.values() for w in words)
        results = {}
        for i, x in enumerate(
            load(s / "beam-m3-2026-12-17/data" / scope / "blind.json"), 1
        ):
            name = f"{scope}-{i}"
            key = name + "_overlap_384"
            if key not in earlier:
                continue
            prefix = pools[i - 1]["reserve"]
            ranked = list(dict.fromkeys(prefix + earlier[key][0]))
            query = bag(x["question"])
            weights = {
                w: 1
                + min(5, int(math.log((1 + len(bank)) / (v + 0.5))))
                + 6 * int(w in query)
                for w, v in freq.items()
            }
            for n in SIZES:
                for method in UNION:
                    keys = ranked[:n]
                    ptr, size = allocate(
                        bank,
                        keys,
                        query,
                        terms,
                        weights,
                        "equal" if method == "union" else "weighted",
                        priority=96,
                    )
                    assert set(prefix) <= ptr.keys() and ptr.keys() == set(keys)
                    results[f"{name}_{method}_{n}"] = [keys, ptr]
                    sizes.append(
                        {
                            "name": name,
                            "method": method,
                            "limit": n,
                            "reports": len(ptr),
                            "chars": size,
                        }
                    )
        path = folder / file
        path.write_text(json.dumps(results, separators=(",", ":")))
        saved.append({"file": "union/" + file, "sha256": sha(path)})
    assert len(sizes) == 936
    save(lab / "union-counts.csv", sizes)
    return saved


def noisy(pattern, plate):
    return any(x != "?" and x != y for x, y in zip(pattern, plate, strict=True))


def mask(pattern, text):
    return "?" * len(pattern) if WARNING.search(text) else pattern


def revise(notes, prior, lab):
    items, spec, roads, reports = inputs(notes, lab)
    bad = conflicts(items, roads, prior, lab)
    tags = sorted({a[1] for a in spec["anchors"]})
    last = max(
        [a[-1] for a in spec["anchors"]] + [x["received"] for x in items.values()]
    )
    ids = sorted(items)
    variants = [("original", None)]
    for i, x in items.items():
        if x["pattern"].strip("?"):
            variants.extend([(kind, i) for kind in ("changed", "warned")])
    rows = []
    witnesses = []
    orders = []
    cache = {}
    for kind, target in variants:
        for quality in ("strict", "visibility"):
            data = {}
            for i, x in items.items():
                tag = x["pattern"]
                text = reports[i]["text"]
                if i == target:
                    tag = next(y for y in tags if noisy(tag, y))
                    if kind == "warned":
                        text += " Poor visibility."
                data[i] = x | {
                    "pattern": mask(tag, text) if quality == "visibility" else tag
                }
            for stage in ("arrival", "final"):
                options = {}
                for i in ids:
                    cut = data[i]["received"] if stage == "arrival" else last
                    sig = (
                        cut,
                        tuple(
                            x["pattern"] for x in data.values() if x["received"] <= cut
                        ),
                    )
                    if sig not in cache:
                        cache[sig] = summarize(
                            domains(data, spec["anchors"], roads, cut), bad, 0
                        )
                    cap, count, sets, _ = cache[sig]
                    values = sets.get(i, [])
                    opts = {v for v, _, _ in values}
                    times = {t for _, t, _ in values}
                    options[i] = (min(times), max(times)) if times else None
                    rows.append(
                        {
                            "kind": kind,
                            "modified": data[target]["id"]
                            if target is not None
                            else "-",
                            "policy": quality,
                            "stage": stage,
                            "report": data[i]["id"],
                            "pick": consensus(opts),
                            "choices": len(opts),
                            "worlds": count,
                        }
                    )
                if kind == "original":
                    for i, j in combinations(ids, 2):
                        orders.append(
                            {
                                "policy": quality,
                                "stage": stage,
                                "a": data[i]["id"],
                                "b": data[j]["id"],
                                "answer": order(options[i], options[j]),
                            }
                        )
                    if stage == "final":
                        assert cap is not None and count
                        seen = {}
                        for wid, x in enumerate(
                            worlds(
                                domains(data, spec["anchors"], roads, last), bad, cap
                            )
                        ):
                            facts = {data[i]["id"]: x[i][0] for i in ids}
                            facts.update(
                                {
                                    data[i]["id"] + "-" + data[j]["id"]: compare(
                                        x[i][1], x[j][1]
                                    )
                                    for i, j in combinations(ids, 2)
                                }
                            )
                            for k, v in facts.items():
                                seen.setdefault((k, v), wid)
                        for wid, x in enumerate(
                            worlds(
                                domains(data, spec["anchors"], roads, last), bad, cap
                            )
                        ):
                            if wid in seen.values():
                                for i in ids:
                                    v, t, c = x[i]
                                    witnesses.append(
                                        {
                                            "policy": quality,
                                            "world": wid,
                                            "report": data[i]["id"],
                                            "vehicle": v,
                                            "minute": t,
                                            "tag_cost": c,
                                        }
                                    )
    save(lab / "stress.csv", rows)
    save(lab / "witnesses.csv", witnesses)
    save(lab / "revision-pairs.csv", orders)


def run(s, notes, prior, lab):
    for f in ("packets-seal.csv", "tracks-seal.csv"):
        verify(notes, lab, f, STUDY)
    revise(notes, prior, lab)
    saved = union(s, notes, prior, lab)
    save(
        lab / "revision-seal.csv",
        saved
        + [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "union-counts.csv",
                "stress.csv",
                "witnesses.csv",
                "revision-pairs.csv",
            )
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
