"""Source-local activities and separately versioned claim roles."""

from client import DB
from measure import save

INSERT = """UNWIND $batch AS b MATCH (e:Activity {anchor:b.event})
CREATE (e)-[:HAS_TIME]->(:TimeClaim {event:b.event,role:b.role,origin:b.origin,
    since:b.since,day:b.day,cue:b.cue,action:b.action,link:b.link,slot:b.slot,hint:b.hint})"""
LOOKUP = """MATCH (e:Activity)-[:HAS_TIME]->(v:TimeClaim)
WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
RETURN e.anchor,v.role,v.origin,v.day,v.cue,v.action,v.link,v.slot,v.hint"""
COMPLETIONS = """MATCH (e:Activity {anchor:$event})-[:HAS_TIME]->(v:TimeClaim)
WHERE v.role=2 AND v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
RETURN v.day AS day"""
HISTORY = """CALL db.temporal.asOf($recordedAt,
'MATCH (v:TimeClaim {event:$event,role:2}) WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until) RETURN v.day AS day',
{event:$event,tick:$tick}) YIELD row RETURN row"""


def setup(db, events):
    db.run("CREATE CONSTRAINT action_key FOR (e:Activity) REQUIRE e.anchor IS NODE KEY")
    db.run(
        "CREATE CONSTRAINT time_track FOR (v:TimeClaim) REQUIRE temporal.epoch(v.since,v.until) GROUP BY v.event,v.role,v.origin"
    )
    db.run("CREATE INDEX time_role FOR (v:TimeClaim) ON (v.event,v.role)")
    for j in range(0, len(events), 100):
        db.run(
            "UNWIND $batch AS x CREATE (:Activity {anchor:x})",
            {"batch": events[j : j + 100]},
        )


def materialize(lab, rows, log="roles.log"):
    with DB(lab / "ledgerprobe", lab / log) as db:
        setup(db, sorted({r["event"] for r in rows}))
        for j in range(0, len(rows), 80):
            db.run(INSERT, {"batch": rows[j : j + 80]})
        result = db.run(LOOKUP, {"tick": max(r["since"] for r in rows)})
        assert sorted(result) == sorted(
            [
                [
                    r[k]
                    for k in (
                        "event",
                        "role",
                        "origin",
                        "day",
                        "cue",
                        "action",
                        "link",
                        "slot",
                        "hint",
                    )
                ]
                for r in rows
            ]
        ), (len(result), len(rows))
        return result


def fixture(lab):
    rows = []
    with DB(lab / "ledgerprobe", lab / "fixture.log") as db:
        setup(db, ["testing", "packing"])

        def add(role, day, origin=1, since=1, event="testing"):
            params = {
                "event": event,
                "role": role,
                "origin": origin,
                "since": since,
                "day": day,
                "cue": 1,
                "action": 1,
                "link": 2,
                "slot": 0,
                "hint": "fixture",
            }
            db.run(INSERT, {"batch": [params]})

        def check(case, want, tick=1):
            days = sorted(
                {r[0] for r in db.run(COMPLETIONS, {"event": "testing", "tick": tick})}
            )
            assert days == want, (case, days)
            rows.append(
                {
                    "case": case,
                    "tick": tick,
                    "days": " ".join(days),
                    "answer": days[0]
                    if len(days) == 1
                    else "disputed"
                    if days
                    else "unknown",
                }
            )

        add(5, "--02-08")
        add(3, "2026-01-26")
        add(4, "2026-02-02")
        add(2, "2026-01-20", event="packing")
        check("deadline_decision_schedule_only", [])
        add(2, "2026-02-01")
        check("completed_and_due", ["2026-02-01"])
        try:
            add(2, "2026-02-07", since=2)
        except ValueError as e:
            assert "overlap" in str(e).lower() or "temporal" in str(e).lower(), e
            print("overlap rejected", str(e)[:160])
        else:
            raise AssertionError("overlap accepted")
        check("same_origin_overlap_rejected", ["2026-02-01"], 2)
        add(2, "2026-02-03", origin=2, since=2)
        check("different_origin_conflict", ["2026-02-01", "2026-02-03"], 2)
        db.send({"mark": "before"})
        db.run("MATCH (v:TimeClaim {event:'testing',role:2,origin:2}) SET v.until=3")
        add(2, "2026-02-01", origin=2, since=3)
        check("before_correction", ["2026-02-01", "2026-02-03"], 2)
        check("after_correction", ["2026-02-01"], 3)
        old = sorted(
            x[0]["day"]
            for x in db.run(HISTORY, {"tick": 3, "event": "testing"}, asof="before")
        )
        assert old == ["2026-02-01", "2026-02-03"], old
        rows.append(
            {
                "case": "recorded_before",
                "tick": 3,
                "days": " ".join(old),
                "answer": "disputed",
            }
        )
    save(lab / "output" / "history.csv", rows)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    fixture(Path(sys.argv[1]))


def distinct_roles(rows):
    """Retain the first pointer set for each claim in a single ingestion snapshot."""
    unique = {}
    for row in rows:
        original = unique.setdefault((row["event"], row["role"], row["origin"]), row)
        if any(original[k] != row[k] for k in ("day", "since")):
            raise ValueError("conflicting dates or versions for one mention")
    return list(unique.values())
