"""Post-extraction sensitivity. Perturb a single reported coordinate per case."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from agreement_routes import shortest
from clauses import csv_rows
from event_precision import evidence, verify
from measure import save, sha
from neighbor_trial import proof
from precision_routes import feasible
from specialist_extract import fictional


def trial(s, notes, lab):
    out = lab / "output"
    root = notes / "temporal-precision/results"
    assert sha(out / "routes.csv") == sha(root / "routes.csv")
    reports, spec = fictional(notes / "temporal-agreement")
    roads = spec["minimum_minutes_undirected"]
    dist = shortest(roads)
    graph = defaultdict(set)
    for a, b, _ in roads:
        graph[a].add(b)
        graph[b].add(a)
    received = {r["id"]: int(r["received"]) for r in reports}
    clocks = {
        r["id"]: int(r["minute"])
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    patterns = {
        (r["report"], r["cut"]): r["pattern"]
        for r in csv_rows(out / "sightings.csv")
        if r["arm"] == "fresh"
    }
    anchors = spec["anchors"]
    last = max([x[-1] for x in anchors] + list(received.values()))
    results = []
    tests = []
    checks = []
    for r in csv_rows(out / "routes.csv"):
        if (
            r["arm"] != "range"
            or not int(r["direct"])
            or not r["site"]
            or not int(r["time"])
        ):
            continue
        rid, cut = r["report"], r["cut"]
        t, p = clocks[rid], r["site"]
        variants = []
        if r["precision"] == "1":
            variants.extend(("site", j, t) for j in sorted(graph[p]))
        if r["time"] == "1":
            variants.extend(
                ("clock", p, j) for j in (t - 2, t + 2) if 0 <= j <= received[rid]
            )
        e = evidence(True, True, int(r["time"]), int(r["precision"]), True)
        for field, j, m in variants:
            obs = {
                "e": e,
                "pattern": patterns[rid, cut],
                "minute": m,
                "received": received[rid],
            }
            narrow = None
            for arm in ("narrow", "wide"):
                sites = {j}
                if field == "site" and arm == "wide":
                    sites.update(graph[j])
                tol = 2 if field == "clock" and arm == "wide" else 1
                ids = feasible(
                    obs,
                    anchors,
                    dist,
                    received[rid] if cut == "arrival" else last,
                    sites,
                    tol,
                    checks,
                )
                assert ids is not None
                if arm == "wide":
                    assert narrow is not None and set(narrow).issubset(ids)
                else:
                    narrow = ids
                answer = ids[0] if len(ids) == 1 else 0
                tests.append([False, ids])
                results.append(
                    {
                        "report": rid,
                        "cut": cut,
                        "field": field,
                        "site": j,
                        "minute": m,
                        "arm": arm,
                        "options": " ".join(map(str, ids)),
                        "answer": answer,
                    }
                )
    assert proof("ReportChoice", tests) == [r["answer"] for r in results]
    verify(checks)
    save(out / "offsets.csv", results)


def score(s, notes, lab):
    out = lab / "output"
    assert sha(out / "offsets.csv") == sha(
        notes / "temporal-precision/results/offsets.csv"
    )
    refs = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    counts = defaultdict(Counter)
    for r in csv_rows(out / "offsets.csv"):
        k = refs[r["report"]]
        if k["id"] != k["origin"]:
            continue
        target = k["entity"][1:]
        c = counts[r["field"], r["cut"], r["arm"]]
        c["cases"] += 1
        c["excluded"] += target not in r["options"].split()
        if int(r["answer"]):
            c["correct" if target == r["answer"] else "wrong"] += 1
        else:
            c["ambiguous" if r["options"] else "conflict"] += 1
            c["withheld"] += 1
    cols = [
        "cases",
        "correct",
        "wrong",
        "ambiguous",
        "conflict",
        "unknown",
        "withheld",
        "excluded",
    ]
    save(
        out / "stress-summary.csv",
        [
            {"field": field, "cut": cut, "arm": arm, **{k: c[k] for k in cols}}
            for (field, cut, arm), c in counts.items()
        ],
    )


if __name__ == "__main__":
    {"trial": trial, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
