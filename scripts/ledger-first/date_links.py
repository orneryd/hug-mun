"""Split an assertion into independently addressable time links before querying."""

import re
from itertools import pairwise
from typing import NamedTuple

from choice_ingest import CONDITIONAL, STOP
from claim_scope import AMBIG, BOUND, CLOCK_CAUTION, DANGER, DEADLINE, DONE, SCHEDULE
from event_year import AGO, CLOCK, RELAY, clock_reading
from field_retain import mentions
from independent_search import terms
from joint_refs import ASK
from witness_gate import REJECT, role

BOUNDARY = re.compile(
    r"\b(?:before|after|ahead of|and|but|then|while|until|through|to|whereas|versus|with)\b|[,;:—–]|\s-\s",
    re.IGNORECASE,
)
PHASE = (
    re.compile(
        r"\b(?:start\w*|began|begin\w*|open\w*|depart\w*|launch\w*)\b", re.IGNORECASE
    ),
    re.compile(
        r"\b(?:end\w*|finish\w*|complet\w*|closed|arriv\w*|return\w*)\b", re.IGNORECASE
    ),
)
RANGE = re.compile(r"\b(from|between)\s*$", re.IGNORECASE)
CONNECT = re.compile(r"\s*(?:to|through|until|–|—|-)\s*", re.IGNORECASE)
REPORT = re.compile(
    r"\b(?:called|filed|reported|phoned|reporting|dispatch received)\b", re.IGNORECASE
)
RETRACT = re.compile(
    r"\b(?:correction|wrong time|not at|actually at|cancelled)\b", re.IGNORECASE
)


class Link(NamedTuple):
    lo: int
    hi: int
    a: int
    b: int
    kind: str
    phase: int
    risk: bool


def phase(text):
    start, end = (bool(p.search(text)) for p in PHASE)
    return int(start) - int(end)


def regions(text, offsets):
    edges = [0]
    for left, right in pairwise(offsets):
        b, a = left[1], right[0]
        found = BOUNDARY.search(text, b, a)
        edges.append(found.start() if found else b)
    edges.append(len(text))
    return zip(edges[:-1], edges[1:], offsets, strict=True)


def links(text, blocked=False, prior="", clock=False):
    if clock:
        offsets = sorted(m.span() for p in (CLOCK, AGO) for m in p.finditer(text))
    else:
        offsets = [x[:2] for x in mentions(text)]
    if not offsets:
        return []
    result = []
    inherited = re.split(r"[.!?;\n]", prior)[-1]
    risk = bool(
        blocked
        or DANGER.search(text)
        or STOP.search(text)
        or ASK.match(text)
        or "?" in text
        or CONDITIONAL.search(inherited)
    )
    for lo, hi, (a, b) in regions(text, offsets):
        part = text[lo:hi]
        prefix = text[lo:a]
        if clock:
            result.append(
                Link(
                    lo,
                    hi,
                    a,
                    b,
                    "R" if REPORT.search(part) else "O",
                    0,
                    bool(CLOCK_CAUTION.search(part)),
                )
            )
            continue
        kind = (
            "D"
            if DEADLINE.search(prefix)
            else "B"
            if BOUND.search(prefix)
            else "S"
            if SCHEDULE.search(prefix)
            else role(part)
        )
        # A list of dates must not turn into multiple confirmed actions.
        weak = not (kind in ("D", "S") or DONE.search(part))
        result.append(
            Link(
                lo,
                hi,
                a,
                b,
                kind,
                phase(part),
                bool(risk or weak or REJECT.search(part) or AMBIG.search(part)),
            )
        )
    if len(result) == 2 and not clock:
        lft, rgt = result
        intro = text[: lft.a]
        middle = text[lft.b : rgt.a]
        start = RANGE.search(intro)
        if start and (
            CONNECT.fullmatch(middle)
            if start[1].lower() == "from"
            else middle.strip().lower() == "and"
        ):
            # An interval names boundaries. Even an explicit one is not proof
            # of the activity having occurred.
            result = [
                lft._replace(kind="B", phase=1, risk=True),
                rgt._replace(kind="B", phase=-1, risk=True),
            ]
    if not clock:
        for i in range(1, len(result)):
            between = text[result[i - 1].b : result[i].a]
            if re.fullmatch(
                r"[ ,/]*(?:(?:and|or|&)\s+)?(?:on\s+)?", between, re.IGNORECASE
            ) and not (
                len(result) == 2
                and result[0].kind == result[1].kind == "B"
                and result[0].phase == 1
                and result[1].phase == -1
            ):
                for j in (i - 1, i):
                    result[j] = result[j]._replace(kind="L", risk=True)
    return result


def choose(scores):
    best = max(scores, default=0)
    return scores.index(best) + 1 if best and scores.count(best) == 1 else 0


def scores(text, group, target):
    want = role(target)
    side = phase(target)
    words = set(terms(target))
    out = []
    for r in group:
        if (
            not target
            or (
                r.kind != want
                and not (r.kind == "B" and side and r.phase == side and want == "O")
            )
            or (side and r.phase and side != r.phase)
        ):
            out.append(0)
            continue
        local = text[r.lo : r.a] + " " + text[r.b : r.hi]
        overlap = words.intersection(terms(local))
        out.append(1 + 4 * int(bool(side and side == r.phase)) + len(overlap))
    return out


def observation(text, group, reference, receipt, bounded):
    if RELAY.search(text):
        return "relay", None
    if RETRACT.search(text):
        return "correction", None
    if not group:
        return "unknown", None
    picked = []
    for link in group:
        if link.kind == "R":
            continue
        if link.risk:
            return "qualified", None
        reason, minute = clock_reading(
            text[link.a : link.b], reference, receipt, bounded
        )
        if minute is None:
            return reason, None
        picked.append(minute)
    if not picked:
        return "report_only", None
    if len(set(picked)) != 1:
        return "conflict", None
    return "selected", picked[0]


def clock_links(text):
    output = []
    for m in re.finditer(r"[^.!?]+[.!?]*", text):
        start = m.start()
        for r in links(m[0], clock=True):
            output.append(
                r._replace(
                    lo=start + r.lo, hi=start + r.hi, a=start + r.a, b=start + r.b
                )
            )
    return output
