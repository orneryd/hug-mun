"""Materialize evidence-local role edges alongside the frozen Episode graph."""

from collections import defaultdict
from itertools import combinations

from measure import save
from participant_roles import Role, extract, key, pair, relation, revision

WRITE = """UNWIND $batch AS b MATCH (e:Evidence {uid:b.uid})
MATCH (p:Participant {pid:b.actor})
CREATE (p)-[:IN_ROLE {kind:b.role,mode:b.mode}]->(e)"""
READ = """MATCH (p:Participant)-[r:IN_ROLE]->(e:Evidence)
WHERE e.since <= $tick AND (e.until IS NULL OR $tick < e.until)
RETURN e.uid,p.pid,r.kind,r.mode"""


class Participants:
    def __init__(self, records, out):
        self.raw = {r["uid"]: r for r in records}
        self.out = out
        self.names = {}
        self.roles = defaultdict(list)
        self.claims = {}
        self.pairs = []
        self.checks = []

    def number(self, scope, name):
        return self.names.setdefault((scope, name), len(self.names) + 1)

    def enrich(self, db, spans, rows):
        bindings = []
        details = []
        scopes = defaultdict(list)
        for row in rows:
            uid = row["uid"]
            rec = self.raw[uid]
            scope = rec["scope"]
            span = spans[uid]
            claim = row | {
                "scope": scope,
                "turn": rec["turn"],
                "key": key(span),
                "revision": revision(span),
            }
            self.claims[uid] = claim
            scopes[scope].append(uid)
            details.append(
                {
                    "uid": uid,
                    "has_key": int(bool(claim["key"])),
                    "revision": int(claim["revision"]),
                }
            )
            for name, k, mode in extract(span):
                bindings.append(
                    {
                        "uid": uid,
                        "actor": self.number(scope, name),
                        "role": k,
                        "mode": mode,
                    }
                )
        db.run(
            "CREATE CONSTRAINT participant_key FOR (p:Participant) REQUIRE p.pid IS NODE KEY"
        )
        db.run(
            "UNWIND $ids AS id CREATE (:Participant {pid:id})",
            {"ids": list(self.names.values())},
        )
        for j in range(0, len(bindings), 60):
            db.run(WRITE, {"batch": bindings[j : j + 60]})
        for tick in (0, max(r["since"] for r in rows)):
            read = db.run(READ, {"tick": tick})
            assert sorted(read) == sorted(
                [
                    list(x.values())
                    for x in bindings
                    if self.raw[x["uid"]]["turn"] <= tick
                ]
            )
        for uid, actor, k, mode in sorted(read):
            self.roles[uid].append((actor, k, mode))
        summary = []
        for ids in scopes.values():
            for u, v in combinations(ids, 2):
                p = pair(self.claims[u], self.claims[v])
                self.pairs.append(p)
                summary.append(
                    {"left": u, "right": v, "relation": relation(p).name.lower()}
                )
        save(
            self.out / "participants.csv",
            [
                {
                    "uid": x["uid"],
                    "actor": x["actor"],
                    "role": Role(x["role"]).name.lower(),
                    "mode": x["mode"],
                }
                for x in bindings
            ],
        )
        save(self.out / "claims.csv", details)
        counts = defaultdict(int)
        for r in summary:
            counts[r["relation"]] += 1
        save(
            self.out / "relations.csv",
            [{"relation": k, "pairs": v} for k, v in sorted(counts.items())],
        )
