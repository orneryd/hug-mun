"""Count paths on the matched questions and sample additional steps without grades."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from chain_ingest import key
from clauses import csv_rows
from entity_check import CHANNELS
from entity_read import expansions
from measure import save
from reader import digest, load


def audit(work, root, out):
    selected = defaultdict(set)
    for r in csv_rows(work / "previous" / "coverage.csv"):
        if r["arm"] == "isolated_combined":
            selected[r["key"]].add(int(r["index"]))
    assert sum(map(len, selected.values())) == 400
    counts = defaultdict(Counter)
    pool = defaultdict(dict)
    for scope, indices in selected.items():
        hits = load(root / "runs" / scope / "result.json")
        rankings = load(work / "verified" / (scope + ".json"))
        for i in sorted(indices):
            seeds = {key(x[0], x[1]) for x in hits[i]["96"]}
            row = rankings[i]
            for channel in CHANNELS:
                groups = expansions(row, channel)
                for head, trail in (("latest", "timeline"), ("recent", "mentions")):
                    c = counts[channel, trail]
                    c["questions"] += 1
                    c["reached"] += bool(groups[head])
                    c["older"] += bool(groups[trail] - groups[head])
                    c["outside_direct"] += bool(groups[trail] - groups[head] - seeds)
            for t in row["Hybrid"]:
                for field, positions in row["paths"][t].items():
                    for pos in positions[1:]:
                        if pos not in seeds:
                            h = digest([scope, field, positions[0], pos])
                            pool["mentions" if field == "report" else "timeline"][h] = (
                                scope,
                                field,
                                positions[0],
                                pos,
                            )
    save(
        out / "reach.csv",
        [{"channel": k, "arm": arm, **c} for (k, arm), c in counts.items()],
    )
    samples = {}
    for arm, group in pool.items():
        for h in sorted(group)[:8]:
            scope, field, a, b = group[h]
            data = load(work / "inputs" / (scope + ".json"))
            quotes = {
                key(m["turn"], e["offset"]): e["quote"]
                for m in data["messages"]
                for e in m["events"]
            }
            samples[h] = [arm, field, quotes[a], quotes[b]]
    (work / "sample.json").write_text(json.dumps(samples))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
