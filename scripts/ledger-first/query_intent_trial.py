"""Offline request compilation. No question review, calendar or source labels."""

import sys
from itertools import product
from pathlib import Path

from answer_passages import date_string, fact
from answer_trial import run
from clauses import csv_rows
from client import DB
from measure import save, sha
from neighbor_trial import proof
from query_intent import Ask, classify, compile_roles, label
from reader import load
from role_epochs import INSERT, setup
from speech_trial import projection, routes

QUERY = """MATCH (e:Activity)-[:HAS_TIME]->(v:TimeClaim)
WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
  AND v.origin IN $ids AND v.role IN $roles
RETURN e.anchor, v.origin, v.role, v.day"""


def populate(db, records, approved):
    rows = [
        {
            "event": str(uid),
            "origin": uid,
            "role": k,
            "day": date_string(records[uid]),
            "since": records[uid]["turn"],
            "slot": 0,
            "cue": 0,
            "action": 0,
            "link": 0,
            "hint": "agreement",
        }
        for uid, kinds in approved.items()
        for k in kinds
    ]
    setup(db, sorted({r["event"] for r in rows}))
    for j in range(0, len(rows), 80):
        db.run(INSERT, {"batch": rows[j : j + 80]})
    return max(r["since"] for r in rows)


def predict(base, sn, prev, gn, lab, *, parser=classify, observe=None):
    out = lab / "output"
    records = {r["uid"]: r for r in load(base / "records.json")}
    inputs, approved = projection(records, out)["agreement"]
    assert all(len(kinds) <= 1 for kinds in approved.values())
    cases = []
    expected = []
    trace = []

    def check(ask, qualified, stored, result):
        cases.append({"ask": int(ask), "qualified": qualified, "stored": stored})
        expected.append(result)

    for a, q, k in product(Ask, (False, True), range(8)):
        check(a, q, k, label(a, q) if k in compile_roles(a, q) else 0)

    with DB(lab / "ledgerprobe", lab / "intent.log") as db:
        tick = populate(db, inputs, approved)

        def endpoint(method, name, side, ids, ref, scope, sid, packet, claims):
            ask = parser(ref)
            qualified = method == "qualified"
            roles = compile_roles(ask, qualified)
            kind = label(ask, qualified)
            rows = (
                db.run(QUERY, {"tick": tick, "ids": ids, "roles": list(roles)})
                if roles and ids
                else []
            )
            assert sorted(rows) == sorted(
                [
                    [str(u), u, k, date_string(inputs[u])]
                    for u in ids
                    for k in claims.get(u, ())
                    if k in roles
                ]
            )
            hits = {uid: {k} for _, uid, k, _ in rows}
            facts = []
            for uid in ids:
                x = fact(inputs[uid], scope, sid, ref, packet, hits, requested=kind)
                # Keep "missing claim" distinct from "query excluded this role".
                x["checked"] = bool(claims.get(uid))
                k = next(iter(claims.get(uid, ())), 0)
                check(ask, qualified, k, x["role"])
                facts.append(x)
            trace.append(
                {
                    "name": name,
                    "side": "AB"[side],
                    "method": method,
                    "ask": ask.name.lower(),
                    "output": kind,
                    "candidates": len(ids),
                    "plans": sum(4 in claims.get(u, ()) for u in ids),
                    "returned": len(rows),
                }
            )
            if observe is not None and qualified:
                observe(name, side, ref, sid, kind, facts)
            return {"scope": sid, "role": kind, "facts": facts}

        run(
            base,
            sn,
            prev,
            gn,
            lab,
            projections={m: (inputs, approved) for m in ("strict", "qualified")},
            route=routes,
            compile_endpoint=endpoint,
        )
    assert len(trace) == 800 and sum(r["candidates"] for r in trace) == 5256
    assert proof("QueryIntent", cases) == expected
    save(out / "requests.csv", trace)
    save(
        out / "frozen.csv",
        csv_rows(out / "frozen.csv")
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "requests.csv",
                "roles.csv",
                "report-fields.csv",
                "tail/routes.csv",
            )
        ],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
