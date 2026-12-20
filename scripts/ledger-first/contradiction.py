"""Compare like fields. An absent or incomparable value never supplies a veto."""

import calendar
import re
from dataclasses import dataclass

from binding_rules import action, ordinal
from fact_times import DUE, SCHEDULED
from field_retain import mentions
from neighbor_trial import proof
from qualified_rules import matches
from reconsider import strength
from speech_roles import parts
from stage_rules import PHASES

# These small vocabularies name disjoint types in the constructed controls.
# They are imperfect proxies for a single site or object in natural language.
VENUE = {
    "house": "home",
    "home": "home",
    "bookstore": "bookstore",
    "library": "library",
    "airport": "airport",
    "clinic": "clinic",
    "hospital": "hospital",
    "office": "office",
    "school": "school",
    "cafe": "cafe",
    "café": "cafe",
    "park": "park",
    "gym": "gym",
    "garage": "garage",
    "restaurant": "restaurant",
    "hotel": "hotel",
    "museum": "museum",
}
OBJECT = {
    "bike": "bicycle",
    "bicycle": "bicycle",
    "car": "car",
    "truck": "truck",
    "laptop": "laptop",
    "phone": "phone",
    "camera": "camera",
    "tablet": "tablet",
    "motorcycle": "motorcycle",
}
ADDRESS = {
    "meet",
    "met",
    "invite",
    "visit",
    "call",
    "ask",
    "tell",
    "email",
    "contact",
    "pay",
    "hire",
    "interview",
}
NUM = {"first": 1, "second": 2, "third": 3}
OMIT = {
    "i",
    "he",
    "she",
    "they",
    "we",
    "it",
    "them",
    "him",
    "her",
    "me",
    "my",
    "our",
    "when",
    "after",
    "before",
    "then",
    "while",
    "you",
    "the",
    "a",
    "an",
    "with",
    "and",
    "but",
    "so",
    "on",
    "at",
    "in",
    "can",
    "did",
    "how",
    "who",
    "what",
    "which",
    "target",
    "other",
}
OMIT.update(w.casefold() for w in (*calendar.month_name, *calendar.day_name))
FIELD_NAMES = (
    "actor",
    "person",
    "object",
    "serial",
    "place",
    "order",
    "day",
    "year",
    "role",
)


def canon(w):
    key = action(w.lower())
    return "meet" if key == "met" else PHASES.get(key, key)


def one(values):
    group = set(values)
    return next(iter(group)) if len(group) == 1 else ""


def name(token):
    return (
        token.casefold()
        if token.istitle() and token.isalpha() and token.casefold() not in OMIT
        else ""
    )


def fields(tokens, verb, role, day=0, year=0):
    """Compare explicit names only in the same grammatical position."""
    low = [t.casefold() for t in tokens]
    text = " ".join(low)
    result = {"day": day, "year": year, "role": role}
    points = [i for i, t in enumerate(low) if verb and canon(t) == verb]
    if len(points) != 1:
        return result
    pos = points[0]
    if pos and low[pos - 1] not in ("was", "were", "been", "is", "are"):
        result["actor"] = name(tokens[pos - 1])
    tail = low[pos + 1 :]
    if verb in ADDRESS and tail:
        p = pos + 1 + int(tail[0] == "with")
        if p < len(tokens):
            result["person"] = name(tokens[p])
    # A bare personal name can be an alias. Only different explicit IDs
    # are exclusive in the strict arm. Names are a separate diagnostic.
    venues = []
    for i, t in enumerate(tail):
        if t in VENUE and set(tail[max(0, i - 5) : i]) & {"at", "inside", "in"}:
            venues.append(VENUE[t])
    result["place"] = one(venues)
    result["object"] = one(OBJECT[t] for t in tail if t in OBJECT)
    serials = re.findall(
        r"\b(ticket|case|unit|order|asset|invoice|room|flight|field|vehicle) (?:number |id )?(?:# )?([a-z]*\d+[a-z0-9]*)\b",
        text,
    )
    if len(serials) == 1:
        result["serial"] = serials[0]
    result["order"] = NUM.get(ordinal(tokens), 0)
    return result


@dataclass
class Endpoint:
    verb: str
    expected: dict
    aliases: set
    reading: object
    ask: tuple


def aliases(words):
    pairs = set()
    for i, t in enumerate(words):
        if t.lower() == "aka" and 0 < i < len(words) - 1:
            a, b = name(words[i - 1]), name(words[i + 1])
            if a and b:
                pairs.add(frozenset((a, b)))
    return pairs


def endpoint(words, verb, kind, reading, ask):
    stamps = list(mentions(" ".join(words)))
    d = y = 0
    if len(stamps) == 1:
        _, _, m, day, y = stamps[0]
        d = m * 100 + day
    return Endpoint(verb, fields(words, verb, kind, d, y), aliases(words), reading, ask)


def extract(win):
    text, _, _, condition, question = parts(" ".join(win.words))
    words = text.split()
    j = words.index("TARGET")
    left = " ".join(words[:j]).lower()
    kind = win.src["role"]
    if not kind:
        if re.search(r"\b(?:deadline|due|by)\s*$", left):
            kind = DUE
        elif re.search(r"\b(?:scheduled|booked|reserved|planned) (?:on|for)$", left):
            kind = SCHEDULED
    if (
        condition
        or question
        or "OTHER" in words
        or re.search(
            r"\b(?:never|not|would|could|might|maybe|allegedly|reportedly|instead|either|or|incorrect|cancelled|canceled)\b",
            text,
            re.IGNORECASE,
        )
    ):
        return [], 0
    return words, kind


def compare(key, left, right, links):
    if not left or not right:
        return 0
    if key == "serial" and left[0] != right[0]:
        return 0
    if left == right or (
        key in ("actor", "person") and frozenset((left, right)) in links
    ):
        return 1
    return -1


def inspect(win, scope, q):
    words, kind = extract(win)
    linked = bool(q.verb and sum(canon(w) == q.verb for w in words) == 1)
    actual = (
        fields(words, q.verb, kind, win.src["day"], win.src["year"]) if words else {}
    )
    links = q.aliases | aliases(words)
    signals = {
        key: compare(key, q.expected.get(key), actual.get(key), links)
        for key in FIELD_NAMES
    }
    # Only compare explicit question dates for a shared action in one clause.
    if not linked:
        signals["day"] = signals["year"] = 0
    if signals["role"] != 1:
        # A constraint does not pin the day of the actual occurrence.
        signals["day"] = signals["year"] = 0
    score, support = strength(win, scope, q.reading, q.ask)
    corroborated = any(
        signals[k] == 1 for k in ("person", "place", "object", "serial", "day", "order")
    )
    exact = matches(win.src, scope, q.ask)
    return signals, bool(
        words and score and support and (exact or (linked and corroborated))
    )


def field(left, right):
    # Encode actual equality, unknown and disagreement without exposing text.
    return {
        "left": int(bool(left)),
        "right": 0 if not right else 1 if not left or left == right else 2,
    }


def candidate(uid, signals, supported, keys):
    return {
        "uid": uid,
        "supported": supported,
        "fields": [field(1, signals[k]) for k in keys],
    }


def blocked(c):
    return any(
        x["left"] and x["right"] and x["left"] != x["right"] for x in c["fields"]
    )


def pool(r):
    return [
        c["uid"]
        for c in r["candidates"]
        if c["uid"] not in (0, r["old"]["uid"], r["other"])
        and c["supported"]
        and not blocked(c)
    ]


def pick(r):
    old = r["old"]
    if r["locked"] or not old["uid"] or not blocked(old):
        return old["uid"]
    keep = pool(r)
    return keep[0] if len(keep) == 1 else 0


def joint(a, b):
    x, y = pick(a), pick(b)
    return [
        0 if x == y and x != a["old"]["uid"] else x,
        0 if x == y and y != b["old"]["uid"] else y,
    ]


def survivors(group):
    return [c["uid"] for c in group if not blocked(c)]


def verify(pairs, options):
    for i in range(0, max(len(pairs), len(options)), 400):
        ps = pairs[i : i + 400]
        os = options[i : i + 400]
        assert proof("Contradiction", {"pairs": ps, "options": os}) == [
            [joint(*p) for p in ps],
            [survivors(g) for g in os],
        ]
    print(
        len(pairs),
        "pairs and",
        len(options),
        "candidate groups matched Lean",
        flush=True,
    )
