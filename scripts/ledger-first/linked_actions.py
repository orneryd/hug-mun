"""Scoped action mentions, direct dates and provisional links, shared with queries."""

import re
from collections import defaultdict

from client import DB
from fields_ingest import stem
from frame_infer import tokens
from neighbor_trial import proof
from nominal_plan import HEADS, ORDER
from revision_boundary import TITLE
from speech_roles import DEADLINE, NEG, UNCERTAIN, parts

GROUPS = {
    "prepare": "prepare preparing prepared preparation practicing practice study studying studied train training",
    "book": "book booked booking scheduled schedule scheduling planned plan decided decide",
    "move": "reschedule rescheduled postponed postpone",
    "start": "start started begin began beginning launched launch",
    "finish": "finished finish finishing complete completed completion ended end",
    "attend": "visit visited attend attended attending went joined",
    "pay": "pay paid paying purchased bought",
    "invite": "invite invited invitation",
    "submit": "submitted submit sent applied filed",
    "receive": "receive received got collected",
    "meet": "met meet",
    "repair": "fixed repaired fix",
    "cancel": "cancelled canceled cancel",
    "report": "said told reported",
    "observe": "saw observed witnessed",
}
KINDS = {k: v for v, words in GROUPS.items() for k in words.split()}
ACTUAL = {
    "attended",
    "went",
    "visited",
    "joined",
    "paid",
    "purchased",
    "bought",
    "submitted",
    "sent",
    "applied",
    "filed",
    "received",
    "collected",
    "met",
    "fixed",
    "repaired",
    "started",
    "began",
    "launched",
    "finished",
    "completed",
    "ended",
    "saw",
    "observed",
    "witnessed",
}
DECISION = {"booked", "scheduled", "decided", "cancelled", "canceled"}
STOP = {
    "the",
    "and",
    "for",
    "from",
    "that",
    "when",
    "how",
    "what",
    "who",
    "which",
    "with",
    "would",
    "should",
    "could",
    "between",
    "after",
    "before",
    "days",
    "weeks",
    "months",
    "many",
    "much",
    "time",
    "long",
    "did",
    "had",
    "have",
    "has",
    "was",
    "were",
    "been",
    "are",
    "does",
    "this",
    "those",
    "about",
    "into",
    "then",
    "than",
    "their",
    "they",
    "her",
    "him",
    "his",
    "our",
    "she",
    "them",
    "its",
}


def words(text):
    return [w.casefold() for w in tokens(text)]


def features(text):
    return {
        stem(w) for w in words(text) if (len(w) > 2 or w.isnumeric()) and w not in STOP
    }


def order(ws):
    hits = [ORDER.index(w) + 1 for w in ws if w in ORDER]
    return hits[0] if len(hits) == 1 else 99 if hits else 0


def frame(text):
    ws = words(text)
    return [
        (i, KINDS.get(w, w)) for i, w in enumerate(ws, 1) if w in KINDS or w in HEADS
    ]


def extract(r, scope):
    window = TITLE.sub(r"\1 ", r["window"])
    span, _, _, conditional, question = parts(window)
    ws = words(span)
    pos = ws.index("target") if ws.count("target") == 1 else -1
    heads = frame(span)
    if pos < 1 or not heads:
        return [], []
    blocked = bool(
        question
        or conditional
        or re.search(
            rf"{NEG}|{UNCERTAIN}|{DEADLINE}|\b(?:OTHER|will|if|or|around|approximately|roughly|almost|intend|hope|until|before|after|by|since|due|allegedly|instead|correction|actually not)\b",
            span,
            re.IGNORECASE,
        )
    )
    before = [i for i, _ in heads if i < pos]
    rows = []
    for i, k in heads:
        word = ws[i - 1]
        # Positions are local to this masked mention, not canonical event identities.
        key = r["uid"] * 1000 + i
        assert 0 < i < 1000
        role = (
            2
            if k == "finish"
            else 3
            if word in DECISION
            else 1
            if word in ACTUAL
            else 4
            if word in HEADS
            else 0
        )
        adjacent = pos >= 2 and ws[pos - 1] in ("on", "for") and before[-1:] == [i]
        # Only a single first-person predicate with a directly attached 'on' can
        # authorize an answer. A task noun after it owns its own provisional day.
        direct = bool(
            adjacent
            and ws[pos - 1] == "on"
            and len(heads) == 1
            and i == 2
            and ws[0] == "i"
            and word in ACTUAL | DECISION
            and not blocked
            and order(ws) != 99
            and not set(ws[i:pos])
            & {"and", "but", "when", "to", "that", "for", "because", "while"}
        )
        rows.append(
            {
                "key": key,
                "uid": r["uid"],
                "scope": scope,
                "turn": r["turn"],
                "kind": k,
                "role": role,
                "ordinal": order(ws),
                "certain": int(not blocked),
                "direct": int(direct),
                "owner": key if adjacent and not blocked else 0,
            }
        )
    edges = []
    if (
        len(rows) == 2
        and ws[heads[0][0] - 1] in KINDS
        and ws[heads[1][0] - 1] in HEADS
        and not blocked
    ):
        between = set(ws[heads[0][0] : heads[1][0] - 1])
        if not between & {
            "and",
            "but",
            "then",
            "when",
            "while",
            "because",
            "target",
            "or",
        }:
            edges.append((rows[0]["key"], rows[1]["key"]))
    return rows, edges


def graph(lab, records):
    scopes = {k: i for i, k in enumerate(sorted({r["scope"] for r in records}), 1)}
    rows = []
    links = []
    for r in records:
        group, edges = extract(r, scopes[r["scope"]])
        rows.extend(group)
        links.extend(edges)
    result = defaultdict(list)
    with DB(lab / "ledgerprobe", lab / "actions.log") as db:
        db.run("CREATE CONSTRAINT action_key FOR (n:Action) REQUIRE n.key IS NODE KEY")
        db.run("CREATE INDEX action_scope FOR (n:Action) ON (n.scope,n.kind)")
        db.run(
            "CREATE CONSTRAINT action_epoch FOR (n:Action) REQUIRE temporal.epoch(n.since,n.until) GROUP BY n.key"
        )
        for j in range(0, len(rows), 80):
            db.run(
                """UNWIND $batch AS b CREATE (:Action {key:b.key,uid:b.uid,scope:b.scope,since:b.turn,
                kind:b.kind,role:b.role,ordinal:b.ordinal,certain:b.certain,direct:b.direct,owner:b.owner})""",
                {"batch": rows[j : j + 80]},
            )
        if links:
            db.run(
                """UNWIND $pairs AS b MATCH (a:Action {key:b.a}) MATCH (z:Action {key:b.z})
                WHERE a.scope=z.scope AND a.uid=z.uid CREATE (a)-[:ABOUT]->(z)""",
                {"pairs": [{"a": a, "z": z} for a, z in links]},
            )
        for cut in (0, max(r["turn"] for r in rows)):
            observed = db.run(
                """MATCH (a:Action)-[:ABOUT]->(b:Action)
                WHERE a.since <= $cut AND b.since <= $cut RETURN a.key,b.key""",
                {"cut": cut},
            )
            assert sorted(map(tuple, observed)) == sorted(links if cut else [])
            got = db.run(
                """MATCH (a:Action) WHERE a.since <= $cut AND (a.until IS NULL OR $cut<a.until)
            RETURN a.key,a.uid,a.scope,a.since,a.kind,a.role,a.ordinal,a.certain,a.direct,a.owner""",
                {"cut": cut},
            )
            assert sorted(got) == sorted(
                [list(r.values()) for r in rows if r["turn"] <= cut]
            )
    for row in got:
        x = dict(zip(rows[0], row, strict=True))
        result[x["uid"]].append(x)
    return result, sorted(map(tuple, observed)), scopes


def eligible(x):
    return bool(
        x["scope"] == x["queryScope"] > 0
        and x["dateOwner"] == x["key"] > 0
        and x["role"] == x["wantedRole"] > 0
        and x["wantedOrdinal"] in (0, x["ordinal"])
        and x["source"]
        and x["certain"]
        and x["consistent"]
        and x["direct"]
    )


def choose(x):
    return x["existing"] or (x["keys"][0] if len(x["keys"]) == 1 else 0)


def verify(checks, picks):
    for i in range(0, max(len(checks), len(picks)), 1000):
        batch = {"checks": checks[i : i + 1000], "picks": picks[i : i + 1000]}
        assert proof("LinkedAction", batch) == [
            list(map(eligible, batch["checks"])),
            list(map(choose, batch["picks"])),
        ]
