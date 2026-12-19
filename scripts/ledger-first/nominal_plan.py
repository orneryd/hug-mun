"""Implicit calendar mentions. No event IDs, labels or question text at extraction."""

import re
from datetime import date

from answer_passages import linked
from neighbor_trial import proof
from participant_sensitivity import explicit
from revision_boundary import TITLE
from speech_roles import NEG, QUESTION, UNCERTAIN, parts

HEADS = {
    "appointment",
    "meeting",
    "session",
    "class",
    "lesson",
    "interview",
    "consultation",
    "visit",
    "checkup",
    "hearing",
    "call",
    "conference",
    "workshop",
    "rehearsal",
    "performance",
    "presentation",
    "ceremony",
    "exam",
    "test",
    "inspection",
    "reservation",
    "booking",
    "flight",
    "trip",
    "tour",
    "race",
    "game",
    "match",
    "concert",
    "wedding",
    "party",
    "brunch",
    "lunch",
    "dinner",
    "breakfast",
    "shift",
    "delivery",
    "pickup",
    "repair",
    "surgery",
    "procedure",
    "training",
    "event",
    "launch",
    "review",
    "assessment",
    "retreat",
}
ORDER = [
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
    "next",
    "last",
    "final",
]
OWNER = r"(?:my|our|the|[^\W\d_]+['’]s)"
ORD = "(?:" + "|".join(ORDER) + r"|\d+(?:st|nd|rd|th))"
NOUN = re.compile(
    rf"\b(?P<owner>{OWNER})\s+(?:(?P<ordinal>{ORD})\s+)?"
    r"(?P<topic>[\w-]+(?:\s+[\w-]+){0,3}?)"
    r"(?:\s+(?:with|at|in)\s+(?P<peer>[\w.'’-]+(?:\s+[\w.'’-]+){0,3}))?"
    r"(?:\s+is)?\s+(?:on|for)\s+TARGET\b",
    re.IGNORECASE,
)
RISK = (
    r"\b(?:if|unless|whether|assuming|imagine|wish|want|possible|possibility|potential|tentative|"
    r"suppose|provided|pending|possibly|probably|apparently|around|roughly|"
    r"before|after|since|by|until|instead|correction|other|or|alternative|"
    r"proposed|supposed|hypothetical|fake|missed|skipped|attended|finished|"
    r"completed|went|had|was|were|due|deadline|reschedul\w*|postpon\w*|"
    r"cancell?\w*|moved|denied|declined|book|forgot|forget|booked|scheduled|planned|held|would)\b"
)
BAD_MODIFIER = r"\b(?:is|and|to|for|in|of|the|our|my|with|on|at|a|an|another)\b"


def propose(p):
    ok = p["definite"] and p["activity"] and p["direct"] and not p["blocked"]
    return p["stamp"] if ok else 0


def extract(window, stamp, titles, checks):
    """Recognize one definite dated phrase. Retain possessors as cues only."""
    if titles:
        window = TITLE.sub(r"\1 ", window)
    span, a, b, conditional, question = parts(window)
    match = NOUN.search(span)
    if not match:
        return None
    topic = match["topic"].casefold()
    pos = (match["ordinal"] or "").lower()
    owner = match["owner"].casefold().replace("’", "'")
    peer = match["peer"] or ""
    left = span[: match.start()].strip()
    # A fronted question may have been separated by a comma. Do not use a
    # downstream question to negate an earlier assertion about the appointment.
    tokens = window.split()
    j = tokens.index("TARGET")
    start = max([i + 1 for i in range(j) if tokens[i] in ".!?;"] or [0])
    stop = next(
        (i for i in range(j + 1, len(tokens)) if tokens[i] in ".!?;"), len(tokens)
    )
    prefix = " ".join(tokens[start:a])
    tail = " ".join(tokens[b:stop])
    if re.match(r"^,\s+" + QUESTION, tail, re.IGNORECASE):
        tail = ""
    risk = f"{prefix} {span} {tail}".replace("’", "'")
    p = {
        "definite": owner in {"my", "the", "our"}
        or (
            match["owner"][0].isupper()
            and owner not in {"it's", "that's", "there's", "who's", "what's", "here's"}
        ),
        "activity": topic.split()[-1] in HEADS and not re.search(BAD_MODIFIER, topic),
        "direct": (not peer or all(t[0].isupper() for t in peer.split()))
        and not re.search(r"\b(?:and|or)\b", left, re.IGNORECASE),
        "blocked": bool(
            question
            or conditional
            or re.search(f"{RISK}|{UNCERTAIN}|{NEG}", risk, re.IGNORECASE)
        ),
        "stamp": stamp,
    }
    checks.append(p)
    if not propose(p):
        return None
    return {
        "owner": owner,
        "ordinal": pos,
        "topic": topic,
        "peer": peer.casefold(),
        "span": span,
        "stamp": stamp,
    }


def ingest(records, titles, checks):
    found = {}
    for r in records:
        date(r["year"] or 2000, r["month"], r["day"])
        stamp = 10000 * r["year"] + 100 * r["month"] + r["day"]
        plan = extract(r["window"], stamp, titles, checks)
        if plan:
            found[r["uid"]] = plan
    return found


def use(x):
    if not (
        x["plan"]
        and x["scope"] == x["expected"] > 0
        and x["grounded"]
        and x["topic"]
        and x["wantedOwner"] in (0, x["owner"])
        and x["wantedOrdinal"] in (0, x["ordinal"])
    ):
        return 0
    if x["requested"] == 4 and not x["extraRole"] and not x["existing"]:
        return 2
    return 1


def compare(plan, ref, q, f, existing):
    s = ref.casefold().replace("’", "'")
    owners = set(re.findall(r"\b(?:my|our|[^\W\d_]+'s)\b", s))
    positions = set(re.findall(rf"\b{ORD}\b", s))

    # Assign local codes for literal equality. No cross-scope identity is inferred.
    def codes(wanted, actual):
        return (int(bool(actual)), 0 if not wanted else 1 if wanted == {actual} else 2)

    owner, wanted_owner = codes(owners, plan["owner"])
    ordinal, wanted_ordinal = codes(positions, plan["ordinal"])
    peer_ref = re.search(r"\b(?:with|at|in)\s+(.+)", s)
    peer_ok = not peer_ref or bool(
        plan["peer"] and peer_ref[1].strip(" .?!").replace(".", "") == plan["peer"]
    )

    return {
        "plan": plan["stamp"],
        "scope": f["scope"],
        "expected": q["scope"],
        "grounded": f["grounded"],
        "topic": bool(
            peer_ok
            and re.search(r"\b" + re.escape(plan["topic"]) + r"\b", s)
            and linked(ref, plan["span"].lower())
        ),
        "owner": owner,
        "wantedOwner": wanted_owner,
        "ordinal": ordinal,
        "wantedOrdinal": wanted_ordinal,
        "requested": q["role"],
        "extraRole": bool(
            explicit(ref)
            or re.search(r"\b(?:rescheduled|postponed|moved|cancelled|canceled)\b", s)
        ),
        "existing": existing,
    }


def verify(phrases, requests):
    assert proof("NominalPlan", {"phrases": phrases, "requests": requests}) == [
        list(map(propose, phrases)),
        list(map(use, requests)),
    ]
