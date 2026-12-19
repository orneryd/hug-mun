"""Replay the complete-row dispatch comparison on a fresh local graph using ordinal IDs."""

import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path

from client import DB
from measure import save

WALL = datetime(2024, 1, 22)


def tick(raw):
    # Civil-clock ordering only. No assumption of UTC.
    return (datetime.fromisoformat(raw) - WALL) // timedelta(microseconds=1)


def write_batches(db, statement, rows):
    for i in range(0, len(rows), 250):
        db.run(statement, {"batch": rows[i : i + 250]})


def trial(folder, lab):
    events = {}
    visits = []
    with (folder / "units.csv").open() as f:
        reader = csv.DictReader(f)
        for i, r in enumerate(reader):
            first = r["cad_event_arrived_time"]
            dispatch = r["call_sign_dispatch_time"]
            own = r["call_sign_at_scene_time"]
            if not (first and dispatch and own):
                continue
            key = r["cad_event_number"]
            event = events.setdefault(key, {"seq": len(events), "first": tick(first)})
            assert event["first"] == tick(first)
            visits.append(
                {
                    "seq": event["seq"],
                    "row": i,
                    "sent": tick(dispatch),
                    "arrived": tick(own),
                    "first": event["first"],
                }
            )
    output = []
    with DB(lab / "ledgerprobe", lab / "dispatch.log") as db:
        db.run(
            "CREATE CONSTRAINT incident_seq FOR (e:Incident) REQUIRE e.seq IS NODE KEY"
        )
        write_batches(
            db,
            "UNWIND $batch AS x CREATE (:Incident {seq:x.seq,first:x.first})",
            list(events.values()),
        )
        write_batches(
            db,
            """UNWIND $batch AS x MATCH (e:Incident {seq:x.seq})
            CREATE (e)-[:RESPONSE]->(:Visit {ordinal:x.row,sent:x.sent,arrived:x.arrived})""",
            [{k: v for k, v in x.items() if k != "first"} for x in visits],
        )
        path = "MATCH (e:Incident)-[:RESPONSE]->(u:Visit) "
        rows = db.run(path + "RETURN e.seq,u.ordinal,u.sent,u.arrived,e.first")
        assert sorted(rows) == sorted(
            [[x[k] for k in ("seq", "row", "sent", "arrived", "first")] for x in visits]
        ), len(rows)
        for column, field in (("e.first", "first"), ("u.arrived", "arrived")):
            flagged = db.run(path + "WHERE " + column + " < u.sent RETURN u.ordinal")
            expected = sorted(x["row"] for x in visits if x[field] < x["sent"])
            assert sorted(x[0] for x in flagged) == expected, (
                len(flagged),
                len(expected),
            )
            output.append(
                {
                    "clock": column,
                    "events": len(events),
                    "rows": len(rows),
                    "flagged": len(flagged),
                }
            )
    save(lab / "output" / "dispatch-graph.csv", output)


if __name__ == "__main__":
    trial(*map(Path, sys.argv[1:]))
