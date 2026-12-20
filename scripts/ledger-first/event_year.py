"""Only another explicit date can anchor a sparse claim. Keep assumptions separate."""

import re
from datetime import date
from itertools import product

from choice_gate import check
from field_retain import mentions
from independent_search import terms
from witness_gate import role

REPEAT = re.compile(
    r"\b(?:each|every|annually|annual|again|recurring|usually|another|repeat\w*|yearly)\b",
    re.IGNORECASE,
)
UNCLEAR = re.compile(
    r"\b(?:roughly|around|about|approximately|unclear|possibly|some time)\b",
    re.IGNORECASE,
)
RELAY = re.compile(
    r"\b(?:relaying|repeating|they said|heard|reported by)\b", re.IGNORECASE
)
CLOCK = re.compile(r"\b(1[0-2]|0?[1-9]):([0-5]\d)\s*(am|pm)?\b", re.IGNORECASE)
AGO = re.compile(
    r"\b(\d+|one|two|three|four|five) minutes? (?:ago|back)\b", re.IGNORECASE
)


def consensus(values, blocked=False):
    return values[0] if not blocked and values and len(set(values)) == 1 else None


def signature(x):
    # Preserve subjects, numbers and negation. Remove just the recognized date.
    # NornicDB retains offsets for the whole statement and only the date triple.
    matches = list(mentions(x["text"]))
    if len(matches) != 1:
        return None
    a, b, m, d, y = matches[0]
    if [y, m, d] != x["dates"][0][:3]:
        return None
    text = x["text"][:a] + " <date> " + x["text"][b:]
    if len(terms(text.replace("<date>", ""))) < 2:
        return None
    return " ".join(text.casefold().strip(" .!").split())


def inspect(bank, idx, target):
    empty = {"full": 0, "day": 0, "related": 0, "exact": 0, "conflict": 0}
    x = bank[idx] if idx >= 0 else None
    status = check(x, target)
    if status != "year":
        return status, x["dates"][0][:3] if status == "accepted" else None, empty, []
    _, m, d = x["dates"][0][:3]
    others = [
        (i, y)
        for i, y in enumerate(bank)
        if y["turn"] != x["turn"] and len(y["dates"]) == 1 and y["dates"][0][0]
    ]
    same = [(i, y) for i, y in others if y["dates"][0][1:3] == [m, d]]
    linked = [(i, y) for i, y in same if y["role"] == x["role"] and not y["blocked"]]
    sig = signature(x)
    exact = [
        (i, y)
        for i, y in others
        if sig and signature(y) == sig and y["role"] == x["role"]
    ]
    conflict = any(y["blocked"] or y["dates"][0][1:3] != [m, d] for _, y in exact)
    years = [y["dates"][0][0] for _, y in exact]
    conflict |= len(set(years)) > 1
    counts = {
        "full": len(others),
        "day": len(same),
        "related": len(linked),
        "exact": len(exact),
        "conflict": int(conflict),
    }
    if x["blocked"] or REPEAT.search(x["text"]):
        reason = "uncertain"
    elif not target or role(target) != x["role"]:
        reason = "role"
    elif conflict:
        reason = "conflict"
    else:
        reason = "anchored" if years else "partial"
    value = consensus(years, reason != "anchored")
    stamp = [value or 0, m, d] if reason in ("anchored", "partial") else None
    return reason, stamp, counts, [i for i, _ in exact]


def alternatives(a, b):
    """Exact dates give a single path. Otherwise require one shared calendar year."""
    if not a or not b:
        return []
    if a[0] and b[0]:
        return [(a, b)]
    years = [a[0] or b[0]] if a[0] or b[0] else [2000, 2001]
    result = []
    for y in years:
        try:
            points = [[y, *p[1:]] for p in (a, b)]
            for point in points:
                date(*point)
        except ValueError:
            continue
        result.append(tuple(points))
    return result


def clock_reading(text, reference, received, conditional):
    """Minutes from a fixed local reference. A half-day window is a hypothesis."""
    if RELAY.search(text):
        return "relay", None
    if UNCLEAR.search(text):
        return "qualified", None
    choices = []
    for hit in AGO.finditer(text):
        n = hit[1].lower()
        delta = (
            int(n)
            if n.isdigit()
            else ["zero", "one", "two", "three", "four", "five"].index(n)
        )
        choices.append(received - delta)
    for hit in CLOCK.finditer(text):
        suffix = (hit[3] or "").lower()
        if not conditional and not suffix:
            return "unspecified", None
        if not conditional:
            # Explicit meridiem is relative to the fixture's dispatch day.
            minutes = (
                (int(hit[1]) % 12 + 12 * (suffix == "pm")) * 60
                + int(hit[2])
                - reference
            )
            if minutes > received:
                return "future", None
            choices.append(minutes)
            continue
        possibilities = []
        for day, pm in product((-1, 0, 1), ("am", "pm")):
            if suffix and suffix != pm:
                continue
            moment = (
                (int(hit[1]) % 12 + 12 * (pm == "pm")) * 60
                + int(hit[2])
                + day * 1440
                - reference
            )
            if 0 <= received - moment < 720:
                possibilities.append(moment)
        if len(possibilities) != 1:
            return "outside", None
        choices.extend(possibilities)
    if not choices:
        return "unknown", None
    value = consensus(choices)
    return ("conflict" if value is None else "selected"), value
