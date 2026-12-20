"""Project provisional source links into an isolated NornicDB span graph."""

from agreement_cypher import write_batches
from client import DB

CREATE = """UNWIND $batch AS x
MATCH (a:Witness {id:x.a}) MATCH (b:Witness {id:x.b})
CREATE (a)-[:SUGGESTS {trial:x.trial,pos:x.pos,shared:x.shared,fresh:x.fresh}]->(b)"""
READ = """MATCH (a:Witness)-[p:SUGGESTS]->(b:Witness)
WHERE a.report<>b.report AND a.seen <= $cut AND b.seen <= $cut
AND p.fresh >= 1 AND (p.shared >= 1 OR p.fresh >= 2)
RETURN p.trial,p.pos,a.id,b.id,p.shared,p.fresh"""


def eligible(a, b, cut, shared, fresh):
    return (
        a["report"] != b["report"]
        and max(a["seen"], b["seen"]) <= cut
        and fresh >= 1
        and (shared >= 1 or fresh >= 2)
    )


def project(exe, log, nodes, links, cut):
    expected = sorted(
        [
            [x["trial"], x["pos"], x["a"], x["b"], x["shared"], x["fresh"]]
            for x in links
            if eligible(nodes[x["a"]], nodes[x["b"]], cut, x["shared"], x["fresh"])
        ]
    )
    with DB(exe, log) as db:
        db.run("CREATE CONSTRAINT witness_key FOR (w:Witness) REQUIRE w.id IS NODE KEY")
        write_batches(
            db,
            "UNWIND $batch AS x CREATE (:Witness {id:x.id,report:x.report,seen:x.seen,lo:x.lo,hi:x.hi})",
            list(nodes.values()),
        )
        db.run(
            "CREATE CONSTRAINT witness_address FOR (w:Witness) REQUIRE temporal.epoch(w.lo,w.hi) GROUP BY w.report"
        )
        write_batches(db, CREATE, links)
        assert db.run("MATCH ()-[p:SUGGESTS]->() RETURN count(p)") == [[len(links)]]
        rows = sorted(db.run(READ, {"cut": cut}))
        assert rows == expected, (len(rows), len(expected), rows[:2], expected[:2])
    return rows


def smoke(exe, log):
    nodes = {
        i: {"id": i, "report": i // 2, "seen": i // 2, "lo": i * 2, "hi": i * 2 + 2}
        for i in range(6)
    }
    links = [
        {"trial": 0, "pos": i, "a": 0, "b": k, "shared": old, "fresh": new}
        for i, (k, old, new) in enumerate(
            [(1, 2, 2), (2, 1, 1), (3, 0, 2), (4, 1, 1), (3, 0, 1), (2, 3, 0)]
        )
    ]
    assert [r[1] for r in project(exe, log, nodes, links, 1)] == [1, 2]
