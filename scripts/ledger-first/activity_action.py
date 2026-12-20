"""An activity can locate candidates. Evidence requires an action on this mention."""

from binding_rules import action
from claim_links import within
from comparable import compare, literal, supports, veto
from neighbor_trial import proof

ARMS = ("prior", "exact", "fill", "both")


def primary(words, code):
    v = literal(words, code, "action")
    return action(v[0]) if v else ""


def pointed(words, c):
    if not c or not c["lo"] or not within(c) or c["hi"] > len(words):
        return ""
    if "TARGET" in words and not c["lo"] <= words.index("TARGET") + 1 <= c["hi"]:
        return ""
    return action(words[c["action"] - 1].casefold())


def actor(words, code):
    return " ".join(literal(words, code, "actor"))


def summarize(words, code, claims):
    values = {pointed(words, c) for c in claims}
    values.discard("")
    return (
        primary(words, code),
        next(iter(values)) if len(values) == 1 else "",
        actor(words, code),
    )


def install_frames(db, windows, pointers, raw):
    rows = []
    ordered = {}
    for key, words in windows.items():
        code = pointers["source", key].get("a", {})
        items = sorted(
            raw["source", key].items(),
            key=lambda t: (str(t[1]["action"] or t[0]), t[0]),
        )
        claims = [c for _, c in items if c["state"] != "absent"]
        ordered[key] = [pointed(words, c) for c in claims]
        verb, alt, agent = summarize(words, code, claims)
        topic = " ".join(literal(words, code, "theme"))
        rows.append(
            {"uid": key, "topic": topic, "verb": verb, "secondary": alt, "agent": agent}
        )
    db.run(
        "CREATE CONSTRAINT activity_window FOR (m:ActivityMention) REQUIRE m.uid IS NODE KEY"
    )
    sql = """UNWIND $rows AS r CREATE (m:ActivityMention {uid:r.uid,topic:r.topic})
    -[:HAS_ACTION]->(:ActionReading {verb:r.verb,secondary:r.secondary,agent:r.agent})"""
    for i in range(0, len(rows), 80):
        db.run(sql, {"rows": rows[i : i + 80]})
    got = db.run(
        "MATCH (m:ActivityMention)-[:HAS_ACTION]->(a:ActionReading) RETURN m.uid,m.topic,a.verb,a.secondary,a.agent"
    )
    assert sorted(got) == sorted([list(r.values()) for r in rows])
    print(len(got), "activity and action frames read back", flush=True)
    return {k: (v, b, a) for k, _, v, b, a in got}, ordered


def related(q, m):
    # Retain conflict evidence even when the verbs differ.
    frame = compare(q | {"action": "topic"}, m | {"action": "topic"})
    return supports(frame), veto(frame)


def pair(symbols, q, m, x, y, direct, claim):
    def number(text):
        return symbols.setdefault(text, len(symbols))

    def reading(t):
        return {"primary": number(t[0]), "secondary": number(t[1])}

    same, blocked = related(q, m)
    return {
        "activity": same,
        "veto": blocked,
        "request": reading(x),
        "observed": reading(y),
        "actor": not x[2] or x[2] == y[2],
        "objectOK": all(q[k] <= m[k] for k in ("theme", "person", "order")),
        "direct": direct,
        "claim": number(claim),
    }


def decide(p, fill, strict):
    def verb(r):
        return r["primary"] or (r["secondary"] if fill else 0)

    v = verb(p["request"])
    ok = bool(
        p["activity"]
        and not p["veto"]
        and v
        and v == verb(p["observed"])
        and (not strict or (p["actor"] and p["objectOK"]))
    )
    return [ok, ok and p["direct"] and p["claim"] == v]


def modes(p):
    return [decide(p, False, False), decide(p, True, False), decide(p, True, True)]


def release(uid, ids):
    return bool(uid and ids == [uid])


def verify(pairs, choices):
    for i in range(0, max(len(pairs), len(choices)), 500):
        a, b = pairs[i : i + 500], choices[i : i + 500]
        assert proof("ActivityAction", {"pairs": a, "choices": b}) == [
            list(map(modes, a)),
            [release(*x) for x in b],
        ]
    print(
        len(pairs), "pairs and", len(choices), "fixed choices matched Lean", flush=True
    )
