"""Verify every final ordering through a shared-history Cypher join."""

import sys
from pathlib import Path

from action_windows_tracks import compare, worlds
from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from measure import save
from witness import conflicts, domains, inputs, mask


def verdict(low, high):
    if low > high:
        raise ValueError("inverted difference range")
    return str(compare(low, 0)) if compare(low, 0) == compare(high, 0) else "U"


def run(s, prior, notes, out):
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    native = prior / "reports/vehiclesRun/vehicles/native"
    bad = conflicts(items, roads, native, out)
    cut = max(r["received"] for r in items.values())
    h = list(worlds(domains(items, spec["anchors"], roads, cut), bad, 0))
    ids = {r["id"]: i for i, r in items.items()}
    with DB(native / "probe", out / "compare.log") as db:
        write_batches(
            db,
            "UNWIND $batch AS z CREATE (:Observation {rid:z.id,receipt:z.received})",
            [{"id": r["id"], "received": r["received"]} for r in items.values()],
        )
        write_batches(
            db,
            "UNWIND $batch AS z CREATE (:History {hid:z.hid})",
            [{"hid": n} for n in range(len(h))],
        )
        write_batches(
            db,
            """UNWIND $batch AS z
            MATCH (h:History {hid:z.hid}), (o:Observation {rid:z.id})
            CREATE (h)-[:PLACED {tick:z.tick, vehicle:z.vehicle}]->(o)""",
            [
                {"hid": n, "id": items[i]["id"], "vehicle": v, "tick": t}
                for n, w in enumerate(h)
                for i, (v, t, _) in w.items()
            ],
        )
        assert db.run(
            "MATCH (:History)-[r:PLACED]->(:Observation) RETURN count(r)"
        ) == [[len(h) * len(items)]]
        rows = db.run(Path(__file__).with_name("compare.cypher").read_text())
    expected = {
        (r["a"], r["b"]): r
        for r in csv_rows(out / "clocks.csv")
        if r["stage"] == "final"
    }
    assert len(rows) == len(expected) == 153
    result = []
    for a, b, ra, rb, count, lo, hi, na, nb in sorted(rows):
        i, j = ids[a], ids[b]
        diff = [w[i][1] - w[j][1] for w in h]
        e = expected.pop((a, b))
        assert count == len(h) and (min(diff), max(diff)) == (lo, hi)
        assert [na, nb] == [len({w[k][0] for w in h}) for k in (i, j)]
        assert verdict(lo, hi) == e["incident"] and compare(ra, rb) == int(
            e["received"]
        )
        ua, ub = items[i], items[j]
        raw = verdict(ua["lo"] - ub["hi"], ua["hi"] - ub["lo"])
        ta, tb = ([w[k][1] for w in h] for k in (i, j))
        separate = verdict(min(ta) - max(tb), max(ta) - min(tb))
        assert raw in ("U", separate) and separate in ("U", e["incident"])
        result.append(
            {
                "a": a,
                "b": b,
                "histories": count,
                "low": lo,
                "high": hi,
                "choices_a": na,
                "choices_b": nb,
                "raw": raw,
                "separate": separate,
                "joint": e["incident"],
            }
        )
    assert not expected
    save(out / "joint.csv", result)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
