"""Missing fields among rejected, reference-compatible assertions. Diagnostic only."""

import sys
from collections import defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from independent_gate import calendar, record
from measure import save
from parallel_search import passage
from reader import load
from resolve_audit import labels


def run(s, out):
    queries = {
        n: (groups, reference(q))
        for n, q, _, groups in labels(s / "beam-full-2026-12-17")
        if groups
    }
    pools = {
        r["name"]: set(map(int, r["turns"].split()))
        for r in csv_rows(out / "retrieval.csv")
        if r["arm"] == "parallel"
    }
    rows = []
    scope = None
    for r in csv_rows(out / "audit.csv"):
        if r["stored"] != "1" or r["retained"] == "1":
            continue
        name = r["name"]
        key = name.rsplit("-", 1)[0]
        if scope != key:
            scope = key
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
            index = defaultdict(list)
            for x in load(s / "temporal-fields-v1/store" / (scope + ".json")):
                if x["day"]:
                    index[x["turn"]].append(x)
        side = "ab".index(r["side"])
        groups, points = queries[name]
        hits = []
        for t in sorted(pools[name] & groups[side]):
            for x in index[t]:
                text = raw[t][x["lo"] : x["hi"]]
                if compatible(list(calendar(x)), points[side]) and text in passage(
                    raw[t]
                ):
                    assert record(x, text, strict=True) is None
                    hits.append(x)
        assert hits
        rows.append(
            {
                "name": name,
                "side": r["side"],
                "matches": len(hits),
                **{
                    "no_" + k: int(not any(x[k] for x in hits))
                    for k in ("safe", "actor", "action", "occurred", "plan", "year")
                },
                "no_on": int(not any(x["relation"] == "on" for x in hits)),
                "no_actor_action": int(
                    not any(x["actor"] and x["action"] for x in hits)
                ),
            }
        )
    save(out / "rejections.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
