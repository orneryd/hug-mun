"""Keep source claims separate from sensitivity analyses, in an isolated store."""

import json
import sys
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from measure import save, sha
from witness import inputs


def run(s, notes, prior, out):
    stress = out / "stress"
    items, _, _, texts = inputs(notes, s / "repeated-events-v1/windows")
    claims = {
        r["id"]: {
            "rid": r["id"],
            "text": texts[i]["text"],
            "lo": r["lo"],
            "hi": r["hi"],
            "received": r["received"],
        }
        for i, r in items.items()
    }
    cut = max(c["received"] for c in claims.values())
    cases = []
    decisions = []
    expected = []
    summary = []
    for folder in (stress, stress / "outside"):
        assert (
            sha(folder / "conditional.json")
            == csv_rows(folder / "conditional-seal.csv")[0]["sha256"]
        )
        test = load_json(folder / "conditional.json")
        scored = csv_rows(folder / "challenges.csv")
        for key, views in test.items():
            source, delta = key.split(":")
            if not int(delta) and folder != stress:
                continue
            cases.append(
                {
                    "key": key,
                    "cut": cut,
                    "shift": int(delta),
                    "synthetic": bool(int(delta)),
                    "target": source,
                }
            )
            # The entire set of source claims is input, including unmodified ones.
            for policy, result in views.items():
                status = (
                    "review"
                    if views["strict"]["status"] == "conflict"
                    else "conditional"
                )
                verdict = {
                    "key": key,
                    "policy": policy,
                    "count": result["alternatives"],
                    "status": status,
                    "suggestion": result["names"].get(source) or "unresolved",
                }
                decisions.append(verdict)
                for r in claims.values():
                    expected.append(
                        (
                            r["rid"],
                            key,
                            policy,
                            status,
                            verdict["count"],
                            verdict["suggestion"],
                        )
                    )
        for policy in ("strict", "bounded", "hold_then_bounded"):
            rows = [r for r in scored if int(r["minutes"]) and r["method"] == "strict"]
            policies = {
                (r["report"], r["minutes"]): r
                for r in scored
                if r["method"] == "bounded"
            }
            observed = []
            for r in rows:
                v = policies[r["report"], r["minutes"]]
                observed.append(
                    r
                    if policy == "strict"
                    or (policy == "hold_then_bounded" and r["status"] == "conflict")
                    else v
                )
            summary.append(
                {
                    "shift": abs(int(rows[0]["minutes"])),
                    "policy": policy,
                    "trials": len(rows),
                    "conflicts": sum(r["status"] == "conflict" for r in observed),
                    "wrong_order_trials": sum(
                        int(r["order_wrong"]) > 0 for r in observed
                    ),
                    "wrong_vehicle_trials": sum(
                        int(r["names_wrong"]) > 0 for r in observed
                    ),
                    **{
                        k: sum(int(r[k]) for r in observed)
                        for k in (
                            "order_right",
                            "order_wrong",
                            "order_held",
                            "names_right",
                            "names_wrong",
                            "names_held",
                        )
                    },
                }
            )
    native = prior / "reports/vehiclesRun/vehicles/native"
    with DB(native / "probe", out / "ledger.log") as db:
        write_batches(
            db,
            """UNWIND $batch AS z CREATE (:Report {rid:z.rid, received:z.received, body:z.text})
            -[:STATES]->(:ReportedClaim {earliest:z.lo,latest:z.hi})""",
            list(claims.values()),
        )
        write_batches(
            db,
            """UNWIND $batch AS z CREATE (:Scenario {sid:z.key, asOf:z.cut, target:z.target,shiftMinutes:z.shift,synthetic:z.synthetic})""",
            cases,
        )
        db.run("MATCH (c:ReportedClaim),(h:Scenario) CREATE (c)-[:INPUT_TO]->(h)")
        write_batches(
            db,
            """UNWIND $batch AS z MATCH (h:Scenario {sid:z.key})
            CREATE (h)-[:EVALUATED_UNDER]->(:ConditionalResult {policy:z.policy,alternatives:z.count,proposedVehicle:z.suggestion,status:z.status})""",
            decisions,
        )
        records = db.run("""MATCH (r:Report)-[:STATES]->(c:ReportedClaim)-[:INPUT_TO]->(h:Scenario)-[:EVALUATED_UNDER]->(d:ConditionalResult)
            RETURN r.rid,h.sid,d.policy,d.status,d.alternatives,d.proposedVehicle""")
        assert sorted(map(tuple, records)) == sorted(expected)
        raw = db.run(
            "MATCH (r:Report)-[:STATES]->(c:ReportedClaim) RETURN r.rid,r.body,r.received,c.earliest,c.latest"
        )
        assert sorted(raw) == sorted(
            [
                [r[k] for k in ("rid", "text", "received", "lo", "hi")]
                for r in claims.values()
            ]
        )
        query = Path(__file__).with_name("inspect.cypher").read_text()
        fields = (
            "received",
            "start",
            "end",
            "shift",
            "simulated",
            "assumption",
            "histories",
            "vehicle",
            "status",
        )
        example = []
        for k in claims:
            assert db.run(query, {"source": k, "cut": cut - 1}) == []
            values = db.run(query, {"source": k, "cut": cut})
            assert len(values) == sum(2 for v in cases if v["target"] == k)
            example.extend(
                {"report": k, **dict(zip(fields, v, strict=True))}
                for v in sorted(values)
            )
    save(out / "ledger.csv", example)
    save(out / "risk.csv", summary)


def load_json(path):
    return json.loads(path.read_text())


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
