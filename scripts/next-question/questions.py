"""Ask only about fields that distinguish possible assignments at this cutoff."""

import json
import sys
from itertools import combinations
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from identity_slots_dates import verify
from measure import save, sha
from reader import load

INSERT = """UNWIND $batch AS z
CREATE (:ObservationPair {scope:z.scope, pairID:z.pairID, cut:z.cut})
-[:COMPARES {a:z.a,b:z.b,knownAt:z.received}]->(:Field {pos:z.pos})"""
QUERY = """MATCH (p:ObservationPair)-[e:COMPARES]->(f:Field)
WHERE e.knownAt <= p.cut AND e.a <> '?' AND e.b <> '?' AND e.a <> e.b
RETURN p.scope,p.pairID,f.pos"""


def minimum(blocks, depth):
    if depth < 1:
        raise ValueError("positive depth required")
    if not blocks:
        return ()
    if any(len(row) < depth for row in blocks):
        return None
    eligible = sorted(set.union(*blocks))
    for n in range(depth, len(eligible) + 1):
        for fields in combinations(eligible, n):
            if all(len(row.intersection(fields)) >= depth for row in blocks):
                return fields
    return None


def solve(cases, native, out):
    cells = []
    plans = {}
    for scope, cut, fields, alternatives in cases:
        if not alternatives or scope in plans:
            raise ValueError("invalid hypothesis set")
        blocks = []
        for i, (x, y) in enumerate(combinations(alternatives, 2)):
            blocks.append(set())
            for f in fields:
                a, b = x[f], y[f]
                cells.append(
                    {
                        "scope": scope,
                        "cut": cut,
                        "pos": f,
                        "pairID": i,
                        "a": a[0],
                        "b": b[0],
                        "received": max(a[1], b[1]),
                    }
                )
        plans[scope] = blocks
    with DB(native / "probe", out / "fields.log") as db:
        write_batches(db, INSERT, cells)
        rows = db.run(QUERY)
    expected = [
        [c["scope"], c["pairID"], c["pos"]]
        for c in cells
        if c["received"] <= c["cut"]
        and c["a"] != c["b"]
        and "?" not in (c["a"], c["b"])
    ]
    assert sorted(rows) == sorted(expected)
    for scope, j, pos in rows:
        plans[scope][j].add(pos)
    return plans


def run(notes, prior, native, out):
    verify(notes, prior, "identity-seal.csv", "clarify")
    verify(notes, prior / "vehiclesRun", "revision-seal.csv", "revision-groups")
    timeline = load(prior / "vehiclesRun/revisions.json")
    entries = {
        r["id"]: r
        for p in timeline["revisions"]
        if p["change"] == "receipt"
        for r in p["members"]
    }
    refs = load(notes / "temporal-agreement/map.json")["anchors"]
    raw = csv_rows(prior / "identities.csv")
    cases = []
    for r in raw:
        subject = r["subject"]
        cut = int(r["cut"])
        entry = entries[subject]
        assert entry["received"] <= cut
        fields = [j for j, c in enumerate(entry["pattern"], 1) if c == "?"]
        options = []
        for vehicle in r["possible"].split():
            readings = [
                (tag, received)
                for v, tag, _, _, received in refs
                if v == vehicle and received <= cut
            ]
            assert readings and len({t for t, _ in readings}) == 1
            tag, received = min(readings, key=lambda pair: pair[1])
            options.append({j: (tag[j - 1], received) for j in fields})
        cases.append((r["stage"] + "-" + subject, cut, fields, options))
    # Check unknown and later-only values on the same query path.
    probes = [("before", 6), ("after", 7)]
    for scope, cut in probes:
        cases.append(
            (
                scope,
                cut,
                [1, 2, 3],
                [
                    {1: ("a", 1), 2: ("?", 0), 3: ("b", 0)},
                    {1: ("c", 7), 2: ("x", 2), 3: ("a", 4)},
                ],
            )
        )
    plans = solve(cases, native, out)
    assert plans.pop("before") == [{3}] and plans.pop("after") == [{1, 3}]
    decisions = []
    prompts = []
    for r, (scope, cut, _, options) in zip(raw, cases[:-2], strict=True):
        blocks = plans[scope]
        one = minimum(blocks, 1)
        two = minimum(blocks, 2)
        decisions.append(
            {
                "scope": scope,
                "cut": cut,
                "hypotheses": len(options),
                "pairs": len(blocks),
                "single": str(one),
                "guarded": str(two),
            }
        )
        if two:
            prompts.append(
                {
                    "id": scope,
                    "cut": cut,
                    "report": timeline["sources"][r["subject"]],
                    "positions": list(two),
                }
            )
    assert len(decisions) == 90 and len(prompts) == 19
    for a, b in combinations(range(1, 6), 2):
        prompts.append(
            {
                "id": f"control-{a}{b}",
                "cut": 0,
                "report": "A vehicle was reported. Its plate has five characters.",
                "positions": [a, b],
            }
        )
    save(out / "decisions.csv", decisions)
    (out / "tasks.json").write_text(json.dumps(prompts, sort_keys=True))
    save(
        out / "task-seal.csv",
        [{"file": f, "sha256": sha(out / f)} for f in ("decisions.csv", "tasks.json")],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
