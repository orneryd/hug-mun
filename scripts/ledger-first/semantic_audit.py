"""Post-retrieval exposure, scheduling simulation, and prediction audit."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from chain_read import fit
from clauses import LIMIT, csv_rows
from measure import save
from reader import digest, load
from semantic_read import ARMS, inputs, retrieve


def reach(work, root, dual, chain, alias, prior, frames, oc, out):
    # Use only the frozen comparison addresses. Never feed counts back to search.
    base = "layered"
    methods = (base, *ARMS)
    address = defaultdict(list)
    for r in csv_rows(work / "previous" / "coverage.csv"):
        if r["arm"] == base:
            address[r["key"]].append(int(r["index"]))
    records = []
    counts = []
    for scope in sorted(address):
        graph = load(work / "graphs" / (scope + ".json"))
        roles = graph["roles"]
        exact = {k for k, v in roles.items() if v == "E"}
        if not roles:
            continue
        data = inputs(scope, root, work, dual, chain, alias, prior, frames, oc)
        queries = load(root / "questions" / (scope + ".json"))
        hits = load(root / "runs" / scope / "result.json")
        frequency = {arm: Counter() for arm in (base, "semantic_joint")}
        for i in address[scope]:
            paths, arms = retrieve(data, hits[i]["96"], queries[i])
            pool = set().union(*arms[base])
            packets = {}
            for arm in methods:
                body, pos, _, _ = fit(paths, arms[arm], len, LIMIT)
                packed = set(pos)
                packets[arm] = packed
                fresh = set().union(*arms[arm]) - pool
                if arm in frequency:
                    frequency[arm].update(packed & roles.keys())
                records.append(
                    {
                        "scope": scope,
                        "index": i,
                        "arm": arm,
                        "new_positions": len(fresh),
                        "new_visible": len(fresh & packed),
                        "added": len(packed - packets[base]),
                        "lost": len(packets[base] - packed),
                        "numeric": len(packed & roles.keys()),
                        "exact": len(packed & exact),
                        "hash": digest(body),
                    }
                )
        for arm, tally in frequency.items():
            for k in range(5):
                selected = {x for x in roles if tally[x] == k}
                counts.append(
                    {
                        "scope": scope,
                        "arm": arm,
                        "questions": k,
                        "claims": len(selected),
                        "exact": len(exact & selected),
                    }
                )
        print(scope, flush=True)
    save(work / "trace.csv", records)
    save(out / "exposure.csv", counts)


def link(c):
    return c if c in ("A", "B", "C") else "-"


def accuracy(pairs):
    return {
        "n": len(pairs),
        "role_correct": sum(a == b for a, b, c, d in pairs),
        "actual_exact": sum(a == "E" for a, b, c, d in pairs),
        "accepted_exact": sum(b == "E" for a, b, c, d in pairs),
        "true_exact": sum(a == b == "E" for a, b, c, d in pairs),
        "expected_link": sum(c != "-" for a, b, c, d in pairs),
        "predicted_link": sum(d != "-" for a, b, c, d in pairs),
        "right_link": sum(c == d != "-" for a, b, c, d in pairs),
        "right_decline": sum(c == d == "-" for a, b, c, d in pairs),
    }


def review(out):
    rows = {r["id"]: r for r in csv_rows(out / "claims.csv")}
    synthetic = csv_rows(out / "controls.csv")
    sample = csv_rows(out / "review.csv")
    assert sorted(rows)[:32] == [r["id"] for r in sample]
    totals = []
    for stage in ("model", "guarded"):
        raw = stage == "model"
        controls = [
            (
                x["expected_role"],
                x["qwen"][0] if raw else x["guarded_role"],
                x["expected_link"],
                link(x["qwen"][1]) if raw else x["guarded_link"],
            )
            for x in synthetic
        ]
        observed = []
        for x in sample:
            r = rows[x["id"]]
            observed.append(
                (
                    x["role"],
                    r["raw"] if raw else r["role"],
                    x["link"],
                    link(r["choice"]) if raw else r["selected"],
                )
            )
        for name, data in [("controls", controls), ("sample", observed)]:
            totals.append({"set": name, "stage": stage, **accuracy(data)})
    save(out / "review-results.csv", totals)


def summarize(work, out):
    trace = {
        (r["scope"], r["index"], r["arm"]): r for r in csv_rows(work / "trace.csv")
    }
    fields = ["new_positions", "new_visible", "added", "lost", "numeric", "exact"]
    group = defaultdict(Counter)
    for r in csv_rows(work / "coverage.csv"):
        arm = r["arm"]
        if arm not in (*ARMS, "layered"):
            continue
        stats = group[arm]
        stats.update(packets=1, chars=int(r["chars"]))
        t = trace.pop((r["key"], r["index"], arm), None)
        if t is not None:
            assert t["hash"] == r["evidence_sha"]
            stats.update({k: int(t[k]) for k in fields})
            stats.update(
                new_reached=int(int(t["new_visible"]) > 0),
                changed=int(int(t["added"]) + int(t["lost"]) > 0),
            )
    assert not trace and all(x["packets"] == 400 for x in group.values())
    save(out / "reach.csv", [{"arm": a, **dict(x)} for a, x in group.items()])
    review(out)


if __name__ == "__main__":
    args = list(map(Path, sys.argv[2:]))
    if sys.argv[1] == "reach":
        reach(*args)
    elif sys.argv[1] == "review":
        review(args[0])
    else:
        assert sys.argv[1] == "summarize"
        summarize(*args)
