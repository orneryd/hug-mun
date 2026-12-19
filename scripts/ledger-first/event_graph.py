"""Reversible links between provisional event nodes and immutable local evidence."""

from client import DB
from event_evidence import identity
from measure import save
from speech_roles import project

INSERT = """UNWIND $batch AS b MATCH (e:Episode {eid:b.event})
CREATE (v:Evidence {uid:b.uid, role:b.role, stamp:b.stamp, since:b.since})-[:SUPPORTS]->(e)"""
READ = """MATCH (v:Evidence)-[:SUPPORTS]->(e:Episode)
WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
RETURN v.uid,e.eid,v.role,v.stamp,v.since"""


def graph(lab, records, *, identify=identity, enrich=None):
    spans = {}
    index = {}
    rows = []
    for r in sorted(records, key=lambda r: (r["scope"], r["turn"], r["uid"])):
        uid = r["uid"]
        span, methods, *_ = project(r)
        spans[uid] = span
        kinds = methods["agreement"]
        if not kinds:
            continue
        assert len(kinds) == 1
        key = identify(r["scope"], uid, span)
        event = index.setdefault(key, len(index) + 1)
        stamp = (r["year"] * 100 + r["month"]) * 100 + r["day"]
        rows.append(
            {
                "uid": uid,
                "event": event,
                "role": next(iter(kinds)),
                "stamp": stamp,
                "since": r["turn"],
            }
        )
    with DB(lab / "ledgerprobe", lab / "event-graph.log") as db:
        db.run(
            "CREATE CONSTRAINT episode_key FOR (e:Episode) REQUIRE e.eid IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT evidence_key FOR (v:Evidence) REQUIRE v.uid IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT validity FOR (v:Evidence) REQUIRE temporal.epoch(v.since,v.until) GROUP BY v.uid"
        )
        ids = list(index.values())
        for j in range(0, len(ids), 100):
            db.run(
                "UNWIND $batch AS id CREATE (:Episode {eid:id})",
                {"batch": ids[j : j + 100]},
            )
        for j in range(0, len(rows), 80):
            db.run(INSERT, {"batch": rows[j : j + 80]})
        for cut in sorted({0, max(x["since"] for x in rows)}):
            read = db.run(READ, {"tick": cut})
            assert sorted(read) == sorted(
                [list(x.values()) for x in rows if x["since"] <= cut]
            )
        if enrich is not None:
            enrich(db, spans, rows)
    data = {
        uid: {"uid": uid, "event": eid, "role": role, "stamp": stamp}
        for uid, eid, role, stamp, _ in read
    }
    assert len(data) == len(rows)
    # Group numbers are equality labels only. Never publish dates or raw signatures.
    dates = {}
    links = []
    for uid, r in sorted(data.items()):
        key = (r["event"], r["role"], r["stamp"])
        links.append(
            {
                "uid": uid,
                "event": r["event"],
                "role": r["role"],
                "date_group": dates.setdefault(key, len(dates) + 1),
                "has_year": int(r["stamp"] >= 10000),
            }
        )
    save(lab / "output/links.csv", links)
    return spans, data
