"""Joint travel histories for fictional observations only. No case key is read here."""

import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from agreement_cypher import write_batches
from agreement_routes import decode, shortest
from clauses import csv_rows
from client import DB
from measure import save, sha
from operation_router_more import order
from reader import load
from reopen_source_graph import STUDY as PREVIOUS
from specialist_extract import fictional


def domains(items, anchors, roads, cut):
    tracks = defaultdict(list)
    for v, tag, p, t, seen in anchors:
        if seen <= cut:
            tracks[v].append((p, t, tag))
    out = {}
    for i, r in items.items():
        if r["received"] > cut:
            continue
        out[i] = []
        for v, track in sorted(tracks.items()):
            miss = int(
                any(
                    x != "?" and x != y
                    for x, y in zip(r["pattern"], track[0][2], strict=True)
                )
            )
            for u in range(r["lo"], r["hi"] + 1):
                if all(roads[r["place"], p] <= abs(u - t) for p, t, _ in track):
                    out[i].append((v, u, miss))
    return out


def conflicts(items, roads, base, lab):
    """Have Cypher find impossible same-vehicle hops for all reported clock alternatives."""
    values = []
    for i, j in combinations(items, 2):
        a, b = items[i], items[j]
        for u in range(a["lo"], a["hi"] + 1):
            for v in range(b["lo"], b["hi"] + 1):
                values.append(
                    {"i": i, "j": j, "u": u, "v": v, "d": roads[a["place"], b["place"]]}
                )
    with DB(base / "probe", lab / "travel.log") as db:
        write_batches(
            db,
            """UNWIND $batch AS z CREATE (:ProposedTime {source:z.i,t:z.u})
          -[:NEEDS {minutes:z.d}]->(:ProposedTime {source:z.j,t:z.v})""",
            values,
        )
        got = db.run("""MATCH (a:ProposedTime)-[r:NEEDS]->(b:ProposedTime)
        WHERE abs(a.t-b.t)<r.minutes RETURN a.source,b.source,a.t,b.t""")
    assert sorted(got) == sorted(
        [x["i"], x["j"], x["u"], x["v"]]
        for x in values
        if abs(x["u"] - x["v"]) < x["d"]
    )
    return {tuple(row) for row in got}


def worlds(pool, bad, cap):
    """Enumerate every assignment satisfying the mismatch budget, with early pruning."""
    keys = sorted(pool, key=lambda i: (len(pool[i]), i))
    chosen = {}

    def search(j, room):
        if j == len(keys):
            yield chosen.copy()
            return
        i = keys[j]
        for v, t, cost in pool[i]:
            if cost > room:
                continue
            if any(
                v == w and ((i, k, t, u) in bad or (k, i, u, t) in bad)
                for k, (w, u, _) in chosen.items()
            ):
                continue
            chosen[i] = (v, t, cost)
            yield from search(j + 1, room - cost)
            del chosen[i]

    yield from search(0, cap)


def consensus(values):
    return next(iter(values)) if len(values) == 1 else "U"


def compare(t, u):
    return int(t > u) - int(t < u)


def summarize(pool, bad, extra):
    for cap in range(len(pool) + 1):
        if next(worlds(pool, bad, cap), None) is not None:
            break
    else:
        return None, 0, {}, {}
    options = defaultdict(set)
    orders = defaultdict(set)
    n = 0
    for x in worlds(pool, bad, cap + extra):
        n += 1
        for k, value in x.items():
            options[k].add(value)
        for i, j in combinations(sorted(x), 2):
            orders[i, j].add(compare(x[i][1], x[j][1]))
    return cap, n, options, orders


def inputs(notes, lab):
    directory = notes / "temporal-agreement"
    reports, spec = fictional(directory)
    roads = shortest(spec["minimum_minutes_undirected"])
    ranges = {
        (r["report"], r["cut"]): r
        for r in csv_rows(notes / PREVIOUS / "ranges.csv")
        if r["mode"] == "incident"
    }
    proposed = csv_rows(directory / "proposals.csv")
    windows = load(lab / "index.json")["fiction"]
    merged = list(dict.fromkeys(i for w in windows for i in w))
    assert merged == list(range(len(reports)))
    items = {}
    for i in merged:
        row = decode(reports[i], proposed[i], spec["places"])
        if row["id"] != row["origin"]:
            continue
        previous = ranges[row["id"], "arrival"]
        assert (previous["lo"], previous["hi"]) == tuple(
            ranges[row["id"], "final"][k] for k in ("lo", "hi")
        )
        items[i] = row | {
            "received": int(row["received"]),
            "lo": int(previous["lo"]),
            "hi": int(previous["hi"]),
        }
    assert len(items) == 18 and sum(len(x["text"]) + 16 for x in reports) <= 16000
    return items, spec, roads, reports


def run(notes, base, lab):
    items, spec, roads, _ = inputs(notes, lab)
    bad = conflicts(items, roads, base, lab)
    final = max(
        [x[-1] for x in spec["anchors"]] + [r["received"] for r in items.values()]
    )
    outcomes = []
    pairs = []
    history = []
    checks = []
    for stage in ("arrival", "final"):
        for mode in ("independent", "joint", "extra"):
            own = {}
            later = {}
            cuts = (
                sorted({x["received"] for x in items.values()})
                if stage == "arrival"
                else [final]
            )
            for cut in cuts:
                pool = domains(items, spec["anchors"], roads, cut)
                if mode == "independent":
                    opts = {i: [x for x in xs if x[2] == 0] for i, xs in pool.items()}
                    orders = {}
                else:
                    cap, n, opts, orders = summarize(pool, bad, int(mode == "extra"))
                    history.append(
                        {
                            "stage": stage,
                            "mode": mode,
                            "cut": cut,
                            "visible": len(pool),
                            "minimum": cap if cap is not None else "U",
                            "worlds": n,
                        }
                    )
                for i in pool:
                    if stage == "arrival" and items[i]["received"] != cut:
                        continue
                    xs = opts.get(i, [])
                    vs = {v for v, _, _ in xs}
                    ts = {t for _, t, _ in xs}
                    own[i] = (min(ts), max(ts)) if ts else None
                    checks.append(
                        [
                            sorted(int(v[1:]) for v in vs),
                            int(consensus(vs)[1:]) if len(vs) == 1 else 0,
                        ]
                    )
                    outcomes.append(
                        {
                            "stage": stage,
                            "mode": mode,
                            "report": items[i]["id"],
                            "vehicles": " ".join(sorted(vs)),
                            "pick": consensus(vs),
                            "times": " ".join(map(str, sorted(ts))),
                            "clock": consensus(ts),
                        }
                    )
                for i, j in combinations(sorted(pool), 2):
                    if (
                        stage == "final"
                        or max(items[k]["received"] for k in (i, j)) == cut
                    ):
                        later[i, j] = consensus(orders.get((i, j), set()))
            for i, j in combinations(items, 2):
                answer = order(own[i], own[j])
                pairs.append(
                    {
                        "stage": stage,
                        "mode": mode,
                        "a": items[i]["id"],
                        "b": items[j]["id"],
                        "answer": answer,
                        "later": later[i, j] if mode != "independent" else answer,
                    }
                )
    save(lab / "tracks.csv", outcomes)
    save(lab / "pairs.csv", pairs)
    save(lab / "histories.csv", history)
    (lab / "consensus.jsonl").write_text("".join(json.dumps(x) + "\n" for x in checks))
    save(
        lab / "tracks-seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("tracks.csv", "pairs.csv", "histories.csv", "consensus.jsonl")
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
