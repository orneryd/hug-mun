"""Local role assertions. No external name resolution or inferred attendance."""

import re
from enum import IntEnum

from neighbor_trial import proof


class Role(IntEnum):
    REPORTER = 1
    ORGANIZER = 2
    HOST = 3
    ATTENDEE = 4
    SCHEDULER = 5
    INVITEE = 6
    ASSOCIATED = 7
    WITNESS = 8
    RELAY = 9


VERBS = {
    "organize": Role.ORGANIZER,
    "organise": Role.ORGANIZER,
    "host": Role.HOST,
    "attend": Role.ATTENDEE,
    "schedule": Role.SCHEDULER,
    "book": Role.SCHEDULER,
    "report": Role.REPORTER,
    "say": Role.REPORTER,
    "tell": Role.REPORTER,
}
FORMS = {verb: role for verb, role in VERBS.items()}
for verb, role in VERBS.items():
    FORMS[verb + "s"] = role
    FORMS[verb.removesuffix("e") + "ed"] = role
    FORMS[verb.removesuffix("e") + "ing"] = role
FORMS.update(said=Role.REPORTER, told=Role.REPORTER)
ACTION = "|".join(sorted(FORMS, key=len, reverse=True))
SUBJECT = r"[\w'-]+"
UNRESOLVED = {
    "it",
    "they",
    "he",
    "she",
    "you",
    "we",
    "someone",
    "who",
    "the",
    "my",
    "our",
    "his",
    "her",
    "their",
    "was",
    "were",
    "is",
    "been",
    "to",
    "and",
    "in",
    "on",
    "at",
    "when",
    "by",
    "a",
    "an",
    "that",
    "are",
    "has",
    "have",
    "for",
}
UNSAFE = r"\b(?:never|not|no|if|unless|might|may|maybe|probably|could|would|should|\w+n't|possibly|rumored|unclear|whether)\b"
INTENT = r"(?:will|plan(?:s|ned|ning)? to|intend(?:s|ed)? to|(?:am|is|are) planning to|(?:am|is|are) going to|hope to|want to)"


def normalize(text):
    text = " ".join(text.replace("’", "'").split())
    text = re.sub(r"\bI'm\b", "I am", text, flags=re.IGNORECASE)
    return re.sub(r"\b(\w+)'ll\b", r"\1 will", text, flags=re.IGNORECASE)


def actor(word, question):
    if word.casefold() in UNRESOLVED or word.endswith("'s") or not word.isalpha():
        return ""
    if not question and not word[0].isupper():
        return ""
    return word.casefold()


def extract(span, *, question=False):
    """Return (actor, relation, asserted=1 or proposed=2) with no role inheritance."""
    s = normalize(span)
    if not question:
        if "?" in s or re.search(UNSAFE, s, re.IGNORECASE):
            return []
        # Only the immediate date-bearing action. Avoid attaching later activities.
        s = re.split(r"\bTARGET\b", s, maxsplit=1)[0]
        if "OTHER" in s:
            return []
        for split in list(
            re.finditer(
                rf"(?:,\s*|\b(?:and|but|then)\s+)(?={SUBJECT}\s+(?:(?:{INTENT})\s+)?(?:{ACTION})\b)",
                s,
                re.IGNORECASE,
            )
        )[::-1]:
            tail = s[split.end() :]
            if not re.search(rf"\b(?:{ACTION})\s+it\b", tail, re.IGNORECASE):
                s = tail
                break
    roles = []

    def add(name, role, mode=1):
        who = actor(name, question)
        if who:
            roles.append((who, int(role), mode))

    for m in re.finditer(
        rf"\b({SUBJECT})\s+(?:({INTENT})\s+|(?:just|recently|also|originally|already|have|has)\s+)?({ACTION})\b",
        s,
        re.IGNORECASE,
    ):
        name, modal, verb = m.groups()
        verb = verb.lower()
        if not question and not modal and verb in VERBS:
            continue
        add(name, FORMS[verb], 2 if modal or verb.endswith("ing") else 1)
    for m in re.finditer(
        rf"\b(hosted|organized|organised|scheduled|reported|attended) by ({SUBJECT})\b",
        s,
        re.IGNORECASE,
    ):
        pending = re.search(rf"\b{INTENT} be $", s[: m.start()], re.IGNORECASE)
        add(m[2], FORMS[m[1].lower()], 2 if pending else 1)
    for m in re.finditer(rf"\b({SUBJECT}) (?:was|is) invited\b", s, re.IGNORECASE):
        add(m[1], Role.INVITEE)
    if not question:
        for m in re.finditer(r"\b([A-Z]\w+)'s\s+\w+", s):
            add(m[1], Role.ASSOCIATED)
    return sorted(set(roles))


def request(ref):
    s = normalize(ref)
    roles = extract(s, question=True)
    if len(roles) == 1:
        return roles[0][:2]
    return None


def report_roles(text, source, relay):
    edges = [(source, int(Role.REPORTER), 1)]
    if relay:
        edges.append((source, int(Role.RELAY), 1))
    elif re.search(
        r"\bi (?:saw|witnessed|observed)\b", text, re.IGNORECASE
    ) and not re.search(UNSAFE, text, re.IGNORECASE):
        edges.append((source, int(Role.WITNESS), 1))
    return edges


def supports(x):
    return (
        x["who"] > 0
        and x["actor"] == x["who"]
        and x["wanted"] > 0
        and x["wanted"] == x["role"]
        and (x["mode"] == 1 or (x["mode"] == 2 and not x["actual"]))
    )


class Relation(IntEnum):
    UNKNOWN = 0
    COMPATIBLE = 1
    SEPARATE = 2
    RESCHEDULED = 3
    CONFLICT = 4


def relation(p):
    if not p["left"] or not p["right"]:
        return Relation.UNKNOWN
    if p["left"] != p["right"]:
        return Relation.SEPARATE
    if (
        not p["role"]
        or p["role"] != p["otherRole"]
        or min(p["firstDay"], p["nextDay"]) < 10000
    ):
        return Relation.UNKNOWN
    if p["firstDay"] == p["nextDay"]:
        return Relation.COMPATIBLE
    if p["role"] == 4 and p["revision"] and p["earlier"] < p["later"]:
        return Relation.RESCHEDULED
    return Relation.CONFLICT


def key(span):
    ids = re.findall(
        r"\b(booking|reservation|ticket|event)\s+(?:id\s+)?#?\s*([a-z]+\d+)\b",
        span,
        re.IGNORECASE,
    )
    return tuple(v.lower() for v in ids[0]) if len(ids) == 1 else None


def revision(span):
    s = normalize(span)
    return bool(
        not re.search(UNSAFE, s, re.IGNORECASE)
        and "?" not in s
        and "OTHER" not in s
        and not re.search(INTENT, s, re.IGNORECASE)
        and re.search(
            r"\b(?:rescheduled|postponed)\b[^,;.?!]*\b(?:to|for)\s+TARGET\b",
            s,
            re.IGNORECASE,
        )
    )


def pair(left, right):
    # Stable IDs are comparable only inside one scope and namespace.
    a, b = left["key"], right["key"]
    known = bool(a and b and left["scope"] == right["scope"] and a[0] == b[0])
    return {
        "left": int(known),
        "right": (1 if a == b else 2) if known else 0,
        "earlier": left["turn"],
        "later": right["turn"],
        "firstDay": left["stamp"],
        "nextDay": right["stamp"],
        "role": left["role"],
        "otherRole": right["role"],
        "revision": right["revision"],
    }


def verify(edges, pairs):
    assert proof("Participant", {"edges": edges, "pairs": pairs}) == [
        [supports(e) for e in edges],
        [relation(p) for p in pairs],
    ]
