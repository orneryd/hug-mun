"""Actor references for retrieval only. No source strings enter the graph."""

import re
from collections import defaultdict

from compound_actions import parse_parts, resolve
from fields_ingest import stem
from subject_infer import LETTERS, mentions

DDL = [
    "CREATE CONSTRAINT handle_key FOR (p:PersonHandle) REQUIRE p.uid IS NODE KEY",
    "CREATE INDEX handle_name FOR (p:PersonHandle) ON (p.scope,p.alias)",
    "CREATE INDEX actor_lookup FOR (a:ActorReading) ON (a.subject,a.action)",
]
PERSON = "CREATE (p:PersonHandle {uid:$uid,scope:$scope,alias:$alias})"
INSERT = """MATCH (p:PersonHandle {uid:$uid})
CREATE (a:ActorReading {scope:$scope,subject:$uid,action:$action,arm:$arm,
 source:$source,turn:$turn,status:$status})
CREATE (a)-[:POSSIBLE_ACTOR]->(p)"""
LOOKUP = """MATCH (a:ActorReading {subject:$uid,action:$action})-[:POSSIBLE_ACTOR]->(p:PersonHandle)
WHERE p.uid = $uid AND p.scope = $scope AND a.scope = $scope AND a.arm = $arm
RETURN a.turn, a.source, a.status ORDER BY a.turn DESC"""
BLOCK = {
    "i",
    "me",
    "my",
    "mine",
    "you",
    "your",
    "yours",
    "he",
    "him",
    "his",
    "she",
    "her",
    "hers",
    "we",
    "us",
    "our",
    "ours",
    "they",
    "them",
    "their",
    "theirs",
    "it",
    "its",
    "who",
    "whom",
    "whose",
    "this",
    "that",
    "one",
    "someone",
    "myself",
    "yourself",
    "himself",
    "herself",
    "itself",
    "themselves",
    "ourselves",
}
ASK = re.compile(
    r"^(?:(?:when|where|why|how) (?:did |has |had )?|did |has |had )?([a-z]+) (?:has |had )?([a-z]+)\b",
    re.IGNORECASE,
)
ARMS = ("explicit", "single", "qwen")


def alias(name):
    return (
        name.casefold()
        if re.fullmatch("[a-zA-Z]{2,25}", name) and name.casefold() not in BLOCK
        else ""
    )


def action(word):
    return {
        "paid": "pay",
        "took": "take",
        "went": "go",
        "brought": "bring",
        "sent": "send",
        "met": "meet",
        "got": "get",
    }.get(word, stem(word))


def rewrite(info, person):
    start, end = info["span"]
    s = info["raw"]
    name = alias(person["name"])
    if not name or s[start:end].lower() not in {"she", "he"}:
        return None
    value = s[:start] + name.capitalize() + s[end:]
    # Only consider the action whose actor starts at this exact substitution.
    events, _, _ = resolve(parse_parts("reading", 1, value, 0, len(value)), True)
    for event in events:
        actor = event["actor"]
        if (
            actor["lo"] == start
            and actor["names"] == [name]
            and actor["hi"] == start + len(name)
        ):
            return {
                "text": value,
                "action": action(event["verb"]),
                "subject": person["id"],
                "turn": info["turn"],
                "source": info["source"],
                "status": "provisional",
            }
    return None


class Index:
    def __init__(self, db):
        self.db = db
        self.people = {}
        self.by_name = defaultdict(set)
        self.trace = []
        for ddl in DDL:
            db.run(ddl)

    def register(self, scope, person):
        uid = person["id"]
        name = alias(person["name"])
        if not scope or not name or not re.fullmatch(r"[0-9a-f]{64}", uid):
            raise ValueError("invalid handle")
        if uid in self.people:
            if self.people[uid] != (scope, name):
                raise ValueError("conflicting handle")
            return
        self.db.run(PERSON, {"scope": scope, "uid": uid, "alias": name})
        self.people[uid] = (scope, name)
        self.by_name[scope, name].add(uid)

    def resolve(self, scope, name="", uid=""):
        # A supplied identifier still has to belong to the caller's scope.
        if uid:
            row = self.people.get(uid)
            return (
                uid
                if row and row[0] == scope and (not name or row[1] == alias(name))
                else ""
            )
        key = alias(name)
        if not key:
            return ""
        rows = self.db.run(
            "MATCH (p:PersonHandle {scope:$scope, alias:$alias}) RETURN p.uid",
            {"scope": scope, "alias": key},
        )
        assert {r[0] for r in rows} == self.by_name.get((scope, key), set())
        return rows[0][0] if len(rows) == 1 else ""

    def add(self, scope, arm, row):
        uid = self.resolve(scope, uid=row["subject"])
        if (
            not uid
            or arm not in ("single", "qwen")
            or row["status"] != "provisional"
            or not row["action"]
        ):
            raise ValueError("invalid actor reading")
        data = {k: row[k] for k in ("source", "turn", "action", "status")}
        self.db.run(INSERT, data | {"scope": scope, "uid": uid, "arm": arm})

    def find(self, scope, arm, uid, predicate):
        if (
            not uid
            or self.resolve(scope, uid=uid) != uid
            or arm not in ARMS
            or not predicate
        ):
            return []
        rows = self.db.run(
            LOOKUP, {"scope": scope, "arm": arm, "uid": uid, "action": predicate}
        )
        assert all(r[2] == "provisional" for r in rows)
        return rows

    def compile(self, scope, question):
        m = ASK.match(question.strip().casefold())
        if not m or (scope, m[1]) not in self.by_name:
            return "", ""
        return self.resolve(scope, m[1]), action(m[2])

    def ingest(self, scope, info, decision):
        options = mentions(scope, info["turn"], info)
        if decision not in ["U", *LETTERS[: len(options)]]:
            raise ValueError("unknown candidate")
        for person in options:
            self.register(scope, person)
        for arm, chosen in (
            ("single", options[0] if len(options) == 1 else None),
            ("qwen", options[LETTERS.index(decision)] if decision != "U" else None),
        ):
            reading = rewrite(info, chosen) if chosen else None
            if reading:
                self.add(scope, arm, reading)
            self.trace.append(
                {
                    "scope": scope,
                    "arm": arm,
                    "source": info["source"],
                    "chosen": chosen["id"] if chosen else "",
                    "reading": reading,
                }
            )
