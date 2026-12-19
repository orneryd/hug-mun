"""Append schedule claims and separately version evidence for their ancestry."""

from collections import defaultdict
from itertools import chain

from revision_rules import linked

REPLACEMENTS = """MATCH (r:ScheduleRevision)-[:PROPOSES]->(s:Schedule)
WHERE r.since <= $cut AND s.since <= $cut
RETURN r.uid,s.stamp,s.scope,r.since"""
LINKS = """MATCH (r:ScheduleRevision)-[:HAS_LINK]->(l:RevisionLink)-[:PREVIOUS]->(s:Schedule)
WHERE r.since <= $cut AND s.since <= $cut AND l.since <= $cut AND (l.until IS NULL OR $cut < l.until)
RETURN r.uid,s.uid,l.since,l.evidence"""


def setup(db, plans, revisions):
    assert not plans.keys() & revisions.keys()
    for kind, prop in (
        ("Schedule", "uid"),
        ("ScheduleRevision", "uid"),
        ("RevisionLink", "evidence"),
    ):
        db.run(
            f"CREATE CONSTRAINT key_{kind} FOR (n:{kind}) REQUIRE n.{prop} IS NODE KEY"
        )
    db.run(
        "CREATE CONSTRAINT lifetimes FOR (l:RevisionLink) REQUIRE temporal.epoch(l.since,l.until) GROUP BY l.evidence"
    )
    db.run("CREATE INDEX revision_time FOR (r:ScheduleRevision) ON (r.since)")
    scopes = {}
    batch = []
    for x in chain(plans.values(), revisions.values()):
        scope = scopes.setdefault(x["scope"], len(scopes) + 1)
        batch.append(
            {"uid": x["uid"], "stamp": x["stamp"], "scope": scope, "since": x["turn"]}
        )
    for j in range(0, len(batch), 80):
        db.run(
            """UNWIND $batch AS b CREATE (:Schedule {uid:b.uid,scope:b.scope,stamp:b.stamp,since:b.since})""",
            {"batch": batch[j : j + 80]},
        )
    if revisions:
        db.run(
            """UNWIND $ids AS id MATCH (s:Schedule {uid:id})
            CREATE (:ScheduleRevision {uid:id,since:s.since})-[:PROPOSES]->(s)""",
            {"ids": list(revisions)},
        )
    return scopes


def attach(db, plans, revisions, new, old, since, evidence, *, cited=False):
    """A citation is a separate grounded input. Conflicting identifiers cannot be overridden."""
    newer = revisions[new]
    earlier = (plans | revisions)[old]
    a, b = earlier["key"], newer["key"]
    if (
        earlier["scope"] != newer["scope"]
        or earlier["turn"] >= newer["turn"]
        or since < newer["turn"]
        or (a and b and a != b)
        or not (cited or (a and a == b))
    ):
        return False
    db.run(
        """MATCH (r:ScheduleRevision {uid:$new}) MATCH (s:Schedule {uid:$old})
        CREATE (r)-[:HAS_LINK]->(:RevisionLink {since:$since,evidence:$evidence})-[:PREVIOUS]->(s)""",
        {"new": new, "old": old, "since": since, "evidence": evidence},
    )
    return True


def by_identifier(db, plans, revisions):
    index = defaultdict(list)
    for p in chain(plans.values(), revisions.values()):
        if p["key"]:
            index[p["scope"], p["key"]].append(p)
    evidence = 0
    for r in revisions.values():
        for p in index[r["scope"], r["key"]]:
            if p["turn"] < r["turn"]:
                evidence += 1
                assert attach(
                    db, plans, revisions, r["uid"], p["uid"], r["turn"], evidence
                )
    return evidence


def withdraw(db, evidence, until):
    rows = db.run(
        """MATCH (l:RevisionLink {evidence:$id}) WHERE l.until IS NULL AND l.since < $until
        SET l.until=$until RETURN l.evidence""",
        {"id": evidence, "until": until},
    )
    assert rows == [[evidence]]


def snapshot(db, cut, checks):
    all_days = {
        uid: (stamp, scope, turn)
        for uid, stamp, scope, turn in db.run(
            "MATCH (s:Schedule) WHERE s.since <= $cut RETURN s.uid,s.stamp,s.scope,s.since",
            {"cut": cut},
        )
    }
    changes = {
        uid: (stamp, scope, turn)
        for uid, stamp, scope, turn in db.run(REPLACEMENTS, {"cut": cut})
    }
    assert all(all_days[u] == v for u, v in changes.items())
    parents = defaultdict(set)
    children = defaultdict(set)
    links = db.run(LINKS, {"cut": cut})
    for new, old, _, _ in links:
        parents[new].add(old)
        children[old].add(new)
    confirmed = {}
    for new, old, since, _ in links:
        day, scope, tick = changes[new]
        previous, other, earlier = all_days[old]
        # Cypher already excluded withdrawn or future links.
        check = {
            "oldId": old,
            "newId": new,
            "oldScope": other,
            "newScope": scope,
            "oldDay": previous,
            "newDay": day,
            "earlier": earlier,
            "reported": tick,
            "since": since,
            "untilTick": 0,
            "cut": cut,
            "grounded": True,
            "parents": len(parents[new]),
            "children": len(children[old]),
        }
        checks.append(check)
        if linked(check):
            confirmed[new] = old
    return all_days, changes, confirmed
