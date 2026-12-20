"""Create a secondary graph only for ambiguous assertions and report clocks."""

import json
import sys
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from date_links import Link, links
from field_retain import mentions
from measure import save, sha
from reader import digest, load
from specialist_extract import fictional


def project(prior, lab, statements):
    rows = []
    for i, (_, text, fields) in enumerate(statements):
        for j, r in enumerate(fields):
            assert 0 <= r.lo <= r.a < r.b <= r.hi <= len(text)
            assert j == 0 or fields[j - 1].hi <= r.lo
            rows.append({"uid": i + 1, "seq": j + 1, **r._asdict()})
    with DB(prior / "probe", lab / "links.log") as db:
        db.run(
            "CREATE CONSTRAINT span_uid FOR (s:SourceSpan) REQUIRE s.uid IS NODE KEY"
        )
        write_batches(
            db,
            "UNWIND $batch AS x CREATE (:SourceSpan {uid:x.uid,scope:x.scope,source:x.source,lo:x.lo,hi:x.hi})",
            [
                {"uid": i + 1, "scope": k[0], "source": k[1], "lo": k[2], "hi": k[3]}
                for i, (k, _, _) in enumerate(statements)
            ],
        )
        write_batches(
            db,
            """UNWIND $batch AS x MATCH (s:SourceSpan {uid:x.uid})
            WHERE x.lo<=x.a AND x.a<x.b AND x.b<=x.hi AND x.hi<=s.hi-s.lo
            CREATE (s)-[:CONTAINS]->(a:ActionSpan {seq:x.seq,lo:x.lo,hi:x.hi})
            CREATE (a)-[:HAS_TIME {kind:x.kind,phase:x.phase,caution:x.risk}]->(:TimeSpan {lo:x.a,hi:x.b})""",
            rows,
        )
        got = db.run("""MATCH (s:SourceSpan)-[:CONTAINS]->(a:ActionSpan)-[r:HAS_TIME]->(t:TimeSpan)
             RETURN s.uid,a.seq,a.lo,a.hi,t.lo,t.hi,r.kind,r.phase,r.caution,s.scope,s.source,s.lo,s.hi""")
    recovered = {k: [] for k, _, _ in statements}
    assert len(got) == len(rows)
    for line in sorted(got):
        i, j, *rest = line
        key = tuple(rest[-4:])
        assert key == statements[i - 1][0] and len(recovered[key]) + 1 == j
        recovered[key].append(Link(*rest[:-4]))
    assert recovered == {k: v for k, _, v in statements}
    return recovered


def build(s, notes, prior, lab):
    statements = []
    inventory = {
        x["scope"]: x["inputs"]
        for x in csv_rows(notes / "temporal-attention-window/results/inventory.csv")
    }
    counts = []
    for row in csv_rows(notes / "temporal-event-spans/graphs.csv"):
        scope = row["scope"]
        if scope == "fiction":
            continue
        path = prior / "graph" / (scope + ".json")
        orig = s / "ledger-first-2026-12-17/inputs" / path.name
        assert sha(orig) == inventory.pop(scope) and sha(path) == row["sha"]
        docs = dict(load(orig))
        key, graph = load(path)
        assert key == digest(list(docs.items()))
        multi = []
        for turn, spans in graph.items():
            text = docs[int(turn)]
            for lo, hi, body, _, blocked, dates in spans:
                if len(dates) < 2:
                    continue
                assert body == text[lo:hi]
                assert dates == [[y, m, d] for _, _, m, d, y in mentions(body)]
                fields = links(body, blocked, text[:lo])
                assert len(fields) == len(dates)
                multi.append(((scope, int(turn), lo, hi), body, fields))
        statements.extend(multi)
        counts.append(
            {
                "scope": scope,
                "statements": len(multi),
                "links": sum(len(g) for _, _, g in multi),
            }
        )
    assert len(counts) == 100 and not inventory
    reports, _ = fictional(notes / "temporal-agreement")
    for r in reports:
        body = r["text"]
        statements.append(
            (("fiction", int(r["id"][1:]), 0, len(body)), body, links(body, clock=True))
        )
    assert len(reports) == 20
    counts.append(
        {
            "scope": "fiction",
            "statements": 20,
            "links": sum(len(g) for _, _, g in statements[-20:]),
        }
    )
    out = project(prior, lab, statements)
    (lab / "links.json").write_text(json.dumps([[*k, v] for k, v in out.items()]))
    save(lab / "graphs.csv", counts)
    print(len(out), "source spans", sum(map(len, out.values())), "time links")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
