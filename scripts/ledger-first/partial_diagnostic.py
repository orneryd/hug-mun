"""Post hoc attribution. Labels have no path into the experimental packets."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from competing_audit import summarize
from fields_ingest import UNSAFE
from fields_trial import event, fits, key, refs
from joint_diagnostic import candidates
from joint_refs import hide, tokens
from measure import save
from partial_trial import ARMS, PARTS, choices, compatible, graph, supported
from reader import load
from resolve_audit import labels


def mix(original, extra):
    top = original[:2]
    return top + next(([x] for x in extra if x not in top), original[2:3])


def stop(q, part, items, cited, raw):
    pool = [r for r in items if r["turn"] in cited]
    if not pool:
        return "absent"
    targets = tokens(hide(part))
    pool = [
        r["row"]
        for r in pool
        if len({x for x in targets & r["words"] if not x.startswith("@")}) >= 2
        or fits(q, r["row"])
    ]
    if not pool:
        return "anchors"
    if any(compatible(q, x) for x in pool):
        return "kept"
    if not q["safe"]:
        return "unsafe_reference"
    if not any(x["safe"] for x in pool):
        flags = set()
        for x in pool:
            text = raw[x["turn"]][x["lo"] : x["hi"]]
            if "?" in text:
                flags.add("question")
            if x["precision"] in ("invalid", "multiple"):
                flags.add(x["precision"])
            flags.update(m.group(0).lower() for m in UNSAFE.finditer(text))
        assert flags
        return "veto_" + "+".join(sorted(flags))
    pool = [x for x in pool if x["safe"]]
    for k in PARTS:
        pool = [x for x in pool if not q[k] or not x[k] or q[k] == x[k]]
        if not pool:
            return k
    return "status_or_relation"


def diagnose(root, prior, lab, base, notes):
    selections = {(r["name"], r["arm"]): r for r in csv_rows(notes / "selection.csv")}
    paths = load(lab / "paths.json")
    packets = load(lab / "fields/packets.json")
    metrics = []
    trace = []
    prev = None
    arms = ["fields", "distinct", "partial", "timeline", "chain"]
    for n, _, _, g in labels(base):
        if not g:
            continue

        def hit(z, g=g):
            return z[0] in g[0] and z[1] in g[1]

        def pairs(arm, n=n):
            return [
                tuple(map(int, x.split("/")))
                for x in selections[n, arm]["pairs"].split()
            ]

        old = pairs("fields")
        old_hit = bool(old and hit(old[0]))
        change = {a: [] for a in ARMS[2:]}
        case = selections[n, "chain"]
        if n in paths:
            scope = n.rsplit("-", 1)[0]
            if prev != scope:
                index = {key(r): r for r in load(prior / "store" / (scope + ".json"))}
                raw = dict(load(root / "inputs" / (scope + ".json")))
                prev = scope
            p = packets[n]
            parsed = refs(scope, p["question"])
            items = [
                x | {"row": event(index[key(x)]), "words": tokens(x["text"])}
                for x in candidates(scope, p, raw, "split")
            ]
            left, right = [choices(part, q, items, []) for part, q in parsed]
            options = graph(left, right, [])
            assert len(options) == int(case["options"])
            for arm in change:
                change[arm] = [
                    (r["a"]["turn"], r["b"]["turn"])
                    for r in sorted(options, key=lambda r: -r[arm])
                ]
                assert (change[arm][:3] or old) == pairs(arm)
            first, second = [
                stop(q, part, items, group, raw)
                for (part, q), group in zip(parsed, g, strict=True)
            ]
            rank = next(
                (i for i, pair in enumerate(change["chain"], 1) if hit(pair)), 0
            )
            loss = old_hit and not int(case["top_one"])
            cause = (
                "ranking" if rank else "pair" if first == second == "kept" else "filter"
            )
            trace.append(
                {
                    "name": n,
                    "first": first,
                    "second": second,
                    "available": int(bool(options)),
                    "full_date_pair": int(
                        any(
                            supported(r["a"]["row"]) and supported(r["b"]["row"])
                            for r in options
                        )
                    ),
                    "rank": rank,
                    "loss": cause if loss else "",
                    "old": int(old_hit),
                    "new": case["top_one"],
                }
            )
        lists = {"fields": old, "distinct": list(dict.fromkeys(old))} | {
            a: mix(old, z) for a, z in change.items()
        }
        for a, z in lists.items():
            assert len(z) <= 3
            metrics.append(
                {
                    "name": n,
                    "arm": a,
                    "hit": int(any(map(hit, z))),
                    "pairs": " ".join(f"{u}/{v}" for u, v in z),
                }
            )
    assert len(metrics) == 195 * len(arms)
    save(notes / "losses.csv", trace)
    save(notes / "alternatives.csv", metrics)
    summarize(metrics, ["hit"], notes / "mixtures.csv", arms)
    summarize(metrics, ["hit"], notes / "mixture-direct.csv", ["fields", "chain"])
    print(
        "first failures", Counter((x["first"], x["second"]) for x in trace if x["loss"])
    )
    print(
        "losses",
        Counter(x["loss"] for x in trace),
        "available",
        sum(x["available"] for x in trace),
        "dated",
        sum(x["full_date_pair"] for x in trace),
        "any hit",
        sum(bool(x["rank"]) for x in trace),
    )


if __name__ == "__main__":
    diagnose(*map(Path, sys.argv[1:]))
