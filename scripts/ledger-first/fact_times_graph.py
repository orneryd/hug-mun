"""Compile typed interval requests into parameterized NornicDB traversals."""

from collections import defaultdict

from client import DB
from fact_times import ROLES, evaluate

# History comparisons intentionally include superseded records at their original slots.
GUARD = """WHERE a.scope=b.scope AND a.slot<>b.slot AND a.since<=$cut AND b.since<=$cut
 AND a.value>0 AND b.value>0 AND a.kind=$first AND b.kind=$second
 AND $leftOk=true AND $rightOk=true AND $duration=true"""
RESULT = """RETURN abs(b.value-a.value) AS gap"""


def compile_query(first, second, revision):
    # Only fixed names from the enum, never a word supplied by a user or the model.
    start = f"""MATCH (:Statement)-[:{ROLES[first]}]->(a:TimeFact {{uid:$a}})
 MATCH (:Statement)-[:{ROLES[second]}]->(b:TimeFact {{uid:$b}})"""
    if revision:
        return (
            start
            + " MATCH (b)-[:SUPERSEDES]->(a) "
            + GUARD
            + " AND a.kind=b.kind AND a.since<b.since AND a.kind IN [3,4] AND a.slot=$parent AND b.slot=$child AND $same=true "
            + RESULT
        )
    return start + " " + GUARD + " " + RESULT


def install(db, panels):
    db.run("CREATE CONSTRAINT time_id FOR (v:TimeFact) REQUIRE v.uid IS NODE KEY")
    db.run(
        "CREATE CONSTRAINT time_life FOR (v:TimeFact) REQUIRE temporal.epoch(v.since,v.until) GROUP BY v.scope,v.track,v.kind"
    )
    db.run("CREATE INDEX time_type FOR (v:TimeFact) ON (v.scope,v.kind)")
    groups = defaultdict(list)
    edges = []
    for scope, (facts, parents) in panels.items():
        until = {p: facts[c]["since"] for c, p in parents.items()}
        assert len(until) == len(parents)
        for slot, f in facts.items():
            root = slot
            while root in parents:
                assert facts[parents[root]]["since"] < facts[root]["since"]
                root = parents[root]
            uid = f"{scope}/{slot}"
            groups[f["role"]].append(
                {
                    "uid": uid,
                    "scope": scope,
                    "slot": slot,
                    "track": root,
                    "kind": f["role"],
                    "since": f["since"],
                    "until": until.get(slot),
                    "value": f["value"],
                }
            )
            if slot in parents:
                edges.append({"old": f"{scope}/{parents[slot]}", "new": uid})
    for k, rows in groups.items():
        sql = """UNWIND $rows AS r CREATE (:Statement {ref:r.uid})-[:TYPE_NAME]->(:TimeFact {uid:r.uid,scope:r.scope,slot:r.slot,track:r.track,
        kind:r.kind,since:r.since,until:r.until,value:r.value})""".replace(
            "TYPE_NAME", ROLES[k]
        )
        for i in range(0, len(rows), 80):
            db.run(sql, {"rows": rows[i : i + 80]})
    for i in range(0, len(edges), 80):
        db.run(
            """UNWIND $rows AS r MATCH (a:TimeFact {uid:r.old}) MATCH (b:TimeFact {uid:r.new})
        WHERE a.scope=b.scope AND a.track=b.track AND a.kind=b.kind AND a.until=b.since
        CREATE (b)-[:SUPERSEDES]->(a)""",
            {"rows": edges[i : i + 80]},
        )
    got = db.run("MATCH (b:TimeFact)-[:SUPERSEDES]->(a:TimeFact) RETURN a.uid,b.uid")
    assert sorted(got) == sorted([[e["old"], e["new"]] for e in edges])
    for k, rows in groups.items():
        got = db.run(
            f"MATCH (:Statement)-[:{ROLES[k]}]->(v:TimeFact) RETURN v.uid,v.since,v.value,v.kind"
        )
        assert sorted(got) == sorted(
            [[r["uid"], r["since"], r["value"], k] for r in rows]
        )
    print(
        {ROLES[k]: len(v) for k, v in groups.items()},
        len(edges),
        "revision links",
        flush=True,
    )


def execute(db, r):
    a, b = r["a"], r["b"]
    query = compile_query(a["requested"], b["requested"], r["revision"])

    def uid(f):
        return f"{f['scope']}/{f['slot']}"

    rows = db.run(
        query,
        {
            "a": uid(a),
            "b": uid(b),
            "cut": r["cut"],
            "first": a["requested"],
            "second": b["requested"],
            "leftOk": a["supported"] and a["unique"],
            "rightOk": b["supported"] and b["unique"],
            "duration": r["duration"],
            "parent": r["parent"],
            "child": r["child"],
            "same": r["sameSubject"],
        },
    )
    assert len(rows) <= 1
    result = rows[0][0] if rows else None
    assert result == evaluate(r)[2], (r, result)
    return result


def run(probe, lab, panels, requests):
    with DB(probe / "ledgerprobe", lab / "facts.log") as db:
        install(db, panels)
        return [execute(db, r) for r in requests]
