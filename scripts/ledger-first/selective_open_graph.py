"""Resolve frozen handles against an isolated temporal projection before grading."""

import json
import sys
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from identity_slots_dates import verify
from measure import save
from reader import load
from selective_open import STUDY, lines, police, render
from specialist_extract import fictional


def resolve(db, bank, addresses, tick_by_turn):
    """Read only requested assertions. A packet address is local to this conversation."""
    requested = sorted(addresses)
    turns = sorted({k for k, _ in requested})
    db.run("CREATE CONSTRAINT source FOR (r:Report) REQUIRE r.key IS NODE KEY")
    db.run("CREATE CONSTRAINT assertion FOR (s:Assertion) REQUIRE s.key IS NODE KEY")
    db.run(
        "CREATE CONSTRAINT visible FOR (s:Assertion) REQUIRE temporal.epoch(s.since,s.until) GROUP BY s.key"
    )
    write_batches(
        db, "UNWIND $batch AS x CREATE (:Report {key:x.k})", [{"k": k} for k in turns]
    )
    entries = [
        {
            "k": k,
            "j": j,
            "key": k + "/" + str(j),
            "since": tick_by_turn[k],
            "lo": bank[k][j][0],
            "hi": bank[k][j][1],
            "body": bank[k][j][2],
        }
        for k, j in requested
    ]
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (r:Report {key:x.k})
        CREATE (r)-[:CONTAINS]->(:Assertion {key:x.key,idx:x.j,since:x.since,lo:x.lo,hi:x.hi,body:x.body})""",
        entries,
    )
    stop = max(tick_by_turn.values())
    got = {}
    for tick in sorted({stop // 2, stop}):
        rows = db.run(
            """MATCH (r:Report)-[:CONTAINS]->(s:Assertion)
            WHERE s.since <= $tick AND (s.until IS NULL OR $tick < s.until)
            RETURN r.key,s.idx,s.since,s.lo,s.hi,s.body""",
            {"tick": tick},
        )
        got = {
            (k, j): (lo, hi, body)
            for k, j, t, lo, hi, body in rows
            if t == tick_by_turn[k]
        }
        assert len(got) == len(rows) and set(got) == {
            (k, j) for k, j in requested if tick_by_turn[k] <= tick
        }
        for (k, j), v in got.items():
            assert v == tuple(bank[k][j][:3])
    return got


def unpack_packet(bank, packet, method):
    rows = lines(packet["ptr"])
    chosen = set(packet["open"][method])
    assert sorted(chosen) == packet["open"][method]
    return render(bank, rows, chosen)


def project(notes, base, out):
    verify(notes, out, "seal.csv", STUDY)
    meta = {
        (r["name"], int(r["width"]), r["method"]): r
        for f in ("sizes.csv", "fiction.csv")
        for r in csv_rows(out / f)
    }
    assert len(meta) == 16160
    totals = []
    with (out / "checks.jsonl").open("w") as checks:
        for f in sorted((out / "packets").glob("*.json")):
            packets = load(f)
            if f.stem == "fiction":
                bank, expected, _ = police(notes)
                assert packets == expected
                items, _ = fictional(notes / "temporal-agreement")
                ticks = {f"u{i}": int(r["received"]) for i, r in enumerate(items, 1)}
                cuts = {r["id"] + "_arrival": int(r["received"]) for r in items}
            else:
                bank = {"u" + k: v for k, v in load(base / "graph" / f.name)[1].items()}
                ticks = {k: int(k[1:]) for k in bank}
            requested = set()
            for key, p in packets.items():
                rows = lines(p["ptr"])
                if f.stem == "fiction":
                    assert all(
                        ticks[k] <= cuts.get(key, max(ticks.values()))
                        for k, _, _, _ in rows
                    )
                    requested.update((k, j) for k, j, _, _ in rows)
                for ids in p["open"].values():
                    requested.update(rows[i][:2] for i in ids)
            with DB(base / "probe", out / "project.log") as db:
                sources = resolve(db, bank, requested, ticks)
            # Preserve original assertions for all other clips. Reopened bodies come from the query.
            for (k, j), value in sources.items():
                bank[k][j] = value
            expanded = 0
            for key, p in packets.items():
                name, n = (key, 0) if f.stem == "fiction" else key.rsplit("_", 1)
                rows = lines(p["ptr"])
                for method, ids in p["open"].items():
                    record = meta.pop((name, int(n), method))
                    cost, selected = unpack_packet(bank, p, method)
                    assert len(selected) == len(p["ptr"]) and cost == int(
                        record["chars"]
                    )
                    changes = []
                    for i in ids:
                        k, j, a, b = rows[i]
                        lo, hi, _ = sources[k, j]
                        changes.append([i, a, b, hi - lo])
                    expanded += len(changes)
                    checks.write(
                        json.dumps(
                            [len(rows), int(record["compact"]), cost, changes],
                            separators=(",", ":"),
                        )
                        + "\n"
                    )
            totals.append(
                {
                    "scope": f.stem,
                    "packets": len(packets),
                    "sources": len(sources),
                    "expanded": expanded,
                }
            )
            print(f.stem, len(sources), flush=True)
    assert not meta and len(totals) == 101
    save(out / "reads.csv", totals)


if __name__ == "__main__":
    project(*map(Path, sys.argv[1:]))
