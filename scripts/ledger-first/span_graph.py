"""Full user-message ingestion before query preparation, in isolated graphs."""

import json
import sys
from itertools import pairwise
from pathlib import Path

from agreement_cypher import write_batches
from choice_ingest import split
from clauses import csv_rows
from client import DB
from measure import save, sha
from reader import digest, load


def walk(nodes, edges):
    if not nodes or len(edges) != len(nodes) - 1:
        raise ValueError("incomplete report chain")
    following = dict(edges)
    ordered = [min(nodes)]
    while ordered[-1] in following:
        nxt = following[ordered[-1]]
        if nxt <= ordered[-1]:
            raise ValueError("report order")
        ordered.append(nxt)
    if ordered != sorted(nodes):
        raise ValueError("disconnected chain")
    return ordered


def project(db, scope, docs):
    records = [{"t": t, "end": t + 1, "scope": scope} for t in sorted(docs)]
    db.run("CREATE CONSTRAINT report_id FOR (r:Report) REQUIRE r.seq IS NODE KEY")
    write_batches(
        db,
        "UNWIND $batch AS x CREATE (:Report {seq:x.t,stop:x.end,scope:x.scope})",
        records,
    )
    db.run(
        "CREATE CONSTRAINT report_epoch FOR (r:Report) REQUIRE temporal.epoch(r.seq,r.stop) GROUP BY r.scope"
    )
    links = [{"a": a, "b": b} for a, b in pairwise(sorted(docs))]
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (a:Report {seq:x.a}) MATCH (b:Report {seq:x.b})
    WHERE a.stop<=b.seq AND a.scope=b.scope CREATE (a)-[:NEXT_REPORT]->(b)""",
        links,
    )
    raw = [
        {
            "t": t,
            "a": x["start"],
            "b": x["end"],
            "body": x["text"],
            "kind": x["role"],
            "blocked": x["blocked"],
            "dates": json.dumps([d[:3] for d in x["dates"]]),
        }
        for t in sorted(docs)
        for x in split(t, docs[t])
    ]
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (r:Report {seq:x.t})
    CREATE (r)-[:CONTAINS]->(:EventSpan {lo:x.a,hi:x.b,body:x.body,kind:x.kind,blocked:x.blocked,dates:x.dates})""",
        raw,
    )
    rows = db.run("""MATCH (r:Report)-[:CONTAINS]->(s:EventSpan)
      RETURN r.seq,s.lo,s.hi,s.body,s.kind,s.blocked,s.dates""")
    edges = db.run("MATCH (a:Report)-[:NEXT_REPORT]->(b:Report) RETURN a.seq,b.seq")
    nodes = db.run("MATCH (a:Report) RETURN a.seq,a.stop,a.scope")
    assert sorted(nodes) == [[t, t + 1, scope] for t in sorted(docs)]
    order = walk([t for t, _, _ in nodes], edges)
    assert sorted(rows) == [list(x.values()) for x in raw]
    result = {str(t): [] for t in order}
    for t, a, b, body, kind, blocked, dates in sorted(rows):
        assert docs[t][a:b] == body and a < b
        result[str(t)].append([a, b, body, kind, blocked, json.loads(dates)])
    return result


def ingest(s, notes, lab):
    out = lab / "graph"
    out.mkdir(exist_ok=True)
    totals = []
    inventory = {
        r["scope"]: r["inputs"]
        for r in csv_rows(notes / "temporal-attention-window/results/inventory.csv")
    }
    assert len(inventory) == 100
    for scope in ["fiction"] + sorted(inventory):
        if scope == "fiction":
            docs = {
                i: r["text"]
                for i, r in enumerate(
                    csv_rows(notes / "temporal-agreement/reports.csv"), 1
                )
            }
            assert len(docs) == 20
        else:
            path = s / "ledger-first-2026-12-17/inputs" / (scope + ".json")
            assert sha(path) == inventory[scope]
            docs = dict(load(path))
        key = digest(list(docs.items()))
        dest = out / (scope + ".json")
        if not dest.exists():
            with DB(lab / "probe", out / (scope + ".log")) as db:
                result = project(db, scope, docs)
            temp = dest.with_suffix(".tmp")
            temp.write_text(json.dumps([key, result], ensure_ascii=False))
            temp.replace(dest)
        check, graph = load(dest)
        assert check == key and list(map(int, graph)) == sorted(docs)
        n = sum(map(len, graph.values()))
        print(scope, len(docs), n, flush=True)
        totals.append(
            {
                "scope": scope,
                "turns": len(docs),
                "spans": n,
                "links": len(docs) - 1,
                "sha": sha(dest),
            }
        )
    assert sum(x["turns"] for x in totals) == 163579
    save(lab / "graphs.csv", totals)


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
