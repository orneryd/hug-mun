"""Offline field matching against a fixed passage inventory. No scoring keys."""

import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from binding_rules import (
    ARMS,
    checks,
    elapsed,
    query,
    rank,
    select,
    source,
    token,
    usable,
)
from clauses import csv_rows
from client import DB
from measure import save, sha
from neighbor_trial import proof
from parallel_search import passage
from parallel_trial import graph
from question_audit import proposals
from reader import digest, load
from reconstruct_luna import identity, inputs, packet
from reconstruct_rules import isolate, judge

VEHICLES = ["car", "compact", "van", "vehicle", "hatchback"]
MOTION = {"drifted", "crossed", "passed", "pulled", "went", "weaved", "swerved"}


def activity(ws, code, minute, clock, tests, contractions=False):
    # Distinguish the observer from the moving vehicle. No driver inference.
    relay = any(slot[0] == 7 for slot in code) or any(
        w.lower() in ("relaying", "repeating", "quoting") for w in ws
    )
    found = []
    for c, ok in judge(ws, code, 0, True):
        if (
            not ok
            or relay
            or c["role"] != 1
            or not c["safe"]
            or not c["grounded"]
            or c["owner"] != c["key"]
        ):
            continue
        obj = code[c["key"] - 1][4]
        fields, _, _ = source(ws, c, obj, contractions)
        j = c["action"]
        verb = token(ws, j)
        timed = minute == clock and minute >= 0 and c["direct"]
        if verb in MOTION:
            part = token(ws, c["actor"])
            # Only explicit vehicle subjects count as movers.
            fields.update(actor=part, role="mover" if part in VEHICLES else "")
            who, role, objects = (
                part,
                "mover",
                [w.lower() for w in ws[j:] if w.isalpha()],
            )
        else:
            who, role, objects = "speaker", "witness", VEHICLES
        t = {
            "who": who,
            "wanted": role,
            "objects": objects,
            "verb": fields["action"] if role == "mover" else "observe",
            "kind": 1,
            "ordinal": "",
        } | fields
        tests.append(t)
        if timed and all(checks(t).values()):
            found.append(role)
    return "relay" if relay else found[0] if len(found) == 1 else "unknown"


def ingest(s, notes, lab, tests, contractions=False):
    bank = {
        r["request"]: json.loads(r["code"])
        for r in csv_rows(notes / "temporal-reconstruction/proposals.csv")
    }
    clocks = {
        r["id"]: int(r["minute"])
        for r in csv_rows(
            s / "temporal-specialists-v1/police/full/output/checked-timeline.csv"
        )
    }
    records = {}
    police = {}
    for uid, (key, ws) in enumerate(inputs(s, notes), 1):
        code = bank[identity(packet(ws))]
        if key[0] == "fiction":
            police[key[1]] = activity(
                ws, code, key[2], clocks[key[1]], tests, contractions
            )
        if key[0] != "beam":
            continue
        _, scope, turn, _, _, month, day, year = key
        ws, code = isolate(ws, code)
        for c, valid in judge(ws, code, year):
            if not valid:
                continue
            fields, terms, safe = source(ws, c, code[c["key"] - 1][4], contractions)
            slot = uid * 2 + c["key"] - 1
            records[slot] = {
                "uid": slot,
                "scope": scope,
                "turn": turn,
                "owner": slot if c["owner"] == c["key"] else 0,
                "fields": fields,
                "terms": terms,
                "safe": safe,
                "occurred": safe,
                "ordinal": date(year, month, day).toordinal() if year else 0,
                "calendar": [year, month, day],
            }
    assert uid == 2015 and len(police) == 20
    vehicles = []
    for r in csv_rows(notes / "temporal-parallel/results/vehicles.csv"):
        if r["arm"] != "parallel":
            continue
        role = police[r["report"]]
        for arm in ["independent", "required"]:
            row = r | {"arm": arm, "role": role}
            if row["answer"] and (
                role == "relay" or (arm == "required" and role == "unknown")
            ):
                row.update(answer="", reason="unsupported")
            vehicles.append(row)
    assert len(vehicles) == 80
    save(lab / "output/vehicles.csv", vehicles)
    return records


FIELDS = ["actor", "role", "action", "head", "timeRole", "position"]


def contexts(s, notes, lab, prior, records):
    panels = []
    by_turn = defaultdict(list)
    for uid, v in records.items():
        by_turn[v["scope"], v["turn"]].append(uid)
    with DB(prior / "ledgerprobe", lab / "bindings.log") as db:
        db.run("CREATE CONSTRAINT binding_id FOR (b:Binding) REQUIRE b.uid IS NODE KEY")
        db.run(
            "CREATE CONSTRAINT binding_epoch FOR (b:Binding) REQUIRE temporal.epoch(b.since,b.until) GROUP BY b.uid"
        )
        db.run("CREATE INDEX binding_access FOR (b:Binding) ON (b.scope,b.action)")
        rows = [
            dict(uid=x["uid"], scope=x["scope"], turn=x["turn"], **x["fields"])
            for x in records.values()
        ]
        for i in range(0, len(rows), 80):
            db.run(
                """UNWIND $rows AS r CREATE (:Binding {uid:r.uid,scope:r.scope,since:r.turn,
              actor:r.actor,role:r.role,action:r.action,head:r.head,timeRole:r.timeRole,position:r.position})""",
                {"rows": rows[i : i + 80]},
            )
        scope = None
        for r in csv_rows(notes / "temporal-parallel/results/retrieval.csv"):
            if r["arm"] != "parallel":
                continue
            key = r["name"].rsplit("-", 1)[0]
            if scope != key:
                scope = key
                raw = dict(
                    load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json"))
                )
            turns = list(map(int, r["turns"].split()))
            visible = {t: passage(raw[t]) for t in turns}
            assert (
                digest(list(visible.values())) == r["context"]
                and len(visible) == len(turns) <= 24
            )
            assert (
                sum(len(f"[Turn {t}] {v}\n") for t, v in visible.items())
                == int(r["chars"])
                <= 16000
            )
            got = db.run(
                """MATCH (b:Binding {scope:$scope}) WHERE b.since IN $turns AND b.since <= $cut
              RETURN b.uid,b.actor,b.role,b.action,b.head,b.timeRole,b.position""",
                {"scope": scope, "turns": turns, "cut": max(turns)},
            )
            assert sorted(row[0] for row in got) == sorted(
                uid for t in turns for uid in by_turn[scope, t]
            )
            local = defaultdict(list)
            for uid, *values in sorted(got):
                fields = dict(zip(FIELDS, values, strict=True))
                x = records[uid]
                assert fields == x["fields"]
                local[x["turn"]].append(x | {"fields": fields})
            panels.append((r, turns, local))
    assert len(panels) == 200
    print(len(records), "source slots", len(panels), "checked reads", flush=True)
    return panels


def link(a, b, chain):
    day = a["day"]
    while day < b["day"] and day in chain:
        assert chain[day] > day
        day = chain[day]
    return {"a": a, "b": b, "path": a["day"] < day == b["day"]}


def verify(tests, pairs):
    for i in range(0, max(len(tests), len(pairs)), 1200):
        ts = tests[i : i + 1200]
        ps = pairs[i : i + 1200]
        assert proof("Bindings", {"tests": ts, "pairs": ps}) == [
            [all(checks(t).values()) for t in ts],
            [elapsed(p) for p in ps],
        ]
    print(len(tests), "comparisons and", len(pairs), "pairs matched Lean", flush=True)


def explore(pool):
    for arm in ("ties", "bonus"):
        revised = []
        for points, x, t in pool["pooled"]:
            matches = sum(checks(t).values()) - int(not t["ordinal"])
            revised.append(
                ((points, matches) if arm == "ties" else points + matches, x, t)
            )
        pool[arm] = revised


def available(t):
    pairs = {
        "actor": ("who", "actor"),
        "role": ("wanted", "role"),
        "action": ("verb", "action"),
        "object": ("objects", "head"),
        "time": ("kind", "timeRole"),
    }
    result = {}
    for field, (wanted, actual) in pairs.items():
        result[field + "_state"] = (
            "both"
            if not t[wanted] and not t[actual]
            else "query"
            if not t[wanted]
            else "source"
            if not t[actual]
            else "different"
            if not checks(t)[field]
            else "match"
        )
    return result


def run(s, notes, lab, prior, extension=False, contractions=False):
    extension = extension or contractions
    out = lab / "output"
    tests, pairs = [], []
    records = ingest(s, notes, lab, tests, contractions)
    panels = contexts(s, notes, lab, prior, records)
    chains = graph(prior, lab, panels)
    readings = {
        name: [query(ws, x[k], contractions) for k in "ab"]
        for name, _, ws, x in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    predictions = []
    inventory = []
    availability = []
    trace = []
    for panel, (r, _, local) in enumerate(panels, 1):
        name = r["name"]
        items = [x for vs in local.values() for x in vs]
        queries = readings[name]
        pools = [rank(q, items, tests) for q in queries]
        for side, q, pool in zip("ab", queries, pools, strict=True):
            if extension:
                explore(pool)
                for _, x, t in pool["pooled"]:
                    availability.append(
                        {"name": name, "side": side, "slot": x["uid"], **available(t)}
                    )
            included = {x["uid"] for _, x, _ in pool["pooled"]}
            for x in items:
                t = q[0] | x["fields"] if q else None
                g = checks(t) if t else {}
                trace.append(
                    dict(
                        name=name,
                        side=side,
                        turn=x["turn"],
                        slot=x["uid"],
                        pooled=int(x["uid"] in included),
                        safe=int(x["safe"]),
                        **{
                            k: int(g.get(k, False))
                            for k in (
                                "actor",
                                "role",
                                "action",
                                "object",
                                "time",
                                "order",
                            )
                        },
                    )
                )
            strict = pool["strict"]
            inventory.append(
                {
                    "name": name,
                    "side": side,
                    "parsed": int(bool(q)),
                    "visible": len(items),
                    "pooled": len(pool["pooled"]),
                    "strict": len(strict),
                    "safe": sum(x["safe"] for _, x, _ in strict),
                    "complete": sum(
                        x["safe"] and x["ordinal"] > 0 for _, x, _ in strict
                    ),
                }
            )
        for arm in (
            ("pooled", "ties", "bonus", "strict", "compatible") if extension else ARMS
        ):
            picks = [select(pool[arm]) for pool in pools]
            result = {"name": name, "arm": arm, "days": ""}
            for side, pick in zip("ab", picks, strict=True):
                result[side] = pick[0]["turn"] if pick else 0
                result[side + "_slot"] = pick[0]["uid"] if pick else 0
                result[side + "_usable"] = int(bool(pick and usable(pick[1])))
            if all(picks):
                p = link(picks[0][1], picks[1][1], chains[panel])
                pairs.append(p)
                result["days"] = elapsed(p) or ""
            predictions.append(result)
    verify(tests, pairs)
    save(out / "candidates.csv", inventory)
    save(out / "predictions.csv", predictions)
    save(
        lab / "dates.csv",
        [
            {
                "slot": x["uid"],
                "year": x["calendar"][0],
                "month": x["calendar"][1],
                "day": x["calendar"][2],
            }
            for x in records.values()
        ],
    )
    save(lab / "trace.csv", trace)
    if extension:
        save(lab / "availability.csv", availability)
    save(
        out / "frozen.csv",
        [
            {"file": f.name, "sha256": sha(f)}
            for f in (
                out / "candidates.csv",
                out / "vehicles.csv",
                out / "predictions.csv",
                lab / "dates.csv",
                lab / "trace.csv",
                *((lab / "availability.csv",) if extension else ()),
            )
        ],
    )


if __name__ == "__main__":
    run(
        *map(Path, sys.argv[1:5]),
        extension=sys.argv[5:] == ["--explore"],
        contractions=sys.argv[5:] == ["--contractions"],
    )
