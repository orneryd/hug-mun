"""Post-selection diagnostics only. Never pass these labels back into retrieval."""

import ast
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq
from chain_read import render
from clause_support import value_flags
from clauses import LIMIT, NOTES, csv_rows
from intersection_audit import item, points
from intersection_loop import adjacency, follow
from intersection_replay import relations
from measure import diagnostic, files, save, unpack
from reader import digest, load
from semantic_time import clauses
from shared_replay import adjacent


def summarize(out):
    summary = []
    prior = {item(r): r for r in csv_rows(NOTES / "intersection" / "queries.csv")}
    final = {item(r): r for r in csv_rows(out / "rounds.csv")}
    for r in csv_rows(out / "queries.csv"):
        before = prior.pop(item(r))
        assert all(r[k] == before[k] for k in ("input_hash", "proposal_hash"))
        assert final[item(r)]["round"] == r["rounds"]
    assert not prior and len(final) == 400
    for budget in ("ceiling", "matched"):
        rows = csv_rows(out / (budget + ".csv"))
        for arm in "ADRSNGM":
            group = [r for r in rows if r["arm"] == arm]
            assert len(group) == len({item(r) for r in group}) == 400
            for scope in ("all", "primary"):
                x = [r for r in group if scope == "all" or int(r["primary"])]
                summary.append(
                    {
                        "budget": budget,
                        "arm": arm,
                        "subset": scope,
                        "packets": len(x),
                        "chars": sum(int(r["chars"]) for r in x),
                        "ordering": sum(points(r, "ordering") for r in x),
                        "updates": sum(points(r, "numbers") for r in x),
                    }
                )
    save(out / "summary.csv", summary)
    save(
        out / "meetings.csv",
        [
            {
                "field": k,
                "questions": sum(int(r[k]) > 0 for r in final.values()),
                "hits": sum(int(r[k]) for r in final.values()),
            }
            for k in (
                "time_hops",
                "cause_hops",
                "raw",
                "shared",
                "joint_hops",
                "shared_hops",
                "report",
                "precedes",
                "verified",
            )
        ],
    )


def explain(lab, root, roles, beam, out):
    packets = defaultdict(dict)
    for scope, i, sets in load(lab / "coverage-private.json"):
        packets[scope][i] = sets
    scores = {
        (r["key"], int(r["index"]), r["arm"]): r for r in csv_rows(out / "ceiling.csv")
    }
    edges = relations()
    gains = []
    gaps = []
    potential = []
    screening = []
    src = beam / "sources"
    for split, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            doc = batch.to_pylist()[0]
            scope = f"{split}-{int(doc['conversation_id']):02}"
            turns = list(unpack(doc["chat"]))
            qs = [
                q
                for group in ast.literal_eval(doc["probing_questions"]).values()
                for q in group
            ]
            paths, index = clauses(scope, root)
            obj = load(lab / "stores" / (scope + ".json"))
            arcs = load(roles / "graphs" / (scope + ".json"))["isolated"]["arcs"]
            temporal = edges[scope][0] + [
                (a, b) for kind, a, b in arcs if kind == "PRECEDES"
            ]
            reports = adjacency(obj["reports"])
            order = adjacency(temporal)
            cause = adjacency(edges[scope][1])
            owners = obj["owner"]
            if cause:
                with gzip.open(lab / "stores" / (scope + ".json.gz"), "rt") as store:
                    events = json.load(store)
                for source, target in edges[scope][1]:
                    left, right = events[source], events[target]
                    x, y = left["subject"], right["subject"]
                    binding = (
                        "absent"
                        if not x or not y
                        else "same"
                        if x == y
                        else "different"
                    )
                    accepted = owners.get(target) == source
                    assert accepted == any(k == target for _, k in left["facets"])
                    screening.append(
                        {
                            "scope": scope,
                            "pair": digest([scope, source, target]),
                            "binding": binding,
                            "same_turn": int(left["recorded"] == right["recorded"]),
                            "accepted": int(accepted),
                            "left_happened": int(left["occurrence"] == "happened"),
                            "right_denied": int(right["occurrence"] == "denied"),
                        }
                    )
                del events

            def project(graph, owner=owners):
                return {owner.get(k, k) for k in graph}

            potential.append(
                {
                    "scope": scope,
                    "cause_endpoints": len(cause),
                    "order_raw": len(order.keys() & cause.keys()),
                    "order_projected": len(project(order) & project(cause)),
                    "report_raw": len(reports.keys() & cause.keys()),
                    "report_projected": len(project(reports) & project(cause)),
                }
            )
            for i, sets in packets.pop(scope).items():
                a = scores[scope, i, "A"]
                for arm in ("A", "G", "N", "M"):
                    keys = sets["A"] + ([] if arm == "A" else sets[arm])
                    assert (
                        digest(render(paths, keys))
                        == scores[scope, i, arm]["evidence_sha"]
                    )
                if a["status"] != "valid":
                    continue
                have = set(sets["A"])
                if a["task"] == "event_ordering":
                    g = scores[scope, i, "G"]
                    if a["hit"] == g["hit"]:
                        continue
                    record = {
                        "scope": scope,
                        "index": i,
                        "gained": int(g["hit"]) - int(a["hit"]),
                        "chars_added": int(g["chars"]) - int(a["chars"]),
                    }
                    for kind, graph in (
                        ("reports", reports),
                        ("precedes", order),
                        ("facets", adjacency(owners.items())),
                    ):
                        found = have | (set(sets["G"]) & follow(graph, have))
                        ids = {f"u{paths[k]['Turn']}" for k in found}
                        record[kind] = diagnostic(a["task"], qs[i], turns, ids)[
                            2
                        ] - int(a["hit"])
                    gains.append(record)
                elif a["visible"] == "0":
                    rows = [
                        [paths[k][col] for col in ("Turn", "Offset", "Quote")]
                        for k in sets["A"]
                    ]
                    row = {
                        "scope": scope,
                        "index": i,
                        "unused": LIMIT - int(a["chars"]),
                    }
                    group = {t for t, _, _ in rows}
                    around = follow(adjacent(index), have)
                    for name, positions in (
                        ("neighbors", have | around),
                        ("same_turns", [k for t in group for k in index[t]]),
                        ("parsed", paths),
                    ):
                        extra = [
                            [paths[k][col] for col in ("Turn", "Offset", "Quote")]
                            for k in positions
                        ]
                        flags = value_flags(qs[i], turns, rows, rows, extra)
                        assert flags["fields"] == 0
                        row[name] = flags["all_clauses"]
                        row["full_turns"] = flags["turns"]
                    # Oracle diagnostic only. Is there one affordable missing span?
                    costs = []
                    for t in sorted(group):
                        for k in index[t]:
                            if k in have:
                                continue
                            candidate = rows + [
                                [t, paths[k]["Offset"], paths[k]["Quote"]]
                            ]
                            if value_flags(qs[i], turns, rows, rows, candidate)[
                                "all_clauses"
                            ]:
                                costs.append(
                                    len(render(paths, [*sets["A"], k]))
                                    - int(a["chars"])
                                )
                    row["cheapest_single"] = min(costs, default="")
                    row["single_fits"] = int(
                        bool(costs) and min(costs) <= row["unused"]
                    )
                    gaps.append(row)
    assert not packets and len(potential) == 100
    assert len(screening) == 91
    save(out / "screening.csv", screening)
    save(out / "endpoints.csv", potential)
    save(out / "gains.csv", gains)
    save(out / "gaps.csv", gaps)


if __name__ == "__main__":
    args = list(map(Path, sys.argv[1:]))
    summarize(args[-1])
    explain(*args)
