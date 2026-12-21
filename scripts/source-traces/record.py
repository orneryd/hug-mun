"""Exercise half-open source lookup in an isolated, versioned graph."""

import sys
from pathlib import Path

from clauses import csv_rows
from client import DB
from identity_slots_dates import verify
from measure import save
from reader import load

from field_guard import checked
from scoped import scope


def run(notes, prior, out):
    verify(notes, out, "inputs-seal.csv", "source-traces")
    verify(notes, out, "focus-seal.csv", "source-traces")
    tests = load(out / "inputs.json")
    query = Path(__file__).with_name("read_span.cypher").read_text().strip()
    temporal = (
        "CALL db.temporal.asOf($recordedAt, '"
        + query.replace("\n", " ")
        + "', {incoming:$incoming,position:$position}) YIELD row RETURN row"
    )
    rows = []
    for r in csv_rows(out / "focused.csv"):
        key = r["id"]
        options, text = tests[key]
        letter = r["guarded"]
        if not letter:
            continue
        earlier = options[ord(letter) - 65]
        if not checked(text, earlier):
            continue
        phrase = scope(text).focus
        assert phrase and phrase in text
        # Offsets are code points in the incoming text, never offsets in the parent.
        lo = text.index(phrase)
        assert text.find(phrase, lo + 1) == -1
        rows.append(
            {
                "i": key,
                "p": key + "-" + letter,
                "lo": lo,
                "hi": lo + len(phrase),
                "child": text,
                "parent": earlier,
            }
        )
    with DB(
        prior / "reports/vehiclesRun/vehicles/native/probe", out / "claims.log"
    ) as db:
        db.run(
            "CREATE CONSTRAINT trace_key FOR (n:TraceReport) REQUIRE n.uid IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT trace_source FOR ()-[r:ATTRIBUTES]->() REQUIRE MAX COUNT 1"
        )
        for r in rows:
            db.run(
                "CREATE (:TraceReport {uid:$p,body:$parent}),(:TraceReport {uid:$i,body:$child})",
                r,
            )
        db.send({"mark": "before"})
        for r in rows:
            db.run(
                "MATCH (a:TraceReport {uid:$i}),(b:TraceReport {uid:$p}) CREATE (a)-[:ATTRIBUTES {lo:$lo,hi:$hi}]->(b)",
                r,
            )
        count = outer = 0
        for r in rows:
            for pos in {r["lo"], r["hi"] - 1, r["hi"], r["lo"] - 1}:
                inner = r["lo"] <= pos < r["hi"]
                result = db.run(query, {"incoming": r["i"], "position": pos})
                assert result == ([[r["p"], r["lo"], r["hi"]]] if inner else [])
                count += int(inner)
                outer += int(not inner)
        for r in rows[:5]:
            assert (
                db.run(
                    temporal, {"incoming": r["i"], "position": r["lo"]}, asof="before"
                )
                == []
            )
        expected = {r["i"]: r["child"] for r in rows} | {
            r["p"]: r["parent"] for r in rows
        }
        assert dict(db.run("MATCH (m:TraceReport) RETURN m.uid,m.body")) == expected
    save(
        out / "spans.csv",
        [
            {
                "linked": len(rows),
                "reports": len(expected),
                "interior": count,
                "outside": outer,
                "prior_snapshots": len(rows[:5]),
            }
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
