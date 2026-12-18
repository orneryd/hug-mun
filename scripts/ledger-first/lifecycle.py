"""Append-only booking snapshots and observations. Dates carry their own precision."""

import re
from datetime import date

from fields_ingest import STAMP, calendar_fields
from neighbor_trial import proof
from reader import digest

UNSAFE = re.compile(
    r"""["“”?;]|\b(?:might|maybe|if|didn't|didn’t|not|never|would|could|should|or|and|said|reported|hope|expect|before|after|until|instead|summary)\b""",
    re.IGNORECASE,
)
CUE = re.compile(
    r"\b(?:booked|scheduled|rescheduled|postponed|arranged|cancelled|canceled|moved|decided|attended|went to|finished|completed|have|got)\b",
    re.IGNORECASE,
)
ACT = r"(?P<actor>i|[a-z]+)(?:['’]ve)? (?:already |just )?"
WHEN = r"(?:on @(?P<when>\d+),? )?"
THING = r"(?P<subject>[\w'’ -]{2,110}?)"
DUE = r"@\d+(?: at \d{1,2}(?::\d{2})?(?: ?[ap]m)?)?"
RULES = [
    (
        "book",
        WHEN
        + ACT
        + r"(?:booked|scheduled|arranged) "
        + THING
        + r" for (?P<value>"
        + DUE
        + r")",
    ),
    (
        "book",
        ACT
        + r"decided on @(?P<when>\d+) to (?:schedule|book|arrange) "
        + THING
        + r" for (?P<value>"
        + DUE
        + r")",
    ),
    ("book", ACT + r"(?:have|has|got) " + THING + r" on (?P<value>" + DUE + r")"),
    (
        "move",
        WHEN
        + ACT
        + r"(?:rescheduled|moved|postponed) "
        + THING
        + r"(?: from @(?P<old>\d+))? to (?P<value>"
        + DUE
        + r")",
    ),
    ("cancel", WHEN + ACT + r"cancell?ed " + THING + r"(?: for @(?P<old>\d+))?"),
    (
        "occur",
        ACT
        + r"(?:attended|completed|finished|went to) "
        + THING
        + r" on (?P<value>"
        + DUE
        + r")",
    ),
]
RULES = [(k, re.compile(p)) for k, p in RULES]
APPT = re.compile(
    r"\b(?:call|interview|session|appointment|reservation|meeting|conference|class|visit|workshop|event|consultation|booking|trip|flight|repair|inspection|presentation|lesson|exam|party|dinner|lunch|webinar|training|workout|surgery|checkup|concert|tour|ceremony)\b"
)


def stamp(s):
    x = calendar_fields(s)
    if not x["day"]:
        return ""
    prefix = f"{x['year']:04d}" if x["year"] else "-"
    return f"{prefix}-{x['month']:02d}-{x['day']:02d}"


def ordinal(value):
    return (
        date.fromisoformat(value).toordinal()
        if value and not value.startswith("--")
        else 0
    )


def canonical(text):
    return re.sub(r"^(?:my|our|the|a|an) ", "", text.casefold().strip())


def extract(text):
    s = " ".join(text.strip(" .!").split())
    if not CUE.search(s) or UNSAFE.search(s) or len(s) > 350 or "@" in s:
        return None
    stamps = []

    def tag(m):
        v = stamp(m[0])
        if not v:
            return m[0]
        stamps.append(v)
        return "@" + str(len(stamps) - 1)

    clean = STAMP.sub(tag, s).casefold()
    for kind, rule in RULES:
        m = rule.fullmatch(clean)
        if not m:
            continue
        parts = m.groupdict()
        actor = m["actor"]
        if actor != "i" and (
            actor in {"we", "they", "he", "she", "it", "you"}
            or not re.search(r"\b" + re.escape(actor.capitalize()) + r"\b", s)
        ):
            return None
        subject = canonical(m["subject"])
        if not subject or subject in {"it", "him", "her", "them", "this", "that"}:
            return None
        if re.search(r"\b(?:have|has|got) ", clean) and not APPT.search(subject):
            return None

        def field(key, parts=parts):
            value = parts.get(key)
            return stamps[int(value.split()[0].strip("@"))] if value else ""

        when, old, value = map(field, ("when", "old", "value"))
        if when and not ordinal(when):
            return None
        if when and ordinal(value) and ordinal(when) > ordinal(value):
            return None
        return (
            kind,
            actor,
            subject,
            ordinal(value if kind == "occur" else when),
            old,
            value,
        )
    return None


def change(t):
    e = t["edit"]
    rows = [
        s
        for s in t["rows"]
        if all(s[k] == e[k] for k in ("scope", "actor", "subject"))
        and (not e["old"] or e["old"] == s["slot"])
    ]
    if len(rows) != 1:
        return None
    s = rows[0]
    if (
        s["cancelled"]
        or s["actual"]
        or s["tick"] >= e["tick"]
        or 0 < e["atDay"] < s["latest"]
    ):
        return None
    base = s | {"tick": e["tick"]}
    if e["kind"] == "occur" and e["value"]:
        return base | {"actual": e["value"]}
    base["latest"] = max(s["latest"], e["atDay"])
    if e["kind"] == "cancel":
        return base | {"cancelled": True, "slot": ""}
    if e["kind"] == "move" and e["value"] and e["value"] != s["slot"]:
        return base | {"slot": e["value"]}
    return None


def verify(t):
    if (
        all(t[k] for k in ("explicit", "roleOK", "scopeOK", "target"))
        and t["candidates"].count(t["target"]) == 1
    ):
        return t["target"]
    return None


def propose(p):
    xs = p["names"]
    return (
        xs[0] if len(xs) == 1 and xs[0] and p["context"] and not p["disputed"] else None
    )


def check(edits, links, proposals):

    result = proof(
        "Lifecycle", {"edits": edits, "links": links, "proposals": proposals}
    )
    assert result == [
        list(map(change, edits)),
        list(map(verify, links)),
        list(map(propose, proposals)),
    ]


class Calendar:
    def __init__(self, scope):
        self.scope = scope
        self.events = []
        self.live = {}
        self.tests = []

    def add(self, turn, text, parsed=None):
        info = parsed or extract(text)
        if not info:
            return
        kind, actor, subject, at_day, old, value = info
        tick = len(self.events) + 1
        uid = digest([self.scope, tick, turn, text])
        e = {
            "kind": kind,
            "actor": actor,
            "subject": subject,
            "scope": self.scope,
            "tick": tick,
            "old": old,
            "atDay": at_day,
            "value": value,
        }
        if kind == "book":
            snap = {
                "uid": uid,
                "scope": self.scope,
                "actor": actor,
                "subject": subject,
                "tick": tick,
                "decision": at_day,
                "latest": at_day,
                "slot": value,
                "cancelled": False,
                "actual": "",
            }
        else:
            t = {"edit": e, "rows": list(self.live.values())}
            self.tests.append(t)
            snap = change(t)
        parent = ""
        if snap:
            target = snap["uid"]
            if target in self.live:
                parent = self.events[self.live[target]["tick"] - 1]["id"]
            self.live[target] = snap
        self.events.append(
            e
            | {
                "id": uid,
                "turn": turn,
                "source": text,
                "state": snap,
                "previous": parent,
            }
        )

    def view(self, cut):
        return {
            e["state"]["uid"]: e["state"]
            for e in self.events
            if e["turn"] <= cut and e["state"]
        }


def reading(events, uid, cut):
    trace = [
        e
        for e in events
        if e["turn"] <= cut and e["state"] and e["state"]["uid"] == uid
    ]
    if not trace:
        return None
    s = trace[-1]["state"]
    revision = next(e for e in reversed(trace) if e["kind"] != "occur")
    return {
        "decision": s["decision"],
        "slot": s["slot"],
        "actual": s["actual"],
        "cancelled": s["cancelled"],
        "changed": revision["atDay"],
    }
