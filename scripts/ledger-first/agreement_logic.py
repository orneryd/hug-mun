"""Single-valued scoped facts and quantitative agreement. No domain vocabulary in either rule."""

import unicodedata

from reader import digest
from subject_index import BLOCK


def key(scope, subject, role, field):
    if not all((scope, subject, role, field)):
        raise ValueError("missing key")
    return {"scope": scope, "subject": subject, "role": role, "field": field}


def claim(k, value, first, stop, recorded, retired, supported=True):
    if min(first, recorded) < 0 or stop <= first or retired <= recorded or not value:
        raise ValueError("invalid claim")
    return {
        "key": k,
        "value": value,
        "first": first,
        "stop": stop,
        "recorded": recorded,
        "retired": retired,
        "supported": supported,
    }


def visible(v, r):
    return (
        r["key"] == v["key"]
        and r["first"] <= v["atTime"] < r["stop"]
        and r["recorded"] <= v["cut"] < r["retired"]
        and r["supported"]
    )


def resolve(view, claims):
    values = {r["value"] for r in claims if visible(view, r)}
    return next(iter(values)) if len(values) == 1 else None


def permit(epsilon, measurements):
    if epsilon < 0 or any(r["radius"] < 0 for r in measurements):
        raise ValueError("negative bound")
    n = len(measurements)
    ids = {r["origin"] for r in measurements}
    if (
        n < 2
        or len(ids) != n
        or "" in ids
        or len({r["radius"] for r in measurements}) != 1
    ):
        return False
    values = [r["value"] for r in measurements]
    total = sum(values)
    return max(values) - min(values) <= epsilon and all(
        abs(total - n * r["value"]) <= n * r["radius"] for r in measurements
    )


def name_key(scope, name, kind):
    term = unicodedata.normalize("NFC", " ".join(name.split()).casefold())
    if term in BLOCK:
        raise ValueError("unbound pronoun")
    return key(scope, term, "designation", kind)


class Graph:
    """Append evidence for a fixed snapshot. Only explicit role designations use AKA."""

    def __init__(self, db):
        self.db = db
        db.run("CREATE INDEX keyed_facts FOR (k:ClaimKey) ON (k.coord)")
        db.run(
            "CREATE CONSTRAINT scoped_value FOR (v:ClaimValue) REQUIRE v.uid IS NODE KEY"
        )
        self.keys = set()
        self.values = set()

    def add(self, r, origin):
        k = r["key"]
        if not origin:
            raise ValueError("missing provenance")
        coord = digest(k)
        uid = digest([k["scope"], k["field"], r["value"]])
        params = {
            "coord": coord,
            "uid": uid,
            "origin": origin,
            "value": r["value"],
            "scope": k["scope"],
            **{x: r[x] for x in ("first", "stop", "recorded", "retired", "supported")},
        }
        if coord not in self.keys:
            self.db.run("CREATE (:ClaimKey {coord:$coord,scope:$scope})", params)
            self.keys.add(coord)
        if uid not in self.values:
            self.db.run(
                "CREATE (:ClaimValue {uid:$uid,val:$value,scope:$scope})", params
            )
            self.values.add(uid)
        edge = "AKA" if k["role"] == "designation" else "ASSERTS"
        self.db.run(
            """MATCH (k:ClaimKey {coord:$coord}), (v:ClaimValue {uid:$uid})
          CREATE (k)-[:"""
            + edge
            + """ {origin:$origin,lo:$first,hi:$stop,
          seen:$recorded,retired:$retired,supported:$supported}]->(v)""",
            params,
        )

    def read(self, v):
        k = v["key"]
        edge = "AKA" if k["role"] == "designation" else "ASSERTS"
        hits = self.db.run(
            """MATCH (k:ClaimKey {coord:$coord})-[e:"""
            + edge
            + """]->(x:ClaimValue)
            WHERE x.scope=$scope AND k.scope=$scope AND e.lo <= $at AND e.hi > $at
            AND e.seen <= $cut AND e.retired > $cut AND e.supported=true
            RETURN x.val,e.origin""",
            {
                "scope": k["scope"],
                "coord": digest(k),
                "at": v["atTime"],
                "cut": v["cut"],
            },
        )
        return sorted(hits)
