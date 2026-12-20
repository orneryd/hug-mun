"""Index complete civil-day mentions. PRECEDES is calendar order only."""

from collections import defaultdict
from datetime import date
from itertools import pairwise

from agreement_cypher import write_batches
from measure import save


def chain(db, lab, ledger):
    seen = defaultdict(set)
    refs = []
    uid = 0
    for scope, group in ledger.items():
        for items in group.values():
            for x in items:
                uid += 1
                if len(x["dates"]) != 1 or not x["dates"][0][0]:
                    continue
                tick = date(*x["dates"][0][:3]).toordinal()
                seen[scope].add(tick)
                refs.append((uid, scope, tick))
    days = []
    ids = {}
    edges = []
    for scope, stamps in seen.items():
        for tick in sorted(stamps):
            ids[scope, tick] = len(days) + 1
            days.append(
                {"id": len(days) + 1, "scope": scope, "start": tick, "stop": tick + 1}
            )
        for a, b in pairwise(sorted(stamps)):
            edges.append({"a": ids[scope, a], "b": ids[scope, b]})
    db.run("CREATE CONSTRAINT day_id FOR (n:Day) REQUIRE n.uid IS NODE KEY")
    db.run(
        "CREATE CONSTRAINT day_epoch FOR (n:Day) REQUIRE temporal.epoch(n.since,n.until) GROUP BY n.scope"
    )
    write_batches(
        db,
        "UNWIND $batch AS x CREATE (:Day {uid:x.id,scope:x.scope,since:x.start,until:x.stop})",
        days,
    )
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (a:Assertion {uid:x.a}) MATCH (b:Day {uid:x.b})
        CREATE (a)-[:DATED]->(b)""",
        [{"a": i, "b": ids[s, t]} for i, s, t in refs],
    )
    write_batches(
        db,
        """UNWIND $batch AS x MATCH (a:Day {uid:x.a}) MATCH (b:Day {uid:x.b})
        WHERE a.scope=b.scope AND a.until<=b.since CREATE (a)-[:PRECEDES]->(b)""",
        edges,
    )
    actual = db.run(
        "MATCH (a:Assertion)-[:DATED]->(b:Day) RETURN a.uid,b.scope,b.since"
    )
    assert sorted(map(tuple, actual)) == sorted(refs)
    arcs = db.run(
        "MATCH (a:Day)-[:PRECEDES]->(b:Day) RETURN a.uid,b.uid,b.since-a.since"
    )
    assert sorted(arcs) == sorted(
        [
            [e["a"], e["b"], days[e["b"] - 1]["start"] - days[e["a"] - 1]["start"]]
            for e in edges
        ]
    )
    save(
        lab / "chain.csv",
        [
            {
                "scopes": len(seen),
                "dated": len(actual),
                "days": len(days),
                "precedes": len(arcs),
            }
        ],
    )
    save(
        lab / "arcs.csv",
        [
            {"scope": days[a - 1]["scope"], "left": a, "right": b, "days": gap}
            for a, b, gap in sorted(arcs)
        ],
    )
    save(
        lab / "dated.csv",
        [{"assertion": i, "day": ids[s, t]} for i, s, t in sorted(actual)],
    )


def distance(edges, scope, left, right):
    here, goal = sorted((left, right))
    total = 0
    while here != goal:
        expected, nxt, delta = edges[here]
        if expected != scope or not here < nxt <= goal or delta <= 0:
            raise ValueError("invalid day chain")
        total += delta
        here = nxt
    return total
