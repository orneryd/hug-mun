"""Store candidate events separately from source-bound claims, then read them back."""

from claim_links import link
from comparable import signature
from reader import digest

PROPS = (
    "uid",
    "claim",
    "stated",
    "anchored",
    "cue",
    "aligned",
    "lo",
    "hi",
    "predicate",
    "connector",
    "state",
)


def install_claims(db, windows, prior, raw):
    events = {}
    rows = []
    for key, words in windows.items():
        action = signature(words, prior["source", key].get("a", {}))["action"]
        for side, c in raw["source", key].items():
            if c["state"] == "absent":
                continue
            # Local mention, never a global merge by action or name.
            uid = key + "/" + side
            event = key + "/" + str(c["action"]) if c["action"] else uid
            events[event] = {"uid": event, "action": c["action"]}
            rows.append(
                {
                    "uid": uid,
                    "event": event,
                    "source": key,
                    "lo": c["lo"],
                    "hi": c["hi"],
                    "predicate": c["predicate"],
                    "connector": c["cue"],
                    "state": c["state"],
                    **link(words, c, action),
                }
            )
    db.run("CREATE CONSTRAINT event_key FOR (e:EventMention) REQUIRE e.uid IS NODE KEY")
    db.run("CREATE CONSTRAINT claim_key FOR (c:TimeClaim) REQUIRE c.uid IS NODE KEY")
    items = list(events.values())
    for i in range(0, len(items), 80):
        db.run(
            "UNWIND $rows AS r CREATE (:EventMention {uid:r.uid,action:r.action})",
            {"rows": items[i : i + 80]},
        )
    props = ",".join(f"{k}:r.{k}" for k in PROPS)
    sql = (
        """UNWIND $rows AS r MATCH (e:EventMention {uid:r.event})
    CREATE (e)-[:HAS_CLAIM]->(c:TimeClaim {"""
        + props
        + """})-[:SUPPORTED_BY]->(:EvidenceSpan {source:r.source,lo:r.lo,hi:r.hi})"""
    )
    for i in range(0, len(rows), 80):
        db.run(sql, {"rows": rows[i : i + 80]})
    got = db.run(
        "MATCH (e:EventMention)-[:HAS_CLAIM]->(c:TimeClaim)-[:SUPPORTED_BY]->(v:EvidenceSpan) RETURN e.uid,v.source,"
        + ",".join("c." + k for k in PROPS)
        + ",v.lo,v.hi"
    )
    assert sorted(got) == sorted(
        [[r[k] for k in ("event", "source", *PROPS, "lo", "hi")] for r in rows]
    )
    archive = {key: [] for key in windows}
    for _, key, *data in sorted(got):
        row = dict(zip(PROPS, data[:-2], strict=True))
        archive[key].append(
            {k: row[k] for k in ("claim", "stated", "anchored", "cue", "aligned")}
        )
    print(
        len(events),
        "event mentions",
        len(rows),
        "claims and spans read back",
        flush=True,
    )
    return archive


def sources(s, notes):
    from comparable_luna import jobs

    return {digest(words): words for p, words in jobs(s, notes) if p == "source"}
