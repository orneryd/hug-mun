"""Provisional event relations and query-side ranking. No date or actor copying."""

from collections import defaultdict
from itertools import combinations, product

from binding_rules import checks, select, usable
from client import DB
from neighbor_trial import proof

METHODS = ("ties", "stage", "distinct", "linked")
# Different verbs can occupy a common stage. The originals remain available for verification.
PHASES = {
    "register": "register",
    "enrol": "register",
    "enroll": "register",
    "book": "reserve",
    "reserv": "reserve",
    "schedule": "schedule",
    "reschedul": "reschedule",
    "plan": "plan",
    "decid": "decide",
    "cancel": "cancel",
    "invit": "invite",
    "invite": "invite",
    "attend": "attend",
    "particip": "attend",
    "join": "attend",
    "finish": "complete",
    "complet": "complete",
    "end": "complete",
    "conclud": "complete",
    "start": "start",
    "launch": "start",
    "begin": "start",
    "prepar": "prepare",
    "preparat": "prepare",
    "submit": "submit",
    "submiss": "submit",
}
IGNORE = {
    "target",
    "other",
    "have",
    "will",
    "would",
    "been",
    "go",
    "get",
    "want",
    "need",
    "plan",
    "with",
    "from",
    "that",
    "about",
    "just",
    "after",
    "before",
    "first",
    "last",
    "when",
    "this",
    "which",
    "there",
    "also",
} | set(PHASES)


def phase(verb, kind):
    return f"{kind}/{PHASES.get(verb, verb)}" if verb and kind else ""


def edge(x, y):
    a, b = x["fields"], y["fields"]
    details = (
        (x["terms"] & y["terms"])
        - IGNORE
        - {a["head"], a["action"], b["action"], a["actor"], b["actor"]}
    )
    incompatible = (
        a["position"] and b["position"] and a["position"] != b["position"]
    ) or (
        a["role"] == b["role"]
        and a["actor"]
        and b["actor"]
        and a["actor"] != b["actor"]
    )
    return {
        "scope": x["scope"],
        "otherScope": y["scope"],
        "left": x["uid"],
        "right": y["uid"],
        "first": phase(a["action"], a["timeRole"]),
        "second": phase(b["action"], b["timeRole"]),
        "object": a["head"],
        "otherObject": b["head"],
        "actor": a["actor"],
        "otherActor": b["actor"],
        "detail": any(len(w) >= 4 or w.isdigit() for w in details),
        "conflict": bool(incompatible),
    }


def related(e):
    return bool(
        e["scope"]
        and e["scope"] == e["otherScope"]
        and 0 < e["left"] != e["right"] > 0
        and e["first"]
        and e["second"]
        and e["first"] != e["second"]
        and e["object"]
        and e["object"] == e["otherObject"]
        and not e["conflict"]
        and (e["detail"] or e["actor"] and e["actor"] == e["otherActor"])
    )


def build(prior, lab, panels):
    # Each candidate pair is computed from two source slots only. Neither query text nor keys enter here.
    proposals = {}
    for _, _, local in panels:
        by_head = defaultdict(list)
        for slots in local.values():
            for x in slots:
                if x["fields"]["head"]:
                    by_head[x["fields"]["head"]].append(x)
        for group in by_head.values():
            for a, b in combinations(sorted(group, key=lambda x: x["uid"]), 2):
                proposals[a["uid"], b["uid"]] = edge(a, b)
    accepted = [r for r in proposals.values() if related(r)]
    nodes = {
        r[k]: {"uid": r[k], "scope": r["scope"], "stage": r[stage]}
        for r in accepted
        for k, stage in [("left", "first"), ("right", "second")]
    }
    with DB(prior / "ledgerprobe", lab / "stages.log") as db:
        db.run("CREATE CONSTRAINT action_slot FOR (a:Stage) REQUIRE a.uid IS NODE KEY")
        values = list(nodes.values())
        for i in range(0, len(values), 80):
            db.run(
                "UNWIND $rows AS r CREATE (:Stage {uid:r.uid,scope:r.scope,kind:r.stage})",
                {"rows": values[i : i + 80]},
            )
        for i in range(0, len(accepted), 80):
            db.run(
                """UNWIND $rows AS r MATCH (a:Stage {uid:r.left}) MATCH (b:Stage {uid:r.right})
              WHERE a.scope=b.scope AND a.kind<>b.kind CREATE (a)-[:POSSIBLE_SAME_EVENT]->(b)""",
                {"rows": accepted[i : i + 80]},
            )
        got = db.run(
            "MATCH (a:Stage)-[:POSSIBLE_SAME_EVENT]->(b:Stage) RETURN a.uid,b.uid"
        )
        assert sorted(got) == sorted([[r["left"], r["right"]] for r in accepted])
    print(len(proposals), "comparisons", len(got), "provisional edges", flush=True)
    return {tuple(row) for row in got}, list(proposals.values())


def bonus(t):
    # A time match without a matching activity carries less information.
    want = phase(t["verb"], t["kind"])
    got = phase(t["action"], t["timeRole"])
    return (
        2
        if want and want == got
        else -1
        if t["kind"] and t["timeRole"] and t["kind"] != t["timeRole"]
        else 0
    )


def revised(pool):
    return [((points + bonus(t), fields), x, t) for (points, fields), x, t in pool]


def reward(a, b, edges, required):
    _, x, t = a
    _, y, u = b
    pair = tuple(sorted((x["uid"], y["uid"])))
    matches = sum(checks(z)["object"] and bonus(z) > 0 for z in (t, u))
    return int(pair in edges and matches >= required)


def joint(left, right, edges, required=2):
    # Retain a side only if all optimal distinct pairs agree on it.
    if not left or not right:
        return [select(left), select(right)], 0
    best = {}
    links = 0
    for a, b in product(left, right):
        if a[1]["uid"] == b[1]["uid"]:
            continue
        extra = reward(a, b, edges, required)
        links += extra
        score = (a[0][0] + b[0][0] + extra, a[0][1] + b[0][1])
        for side, x in enumerate((a, b)):
            slot = (side, x[1]["uid"])
            best[slot] = max(best.get(slot, score), score)
    if not best:
        return [None, None], 0
    result = []
    for side, pool in enumerate((left, right)):
        # Keep the entire competing set for the older unique-owner check.
        low = (min(s[0] for s in best.values()) - 1, 0)
        result.append(
            select([(best.get((side, x["uid"]), low), x, t) for _, x, t in pool])
        )
    return result, links


def sighting(r):
    return r["observed"] if r["observed"] <= r["received"] <= r["cut"] else 0


def own_day(p):
    return p["day"] if usable(p) else 0


def verify_stages(edges, picks, reports):
    for i in range(0, max(len(edges), len(picks), len(reports)), 800):
        es, ps, rs = [rows[i : i + 800] for rows in (edges, picks, reports)]
        assert proof("Stages", {"edges": es, "picks": ps, "reports": rs}) == [
            [related(e) for e in es],
            [own_day(p) for p in ps],
            [sighting(r) for r in rs],
        ]
    print(
        len(edges),
        "edges",
        len(picks),
        "selected days",
        len(reports),
        "report clocks matched Lean",
        flush=True,
    )
