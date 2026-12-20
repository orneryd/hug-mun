"""Calendar representatives, explicit pair constraints and civil clock alternatives."""

import re
from datetime import date
from functools import lru_cache

from date_links import RETRACT, clock_links
from event_year import AGO, CLOCK, RELAY, clock_reading, consensus
from field_retain import mentions

HORIZONS = (7, 31, 90, 180, 365)
MODES = ("explicit", "evidence", "same", *(f"d{x}" for x in HORIZONS))
SCOPE = re.compile(
    r"\b(?:in (?:the )?same|of (?:the )?same|later that|earlier that) (?:calendar )?(month|year)\b",
    re.IGNORECASE,
)
OFFSET = re.compile(
    r"\b(\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten) (day|week)s? (later|earlier|after|before)\b",
    re.IGNORECASE,
)
UNCERTAIN = re.compile(
    r"\b(?:if|unless|maybe|approximately|about|roughly|correction|probably|around|at least|at most|no more than|not|or|almost|nearly|over|under|business|working)\b|\?",
    re.IGNORECASE,
)
WORDS = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
]


def bind(x, y):
    """Use only visible wording. A nearby report timestamp is never an event anchor."""
    if x["turn"] != y["turn"]:
        return "separate", None
    first, second = sorted([x, y], key=lambda t: t["start"])
    if first["start"] == second["start"]:
        if len(first["dates"]) != 2:
            return "many", None
        text = first["text"]
    else:
        # Do not read the omitted separator or silently bridge an omitted clause.
        if (
            first["end"] != second["start"]
            or len(first["dates"]) != 1
            or len(second["dates"]) != 1
        ):
            return "gap", None
        text = first["text"] + second["text"]
    stamps = list(mentions(text))
    if len(stamps) != 2:
        return "many", None
    if UNCERTAIN.search(text):
        return "uncertain", None
    # An explicit link must be between the two dates or directly after the second.
    bridge = text[stamps[0][1] : stamps[1][0]]
    suffix = text[stamps[1][1] :]
    cues = list(SCOPE.finditer(bridge)) + list(SCOPE.finditer(suffix))
    offsets = list(OFFSET.finditer(bridge))
    if len(cues) + len(offsets) > 1:
        return "competing", None
    if cues:
        return cues[0][1].lower(), None
    if offsets:
        m = offsets[0]
        # Avoid unrelated durations, fractions, numeric ranges and unsigned comparisons.
        if re.search(r"[\d./–\-]$", bridge[: m.start()]):
            return "uncertain", None
        n = m[1].lower()
        amount = (int(n) if n.isdigit() else WORDS.index(n)) * (
            7 if m[2].lower() == "week" else 1
        )
        if amount <= 365:
            return "offset", amount
    return "none", None


@lru_cache(maxsize=4096)
def representatives(a, b):
    """One witness per (same civil year, signed distance). No guessed year leaves this function as fact."""
    if a[0] and b[0]:
        return ((a, b),)
    # For gaps <=365 days, two or more January boundaries are impossible.
    # A Gregorian 400-year period covers all possible adjacent-year patterns.
    base = a[0] or b[0]
    years = (base,) if base else range(2000, 2400)
    found = {}
    for y in years:
        for delta in (-1, 0, 1):
            u, v = (y + delta, y) if b[0] else (y, y + delta)
            try:
                start, end = date(u, *a[1:]), date(v, *b[1:])
            except ValueError:
                continue
            gap = (end - start).days
            if abs(gap) <= 365:
                found.setdefault((u == v, gap), ((u, *a[1:]), (v, *b[1:])))
    return tuple(found.values())


def permitted(a, b, worlds, distances, relation, offset, mode):
    """Filter graph-computed gaps. An unsupported partial date never passes evidence mode."""
    if len(worlds) != len(distances):
        raise ValueError("calendar path mismatch")
    if a[0] and b[0]:
        return list(distances)
    if mode == "explicit":
        return []
    if mode == "evidence":
        if relation == "offset":
            return [v for v in distances if v == offset]
        if relation == "month" and a[1] != b[1]:
            return []
        if relation not in ("year", "month"):
            return []
        mode = "same"
    if mode == "same":
        return [
            v for ((l, r), v) in zip(worlds, distances, strict=True) if l[0] == r[0]
        ]
    if mode not in MODES:
        raise ValueError(mode)
    return [v for v in distances if v <= int(mode[1:])]


def elapsed_clock(text, reference, receipt, limit):
    """Enumerate candidate delays in a half-open interval before receipt."""
    if limit not in (10, 720, 1440):
        raise ValueError(limit)
    if RELAY.search(text):
        return "relay", []
    if RETRACT.search(text):
        return "correction", []
    readings = []
    for r in clock_links(text):
        if r.kind == "R":
            continue
        if r.risk:
            return "qualified", []
        value = text[r.a : r.b].strip()
        if AGO.fullmatch(value):
            _, minute = clock_reading(value, reference, receipt, False)
            options = {receipt - minute} if minute is not None else set()
        else:
            m = CLOCK.fullmatch(value)
            if not m:
                raise ValueError("invalid clock span")
            suffix = (m[3] or "").lower()
            options = {
                (receipt + reference - ((int(m[1]) % 12 + 12 * pm) * 60 + int(m[2])))
                % 1440
                for pm in (0, 1)
                if not suffix or suffix == ("am", "pm")[pm]
            }
        valid = {x for x in options if 0 <= x < limit}
        if not valid:
            return "outside", []
        readings.append(valid)
    if not readings:
        return "unknown", []
    available = sorted(set.intersection(*readings))
    if not available:
        return "conflict", []
    return ("selected" if consensus(available) is not None else "ambiguous"), available
