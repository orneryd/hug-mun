"""Local participant binding with offsets into one immutable report."""

import re
from datetime import date

from fields_ingest import STAMP, calendar_fields
from independent_gate import day
from neighbor_trial import proof
from premise_ingest import PRESENT
from reader import digest

JOIN = re.compile(r"(?:,\s+|\s+)(and(?:\s+then)?|then|but|while)\s+", re.IGNORECASE)
WHO = (
    r"(?:I|[Ww]e|[Tt]hey|[Ss]he|[Hh]e|(?:[Mm]y|[Oo]ur|[Tt]he) [a-z]+|[A-Z][a-z]{1,24})"
)
SUBJECT = re.compile(rf"(?P<actor>{WHO}(?: and {WHO})?)(?:['’]ve)?\s+")
START = re.compile(
    r"(?:(?:have|has|had)\s+)?(?:(?:also|already|just|finally|recently|successfully)\s+)*(?P<verb>[a-z]{2,})\b"
)
PAST = {
    "ate",
    "became",
    "began",
    "broke",
    "brought",
    "built",
    "bought",
    "came",
    "caught",
    "chose",
    "dealt",
    "did",
    "drew",
    "drank",
    "drove",
    "fell",
    "felt",
    "flew",
    "found",
    "gave",
    "got",
    "grew",
    "had",
    "heard",
    "held",
    "kept",
    "knew",
    "left",
    "lost",
    "made",
    "met",
    "paid",
    "put",
    "ran",
    "read",
    "rode",
    "saw",
    "sold",
    "sent",
    "set",
    "slept",
    "spoke",
    "spent",
    "stood",
    "took",
    "told",
    "understood",
    "went",
    "won",
    "wrote",
}
BLOCK = {
    "have",
    "has",
    "got",
    "did",
    "will",
    "shall",
    "should",
    "could",
    "might",
    "may",
    "must",
    "can",
    "would",
    "never",
    "not",
    "didn't",
    "planned",
    "intended",
    "hoped",
    "wanted",
    "expected",
    "decided",
    "scheduled",
    "going",
}
STOP = re.compile(
    r"\b(?:never|not|no longer|might|allegedly|maybe|perhaps|possibly|supposed|planned|scheduled|intended|expected|almost|will|would|could|should|until|instead|didn['’]t|wasn['’]t|haven['’]t|or)\b",
    re.IGNORECASE,
)
OUTER = re.compile(
    r"""["“”?\n;]|\b(?:if|unless|assuming|imagine|wish|correction|retract\w*|summary|recap|summarized|according to|said|told|reported|claimed|quoted|heard that|wrote that|suppose)\b""",
    re.IGNORECASE,
)
RESERVED = {
    "it",
    "you",
    "that",
    "this",
    "what",
    "why",
    "when",
    "how",
    "who",
    "then",
    "after",
    "before",
    "once",
    "later",
    "finally",
    "today",
    "yesterday",
    "tomorrow",
}
PRONOUN = {"he", "she", "they", "we"}


APPOINTMENT = re.compile(
    r"(have|has|got) (?:a |an |the |my |our )?(?:[\w-]+ ){0,3}(?:meeting|appointment|call|interview|visit|reservation|session|booking|conference)\b",
    re.IGNORECASE,
)


def head(text, start, initial):
    m = SUBJECT.match(text, start)
    offset = m.end() if m else start
    if not m and initial:
        return None
    actor = None
    if m:
        names = [s.lower().replace(" ", "_") for s in m["actor"].split(" and ")]
        if any(s in RESERVED for s in names) or len(set(names)) != len(names):
            return None
        actor = {"names": names, "lo": start, "hi": m.end("actor")}
    # Possession of an appointment is not proof of attending it.
    planned = APPOINTMENT.match(text, offset)
    if planned:
        return actor, offset, planned[1]
    v = START.match(text, offset)
    if not v:
        return None
    verb = v["verb"]
    if verb in PRESENT:
        return None
    if not (verb.endswith("ed") and len(verb) >= 4 or verb in PAST | BLOCK):
        return None
    return actor, v.start("verb"), verb


def eligible(x, p):
    return (
        p["source"] == x["source"] and p["seq"] + 1 == x["seq"] and p["hi"] <= x["lo"]
    )


def emit(t):
    x, p = t["item"], t["prev"]
    actor = x["actor"]
    if actor is None and p and t["inheritActor"] and eligible(x, p):
        actor = p["actor"]
    if not (
        x["allowed"]
        and x["verb"]
        and actor
        and actor["names"]
        and actor["lo"] < actor["hi"] <= x["lo"] < x["hi"]
    ):
        return None, ""
    order = ""
    if p and eligible(x, p):
        a, b = p["day"], x["day"]
        if 0 < b < a:
            order = "" if t["sequence"] else "reverse"
        elif t["sequence"] or 0 < a < b:
            order = "forward"
    return x | {"actor": actor}, order


def check(cases):
    for start in range(0, len(cases), 2000):
        batch = cases[start : start + 2000]
        expected = []
        for t in batch:
            x, direction = emit(t)
            expected.append([x and x["actor"], direction])
        assert proof("Compound", batch) == expected


def local_day(clause):
    if not STAMP.search(clause):
        return 0
    cal = calendar_fields(clause)
    return day(cal) if cal["relation"] == "on" else 0


def parse_parts(scope, turn, raw, start, stop):
    """A conjunction starts another action only if a predicate follows."""
    text = raw[start:stop]
    if not text or len(text) > 1200 or OUTER.search(text):
        return []
    first = head(raw[:stop], start, True)
    if not first:
        return []
    segments = [(start, first, False)]
    end = []
    floor = first[1] + len(first[2])
    for m in JOIN.finditer(raw, start, stop):
        if m.start() < floor:
            continue
        h = head(raw[:stop], m.end(), False)
        if h is None:
            continue
        end.append(m.start())
        segments.append((m.end(), h, m[1].lower().endswith("then")))
        floor = h[1] + len(h[2])
    end.append(stop)
    out = []
    source = digest([scope, turn, start, stop, text])
    for seq, ((lo, (actor, pred, verb), order), hi) in enumerate(
        zip(segments, end, strict=True)
    ):
        body = raw[lo:hi]
        item = {
            "source": source,
            "seq": seq,
            "lo": pred,
            "hi": hi,
            "actor": actor,
            "verb": verb,
            "day": local_day(body),
            "allowed": (
                verb not in BLOCK or verb == "got" and not APPOINTMENT.match(raw, pred)
            )
            and not STOP.search(body),
        }
        out.append({"item": item, "sequence": order, "begin": lo})
    return out


def resolve(parts, inherit):
    events, links, tests = [], [], []
    prev = None
    for part in parts:
        t = {
            "item": part["item"],
            "sequence": part["sequence"],
            "prev": prev,
            "inheritActor": inherit,
        }
        tests.append(t)
        x, order = emit(t)
        if order:
            a, b = len(events) - 1, len(events)
            links.append(f"{a}<{b}" if order == "forward" else f"{b}<{a}")
        if x:
            events.append(
                x | {"begin": part["begin"], "inherited": part["item"]["actor"] is None}
            )
        prev = x
    return events, links, tests


def render(x):
    label = "+".join(x["actor"]["names"]) + " " + x["verb"]
    return label + (" " + date.fromordinal(x["day"]).isoformat() if x["day"] else "")
