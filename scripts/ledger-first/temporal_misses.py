"""Post hoc attribution of missing source groups. Reads annotations after packet freeze."""

import ast
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from measure import files, group_sources, save, unpack
from reader import load
from temporal_packets import CHANNELS


def audit(lab, base, hybrid, arms):
    totals = Counter()
    src = base / "sources"
    coverage = {(r["name"], r["arm"]): r for r in csv_rows(lab / "coverage.csv")}
    traces = {
        a: (
            {p["Scope"]: p["Nodes"] for p in load(lab / a / "panel.json")},
            load(lab / a / "live-hits.json"),
            load(lab / a / "packets.json"),
        )
        for a in arms
    }
    result = []
    exposure = []
    for size, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            raw = batch.to_pylist()[0]
            key = f"{size}-{int(raw['conversation_id']):02}"
            turns = list(unpack(raw["chat"]))
            questions = ast.literal_eval(raw["probing_questions"])["temporal_reasoning"]
            ranks = load(hybrid / "data" / key / "rankings.json")
            for i, q in enumerate(questions):
                name = f"{key}-{i + 1}"
                targets = group_sources(q, turns)
                for arm in arms:
                    r = coverage.pop((name, arm))
                    if r["status"] != "valid":
                        continue
                    groups = [{int(s[1:]) for opts in g for s in opts} for g in targets]
                    chains, hits, packets = traces[arm]
                    slots = chains[key]
                    direct = {int(x[1:]) for x in ranks[18 + i][CHANNELS[-1]]}
                    channels = {int(x[1:]) for c in CHANNELS for x in ranks[18 + i][c]}
                    expanded = {
                        slots[int(h["Source"])]["report"]
                        for row in hits[key][3 * i : 3 * i + 3]
                        for h in row
                    }
                    in_graph = {n["report"] for n in slots}
                    ids = set(packets[name]["ids"])
                    assert ids <= direct | expanded
                    roles = load(lab / arm / (key + ".json"))
                    pool = {v["turn"] for v in roles if v["review"]}
                    revised = {v["turn"] for v in roles if v["default"] != v["role"]}
                    exposure.append(
                        {
                            "name": name,
                            "arm": arm,
                            "groups": len(groups),
                            "dated_groups": sum(
                                bool(g & {v["turn"] for v in roles}) for g in groups
                            ),
                            "pool_groups": sum(bool(g & pool) for g in groups),
                            "changed_groups": sum(bool(g & revised) for g in groups),
                            "revised_in_packet": int(
                                any(g & revised & ids for g in groups)
                            ),
                            "selection_diff": int(
                                ids != set(traces["rules"][2][name]["ids"])
                            ),
                            "text_diff": int(
                                packets[name]["evidence"]
                                != traces["rules"][2][name]["evidence"]
                            ),
                        }
                    )
                    absent = [g for g in groups if not g & ids]
                    assert bool(absent) == (r["complete"] == "0")
                    if not absent:
                        continue
                    # Disjoint, question-level upper bounds. No labels enter retrieval.
                    if all(g & (direct | expanded) for g in absent):
                        cause = "packing"
                    elif all(g & (channels | expanded) for g in absent):
                        cause = "other_channel"
                    elif all(g & (channels | in_graph) for g in absent):
                        cause = "unreached_node"
                    else:
                        cause = "outside_channels_and_graph"
                    totals[arm, cause] += 1
                    result.append(
                        {
                            "arm": arm,
                            "name": name,
                            "missing_groups": len(absent),
                            "first_sufficient_pool": cause,
                        }
                    )
    assert not coverage
    save(lab / "misses.csv", result)
    save(lab / "exposure.csv", exposure)
    print(totals)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:4]), sys.argv[4:])
