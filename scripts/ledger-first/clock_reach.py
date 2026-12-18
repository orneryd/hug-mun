"""Post hoc diagnostic. Where can changing edge direction affect a packet?"""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from chain_ingest import key
from clauses import csv_rows
from clock_read import KINDS
from measure import save
from reader import load


def reach(work, root, out, *, kinds=KINDS):
    checks = defaultdict(Counter)
    bases = {}
    for row in csv_rows(work / "coverage.csv"):
        bases.setdefault((row["key"], int(row["index"])), {})[row["arm"]] = row
    assert len(bases) == 400
    for path in sorted((work / "graphs").glob("*.json")):
        scope = path.stem
        results = load(root / "runs" / scope / "result.json")
        for group, graph in load(path).items():
            assert group in kinds
            steps = {(a, b) for k, a, b in graph["arcs"] if k == "PRECEDES"}
            reports = {tuple(e) for e in graph["report"]}
            counts = checks[group, "graph"]
            counts["conversations"] += 1
            counts["with_links"] += bool(steps)
            counts["event_steps"] += len(steps)
            counts["different_direction_or_peer"] += len(steps - reports)
            counts["new_pairs"] += len(
                {frozenset(x) for x in steps} - {frozenset(x) for x in reports}
            )
            for i, result in enumerate(results):
                if (scope, i) not in bases:
                    continue
                row = bases[scope, i]
                ref = row["together_history"]
                counts = checks[group, ref["task"]]
                counts["questions"] += 1
                seeds = {key(r[0], r[1]) for r in result["96"]}
                turns = {s.split(".")[0] for s in seeds}
                counts["hit_turn"] += any(
                    a.split(".")[0] in turns for e in steps for a in e
                )
                counts["hit_clause"] += any(a in seeds for e in steps for a in e)

                def additions(edges, direct=seeds):
                    return {
                        b
                        for e in edges
                        for a, b in (e, e[::-1])
                        if a in direct and b not in direct
                    }

                counts["peer_outside_direct"] += bool(additions(steps))
                counts["change_in_peers_vs_report"] += additions(steps) != additions(
                    reports
                )
                counts["packet_change_vs_report"] += (
                    row[group + "_day"]["evidence_sha"]
                    != row[group + "_report"]["evidence_sha"]
                )
                counts["packet_change_vs_base"] += (
                    row[group + "_day"]["evidence_sha"] != ref["evidence_sha"]
                )
    for name in ("graph", "event_ordering", "knowledge_update"):
        save(
            out / (name + "-reach.csv"), [{"kind": k, **checks[k, name]} for k in kinds]
        )


if __name__ == "__main__":
    reach(*map(Path, sys.argv[1:]))
