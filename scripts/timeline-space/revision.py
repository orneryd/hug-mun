"""A separate simulated account stream. No event is inserted as true."""

import sys
from pathlib import Path

from clauses import csv_rows
from client import DB
from measure import save
from possibilities import inspect
from questions import run as police

SCENARIO = [
    ("first", "W", 27, 10, True, "I reported the sighting at 9:10."),
    ("independent", "Z", 28, 12, True, "I recorded the sighting at 9:12."),
    ("correction", "W", 29, 12, True, "I correct my earlier estimate to 9:12."),
    ("quote", "relay", 30, 10, False, "I repeat the original 9:10 estimate."),
]


def decision(observations):
    values = {m for k, m, w in observations}
    return (
        "unknown"
        if not values
        else str(next(iter(values)))
        if len(values) == 1
        else "disputed"
    )


def exercise(native, out):
    active = """MATCH (c:Account {subject:$subject}) WHERE c.startTick <= $tick
            AND (c.endTick IS NULL OR $tick < c.endTick) AND c.original = true
            RETURN c.uid,c.minute,c.origin"""
    historical = Path(__file__).with_name("asof.cypher").read_text()
    expected = {
        26: [],
        27: ["first"],
        28: ["first", "independent"],
        29: ["correction", "independent"],
        30: ["correction", "independent"],
    }
    rows = []
    with DB(native / "probe", out / "version.log") as db:
        db.run(
            "CREATE CONSTRAINT account_key FOR (a:Account) REQUIRE a.uid IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT single_previous FOR ()-[r:REVISES]->() REQUIRE MAX COUNT 1"
        )
        db.run(
            "CREATE CONSTRAINT history FOR (c:Account) REQUIRE temporal.epoch(c.startTick,c.endTick) GROUP BY c.subject,c.origin"
        )

        def current(cut):
            return sorted(db.run(active, {"tick": cut, "subject": "illustration"}))

        assert current(26) == []
        for uid, origin, tick, minute, original, body in SCENARIO:
            if uid == "correction":
                db.send({"mark": "disagreement"})
                db.run("MATCH (c:Account {uid:'first'}) SET c.endTick=29")
            db.run(
                """CREATE (:Account {uid:$id,subject:'illustration',origin:$origin,startTick:$tick,minute:$minute,original:$original,body:$body})""",
                {
                    "id": uid,
                    "origin": origin,
                    "tick": tick,
                    "minute": minute,
                    "original": original,
                    "body": body,
                },
            )
            if uid in ("correction", "quote"):
                relation = "REVISES" if uid == "correction" else "QUOTES"
                db.run(
                    "MATCH (c:Account {uid:$id}),(d:Account {uid:'first'}) CREATE (c)-[:"
                    + relation
                    + "]->(d)",
                    {"id": uid},
                )
            result = current(tick)
            assert [k for k, m, w in result] == expected[tick]
            rows.append(
                {
                    "case": uid,
                    "tick": tick,
                    "sources": " ".join(expected[tick]),
                    "active_account": decision(result),
                    "last_receipt": minute,
                }
            )
        for tick, names in expected.items():
            assert [k for k, m, w in current(tick)] == names
        assert sorted(db.run("MATCH (c:Account) RETURN c.uid,c.body")) == sorted(
            [r[0], r[-1]] for r in SCENARIO
        )
        for uid, rel in (("correction", "REVISES"), ("quote", "QUOTES")):
            assert db.run(
                "MATCH (c:Account)-[:" + rel + "]->(d:Account) RETURN c.uid,d.uid"
            ) == [[uid, "first"]]
        before = sorted(
            [v["uid"], v["minute"], v["origin"]]
            for (v,) in db.run(
                historical, {"tick": 30, "subject": "illustration"}, asof="disagreement"
            )
        )
        assert before == current(28)
        rows.append(
            {
                "case": "asof_before_correction",
                "tick": 30,
                "sources": " ".join(v[0] for v in before),
                "active_account": decision(before),
                "last_receipt": 12,
            }
        )
    assert [r["active_account"] for r in rows] == [
        "10",
        "disputed",
        "12",
        "12",
        "disputed",
    ]
    save(out / "revisions.csv", rows)


def run(s, notes, prior, out):
    folder = out / "police"
    police(s, notes, prior, folder)
    inspect(s, notes, prior, folder)
    for x in ("requests", "branches", "joined/police", "joined/police-seal"):
        assert csv_rows(folder / (x + ".csv")) == csv_rows(
            notes / "evidence-gaps" / (Path(x).name + ".csv")
        )
    exercise(prior / "reports/vehiclesRun/vehicles/native", folder)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
