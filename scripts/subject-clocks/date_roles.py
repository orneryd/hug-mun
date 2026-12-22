"""Only explicit full-day ranges. No inherited dates or invented endpoints."""

import re
from dataclasses import dataclass
from datetime import date, datetime

from event_intervals import terms

MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DAY = rf"(?:\d{{4}}-\d\d-\d\d|{MONTH}\s+\d{{1,2}},\s+\d{{4}})"
DATE = re.compile(rf"\b{DAY}\b", re.IGNORECASE)
WINDOW = re.compile(
    rf"\b(?:from\s+({DAY})\s+(?:to|through|till|until)\s+({DAY})|between\s+({DAY})\s+and\s+({DAY}))\b",
    re.IGNORECASE,
)
DISCUSS = re.compile(
    r"\b(?:brought up|bring up|mention(?:ed|s|ing)?|discuss(?:ed|ing|ion|ions)?|talk(?:ed|ing)? about|said|reported|recorded|wrote|told|reports? received)\b",
    re.IGNORECASE,
)
OCCUR = re.compile(
    r"\b(?:happen(?:ed)?|occur(?:red)?|finished|arrived|completed|launched|took place|started|saw|sighted|seen|paid|returned|moved|repaired)\b",
    re.IGNORECASE,
)
AS_OF = re.compile(
    r"(?:\b(?:today is|today['’]s date is|i am writing (?:this )?on|i['’]m writing (?:this )?on|this message is dated)\s*)$",
    re.IGNORECASE,
)
PAST = re.compile(
    r"\b(?:happened|occurred|finished|arrived|completed|launched|took place|started|saw|sighted|paid|returned|moved|repaired)\b[^.!?;\n]*?\bon\s*$",
    re.IGNORECASE,
)
UNSAFE = re.compile(
    r"\b(?:may|might|could|would|should|planned|scheduled|expected|if|not|never|wasn['’]t|hadn['’]t|didn['’]t|will|hope|want|due|by|maybe)\b",
    re.IGNORECASE,
)
META = {
    "discuss",
    "discussed",
    "discussion",
    "discussions",
    "discussing",
    "topics",
    "progress",
    "progressed",
    "summarize",
    "summary",
    "reconstruct",
    "various",
    "overall",
    "provide",
    "ideas",
    "ways",
    "different",
    "things",
    "key",
    "please",
    "give",
}


def parse_day(value):
    return (
        date.fromisoformat(value)
        if value[0].isdigit()
        else datetime.strptime(value, "%B %d, %Y").date()
    )


@dataclass(frozen=True)
class Query:
    subject: frozenset
    bounds: tuple
    axis: str


def query(text):
    # Discard a trailing separate instruction, never the topic around a date span.
    text = text.split("?", 1)[0]
    found = list(WINDOW.finditer(text))
    if len(found) != 1 or len(DATE.findall(text)) != 2:
        return None
    m = found[0]
    try:
        lo, hi = [parse_day(t) for t in m.groups() if t]
    except ValueError:
        return None
    if lo > hi:
        return None
    retained = text[: m.start()] + " " + text[m.end() :]
    subject = terms(OCCUR.sub(" ", DISCUSS.sub(" ", retained))) - META
    if not subject:
        return None
    axis = (
        "report"
        if DISCUSS.search(retained)
        else "event"
        if OCCUR.search(retained)
        else "unknown"
    )
    return Query(frozenset(subject), (lo, hi), axis)


def dates(text):
    """Return role, exact character span and clause terms. Treat as proposals."""
    for clause in re.finditer(r"[^.!?;\n]+[.!?;\n]?", text):
        part = clause[0]
        if part.rstrip().endswith("?") or UNSAFE.search(DATE.sub(" ", part)):
            continue
        hits = list(DATE.finditer(part))
        if len(hits) != 1:
            continue
        match = hits[0]
        try:
            stamp = parse_day(match[0])
        except ValueError:
            continue
        prefix = part[: match.start()]
        if AS_OF.search(prefix):
            role = "report"
        elif PAST.search(prefix):
            role = "event"
        else:
            continue
        yield (
            role,
            stamp,
            clause.start() + match.start(),
            clause.start() + match.end(),
            terms(prefix + " " + part[match.end() :]),
        )


def status(q, records, reverse=False):
    if q.axis == "unknown":
        return "unknown"
    axis = ("event" if q.axis == "report" else "report") if reverse else q.axis
    stamps = {
        day
        for role, day, _, _, words in records
        if role == axis and (role == "report" or words & q.subject)
    }
    if not stamps:
        return "unknown"
    if len(stamps) > 1:
        return "multiple"
    lo, hi = q.bounds
    return "inside" if lo <= next(iter(stamps)) <= hi else "outside"


def compare(a, b):
    """Relation of the first interval to the second, using closed endpoints."""
    if a is None or b is None:
        return None
    if a[0] > a[1] or b[0] > b[1]:
        raise ValueError("invalid interval")
    if a[1] < b[0]:
        return -1
    if b[1] < a[0]:
        return 1
    return 0 if a[0] == a[1] == b[0] == b[1] else None


def relation(axis, a, b):
    if axis not in ("report", "event"):
        return None
    return compare(a[axis], b[axis])
