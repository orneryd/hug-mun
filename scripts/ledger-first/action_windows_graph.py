"""Window membership on top of the sealed report chain. Ordinals are report positions."""

import json
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from measure import save, sha
from reader import load
from span_graph import walk

STUDY = "temporal-action-windows"


def blocks(size):
    return [(i, min(i + 8, size), (i // 4) % 2) for i in range(0, size, 4)]


def ingest(db, turns):
    windows = blocks(len(turns))
    assert turns and sorted(set(turns)) == turns
    db.run("CREATE CONSTRAINT window_id FOR (w:ReportWindow) REQUIRE w.lo IS NODE KEY")
    db.run("CREATE CONSTRAINT point_id FOR (p:ReportPoint) REQUIRE p.pos IS NODE KEY")
    write_batches(
        db,
        "UNWIND $batch AS x CREATE (:ReportPoint {pos:x.pos,seq:x.seq})",
        [{"pos": i, "seq": t} for i, t in enumerate(turns)],
    )
    write_batches(
        db,
        "UNWIND $batch AS x CREATE (:ReportWindow {lo:x.lo,hi:x.hi,lane:x.lane})",
        [{"lo": a, "hi": b, "lane": c} for a, b, c in windows],
    )
    db.run(
        "CREATE CONSTRAINT window_epoch FOR (w:ReportWindow) REQUIRE temporal.epoch(w.lo,w.hi) GROUP BY w.lane"
    )
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (a:ReportWindow {lo:x.a}) MATCH (b:ReportWindow {lo:x.b})
    WHERE a.lo<b.lo AND b.lo<a.hi AND a.lane<>b.lane CREATE (a)-[:OVERLAPS]->(b)""",
        [{"a": a[0], "b": b[0]} for a, b in pairwise(windows)],
    )
    edges = db.run(
        "MATCH (a:ReportWindow)-[:OVERLAPS]->(b:ReportWindow) RETURN a.lo,b.lo"
    )
    chain = walk([w[0] for w in windows], edges)
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (w:ReportWindow {lo:x.start}) MATCH (p:ReportPoint {pos:x.pos})
      WHERE w.lo<=p.pos AND p.pos<w.hi CREATE (w)-[:INCLUDES]->(p)""",
        [{"start": a, "pos": i} for a, b, _ in windows for i in range(a, b)],
    )
    actual = sorted(
        db.run("""MATCH (w:ReportWindow)-[:INCLUDES]->(p:ReportPoint)
    RETURN w.lo,w.hi,w.lane,p.pos,p.seq""")
    )
    assert actual == [
        [a, b, c, i, turns[i]] for a, b, c in windows for i in range(a, b)
    ]
    spans = {a: [] for a in chain}
    for a, b, c, i, t in actual:
        spans[a].append(i)
    return list(spans.values()), len(edges)


def run(notes, base, lab):
    frozen = csv_rows(notes / "temporal-event-spans/graphs.csv")
    index = {}
    counts = []
    checks = []
    for r in frozen:
        scope = r["scope"]
        file = base / "graph" / (scope + ".json")
        assert sha(file) == r["sha"]
        turns = list(map(int, load(file)[1]))
        with DB(base / "probe", lab / (scope + ".log")) as db:
            data, edges = ingest(db, turns)
        visits = Counter(t for w in data for t in w)
        assert sorted(visits) == list(range(len(turns))) and max(visits.values()) <= 2
        index[scope] = data
        counts.append(
            {
                "scope": scope,
                "reports": len(turns),
                "windows": len(data),
                "overlaps": edges,
                "visits": sum(visits.values()),
                "repeats": sum(visits.values()) - len(turns),
            }
        )
        checks.append([len(turns), data])
    (lab / "index.json").write_text(json.dumps(index, separators=(",", ":")))
    (lab / "windows.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in checks)
    )
    save(lab / "graph.csv", counts)
    print(
        len(counts),
        "scopes",
        sum(r["visits"] for r in counts),
        "memberships",
        flush=True,
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
