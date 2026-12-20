"""Check assertion provenance and date edges in a fresh embedded NornicDB."""

import sys
from pathlib import Path

from agreement_cypher import write_batches
from choice_chain import chain
from client import DB
from measure import save
from reader import digest, load


def project(lab, hook=None):
    original = load(lab / "ledger.json")
    turns = []
    records = []
    stamps = []
    for scope, group in original.items():
        for turn, items in group.items():
            key = len(turns) + 1
            turns.append({"id": key, "scope": scope, "turn": turn})
            for x in items:
                uid = len(records) + 1
                records.append(
                    {
                        "parent": key,
                        "id": uid,
                        "lo": x["start"],
                        "hi": x["end"],
                        "body": x["text"],
                        "blocked": x["blocked"],
                        "kind": x["role"],
                    }
                )
                for y, m, d, a, b in x["dates"]:
                    stamps.append(
                        {"parent": uid, "y": y, "m": m, "d": d, "lo": a, "hi": b}
                    )
    with DB(lab / "probe", lab / "db.log") as db:
        for name in ("Turn", "Assertion"):
            db.run(
                f"CREATE CONSTRAINT key_{name} FOR (a:{name}) REQUIRE a.uid IS NODE KEY"
            )
        write_batches(
            db,
            "UNWIND $batch AS x CREATE (:Turn {uid:x.id,scope:x.scope,source:x.turn})",
            turns,
        )
        print("turns", len(turns))
        write_batches(
            db,
            """UNWIND $batch AS x MATCH (t:Turn {uid:x.parent})
          CREATE (t)-[:CONTAINS]->(:Assertion {uid:x.id,lo:x.lo,hi:x.hi,body:x.body,blocked:x.blocked,kind:x.kind})""",
            records,
        )
        print("assertions", len(records))
        write_batches(
            db,
            """UNWIND $batch AS x MATCH (a:Assertion {uid:x.parent})
          CREATE (a)-[:MENTIONS_DATE]->(:CivilDate {y:x.y,m:x.m,d:x.d,lo:x.lo,hi:x.hi})""",
            stamps,
        )
        print("dates", len(stamps))
        groups = {k: {t: [] for t in g} for k, g in original.items()}
        found = {}
        for (
            scope,
            t,
            i,
            lo,
            hi,
            text,
            blocked,
            kind,
        ) in db.run("""MATCH (t:Turn)-[:CONTAINS]->(a:Assertion)
          RETURN t.scope,t.source,a.uid,a.lo,a.hi,a.body,a.blocked,a.kind"""):
            assert i not in found
            x = {
                "turn": t if scope == "fiction" else int(t),
                "start": lo,
                "end": hi,
                "text": text,
                "blocked": blocked,
                "role": kind,
                "dates": [],
            }
            groups[scope][t].append(x)
            found[i] = x
        assert len(found) == len(records)
        for (
            i,
            y,
            m,
            d,
            lo,
            hi,
        ) in db.run("""MATCH (a:Assertion)-[:MENTIONS_DATE]->(c:CivilDate)
          RETURN a.uid,c.y,c.m,c.d,c.lo,c.hi"""):
            found[i]["dates"].append([y, m, d, lo, hi])
        chain(db, lab, original)
        if hook is not None:
            hook(db, original)
    for group in groups.values():
        for items in group.values():
            items.sort(key=lambda a: a["start"])
            for x in items:
                x["dates"].sort(key=lambda d: d[3])
    assert groups == original
    save(
        lab / "graph.csv",
        [
            {
                "turns": len(turns),
                "assertions": len(records),
                "dates": len(stamps),
                "ledger": digest(groups),
            }
        ],
    )


if __name__ == "__main__":
    project(Path(sys.argv[1]))
