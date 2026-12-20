"""Read through the graph to simulate how independent evidence could narrow a history."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, worlds
from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from measure import save
from witness import conflicts, domains, inputs, mask

from questions import unknown


def inspect(s, notes, prior, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    cut = max(r["received"] for r in items.values())
    native = prior / "reports/vehiclesRun/vehicles/native"
    bad = conflicts(items, roads, native, out)
    hist = list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
    # Choose the field with the smallest worst-case number of unresolved outputs.
    offers = [r for r in csv_rows(out / "requests.csv") if r["kind"] == "single"]
    request = min(offers, key=lambda r: (int(r["max_unknown"]), r["fields"]))
    name, field = request["fields"].split(".")
    assert field == "minute"
    focus = next(i for i in items if items[i]["id"] == name)
    readings = sorted({w[focus][1] for w in hist})
    q = Path(__file__).with_name("followup.cypher").read_text()
    rows = []
    with DB(native / "probe", out / "history.log") as db:
        write_batches(
            db,
            "UNWIND $batch AS z CREATE (:Report {rid:z.rid,body:z.body,received:z.received})",
            [
                {"rid": r["id"], "body": texts[i]["text"], "received": r["received"]}
                for i, r in items.items()
            ],
        )
        write_batches(
            db,
            "UNWIND $batch AS z CREATE (:History {hid:z.hid,knownAt:z.cut})",
            [{"hid": n, "cut": cut} for n in range(len(hist))],
        )
        records = [
            {"rid": items[i]["id"], "hid": n, "vehicle": v, "minute": t}
            for n, w in enumerate(hist)
            for i, (v, t, _) in w.items()
        ]
        write_batches(
            db,
            """UNWIND $batch AS z MATCH (r:Report {rid:z.rid}),(h:History {hid:z.hid})
                       CREATE (r)-[:POSSIBLE_IN {vehicle:z.vehicle,minute:z.minute}]->(h)""",
            records,
        )
        actual = db.run(
            "MATCH (r:Report)-[p:POSSIBLE_IN]->(h:History) RETURN r.rid,h.hid,p.vehicle,p.minute"
        )
        assert sorted(actual) == sorted(
            [r["rid"], r["hid"], r["vehicle"], r["minute"]] for r in records
        )
        for tick in readings + [max(readings) + 1]:
            params = {"source": name, "minute": tick, "cut": cut}
            assert not db.run(q, params | {"cut": cut - 1})
            results = db.run(q, params)
            expected = [
                [n, w[focus][0], items[focus]["received"], texts[focus]["text"]]
                for n, w in enumerate(hist)
                if w[focus][1] == tick
            ]
            assert sorted(results) == expected
            surviving = [hist[r[0]] for r in results]
            unresolved = "conflict"
            if surviving:
                unresolved = unknown(
                    [
                        tuple(w[i][0] for i in items)
                        + tuple(
                            compare(w[a][1], w[b][1]) for a, b in combinations(items, 2)
                        )
                        for w in surviving
                    ]
                )
                assert (
                    int(request["min_unknown"])
                    <= unresolved
                    <= int(request["max_unknown"])
                )
            rows.append(
                {
                    "source": name,
                    "hypothetical_minute": tick,
                    "remaining_histories": len(surviving),
                    "unknown": unresolved,
                }
            )
    assert sum(r["remaining_histories"] for r in rows) == len(hist)
    save(out / "branches.csv", rows)


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
