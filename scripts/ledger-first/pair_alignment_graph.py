"""Check database projection against the sealed joint decisions, with no truth key."""

import sys
from itertools import combinations
from pathlib import Path

from action_windows_revision import mask
from action_windows_tracks import compare, conflicts, domains, inputs, worlds
from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB, query
from identity_slots_dates import verify
from measure import save
from pair_alignment import HERE

CREATE = """UNWIND $batch AS x CREATE (:PossibleTrip {cut:x.cut,trip:x.trip})"""
ATTACH = """UNWIND $batch AS x MATCH (h:PossibleTrip {trip:x.trip})
CREATE (h)-[:INCLUDES]->(:Placement {number:x.num,vehicle:x.v,minute:x.t})"""
ADD = """UNWIND $batch AS x CREATE (:Version {scope:'fixture',subject:x.pair,field:x.kind,
since:x.tick,value:x.value,src:x.cut})"""
READ = """MATCH (v:Version) WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
RETURN v.subject,v.field,v.value,v.src"""
PAST = (
    "CALL db.temporal.asOf($recordedAt,'"
    + READ.replace(
        "v.subject,v.field,v.value,v.src",
        "v.subject AS subject,v.field AS field,v.value AS value,v.src AS src",
    )
    + "',{tick:$tick}) YIELD row RETURN row"
)


def projection(db, cut, possible):
    assert possible
    write_batches(
        db, CREATE, [{"cut": cut, "trip": f"{cut}-{i}"} for i in range(len(possible))]
    )
    write_batches(
        db,
        ATTACH,
        [
            {"trip": f"{cut}-{i}", "num": k, "v": v, "t": t}
            for i, w in enumerate(possible)
            for k, (v, t, _) in w.items()
        ],
    )
    matches = db.run(query("pair-alignment"), {"cut": cut})
    result = {}
    for a, b, n, lo, hi, t, u in matches:
        assert n == len(possible) and (a, b) not in result, (a, b, n, len(possible))
        result[a, b] = {
            "same": str(lo) if lo == hi else "U",
            "order": str(compare(t, 0)) if compare(t, 0) == compare(u, 0) else "U",
        }
    assert set(result) == set(combinations(sorted(possible[0]), 2)), (
        cut,
        len(result),
        len(possible[0]),
    )
    return result


def history(db, stages, totals):
    db.schema()
    last = max(stages)
    initial = None
    previous_cut = None
    previous = {}
    for cut, snapshot in stages.items():
        assert previous.keys() <= snapshot.keys()
        new = []
        changed = 0
        for key, row in snapshot.items():
            if key in previous:
                prior = previous[key]
                if prior["value"] == row["value"]:
                    snapshot[key] = prior
                    continue
                changed += 1
                db.run(
                    """MATCH (v:Version {scope:'fixture',subject:$subject,field:$field})
                WHERE v.until IS NULL SET v.until=$tick""",
                    {"subject": row["pair"], "field": row["kind"], "tick": cut},
                )
            new.append(row)
        if new:
            write_batches(db, ADD, new)
        if changed and initial is None:
            initial = previous_cut
        if new:
            assert "error" not in db.send({"mark": str(cut)})
            previous_cut = cut
        totals[cut]["created"] = len(new)
        totals[cut]["changed"] = changed
        previous = snapshot
    assert initial in stages
    sample = next(iter(previous.values()))
    try:
        db.run(ADD, {"batch": [sample | {"tick": last + 1}]})
    except ValueError as exc:
        assert "overlap" in str(exc).lower() or "temporal" in str(exc).lower(), exc
    else:
        raise AssertionError("overlap accepted")
    for tick, stage in stages.items():
        got = db.run(READ, {"tick": tick})
        expected = [
            [r[k] for k in ("pair", "kind", "value", "cut")] for r in stage.values()
        ]
        assert sorted(got) == sorted(expected), (tick, len(got), len(expected))
        if tick == initial:
            earlier = [
                [x[0][k] for k in ("subject", "field", "value", "src")]
                for x in db.run(PAST, {"tick": last}, asof=str(tick))
            ]
            assert sorted(earlier) == sorted(expected)
            totals[tick]["recorded"] = len(earlier)


def check(notes, base, windows, out):
    verify(notes, out, "seal.csv", HERE)
    items, spec, roads, reports = inputs(notes, windows)
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], reports[i]["text"])
    bad = conflicts(items, roads, base, out)
    rows = [r for r in csv_rows(out / "relations.csv") if r["method"] == "joint"]
    cuts = sorted(
        {int(r["cut"]) for r in rows} | {a[-1] for a in spec["anchors"] if a[-1] > 0}
    )
    ids = {r["id"]: i for i, r in items.items()}
    stages = {}
    totals = {}
    with DB(base / "probe", out / "projection.log") as db:
        db.run(
            "CREATE CONSTRAINT trip_key FOR (h:PossibleTrip) REQUIRE h.trip IS NODE KEY"
        )
        for cut in cuts:
            pool = domains(items, spec["anchors"], roads, cut)
            paths = list(worlds(pool, bad, 0))
            answers = projection(db, cut, paths)
            tested = 0
            for r in rows:
                if int(r["cut"]) != cut:
                    continue
                assert r["cost"] == "0" and int(r["histories"]) == len(paths)
                answer = answers[ids[r["a"]], ids[r["b"]]][r["relation"]]
                assert answer == r["pick"], (r, answer)
                tested += 1
            snapshot = stages[cut] = {}
            for (i, j), values in answers.items():
                pair = items[i]["id"] + "-" + items[j]["id"]
                for kind, value in values.items():
                    witness = {
                        int(w[i][0] == w[j][0])
                        if kind == "same"
                        else compare(w[i][1], w[j][1])
                        for w in paths
                    }
                    assert value == (
                        str(next(iter(witness))) if len(witness) == 1 else "U"
                    )
                    snapshot[pair, kind] = {
                        "pair": pair,
                        "kind": kind,
                        "value": value,
                        "tick": cut,
                        "cut": cut,
                    }
            totals[cut] = {
                "cut": cut,
                "histories": len(paths),
                "pairs": len(answers),
                "tested": tested,
                "recorded": 0,
            }
        assert sum(r["tested"] for r in totals.values()) == 612
        history(db, stages, totals)
    save(out / "projection.csv", list(totals.values()))


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
