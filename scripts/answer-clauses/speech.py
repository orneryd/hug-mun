"""A proposal about the function of a reply, never proof of an occurrence."""

import re
from dataclasses import dataclass
from functools import lru_cache

from reply_search import REQUEST
from span_read import bag

CLAUSE = re.compile(r"(?:[^.!?\n]|(?<=\d)\.(?=\d))+(?:[.!?]+|$|(?=\n))")
UNKNOWN = re.compile(
    r"\b(?:I|we) (?:don['’]t know|do not know|can['’]t|cannot|lack|am not sure|have no|need more)|\b(?:unclear|not enough information|unable to|no way to tell)\b",
    re.IGNORECASE,
)
DEFER = re.compile(
    r"\b(?:I|we)(?:['’]ll| will| can| shall| am going to| plan to)\s+(?:\w+ly\s+)?(?:check|confirm|tell|answer|find|ask|look|send|verify|research|review|get back|let|follow up|report|share)\b",
    re.IGNORECASE,
)
CORRECT = re.compile(
    r"\b(?:correction|I (?:meant|was wrong)|correct (?:time|date|number)|rather than|actually|to correct)\b",
    re.IGNORECASE,
)
FRAMING = re.compile(
    r"^(?:okay|ok|thanks|understood|got it|great question|good question|sure|of course|certainly|absolutely|happy to help|sounds good|that makes sense|let me know)[.!,:\s]*$",
    re.IGNORECASE,
)
HELP = re.compile(
    r"^(?:here (?:are|is)|I(?:['’]d| would) (?:recommend|suggest)|try |consider |use |start |you (?:can|could|should)|my (?:advice|suggestion)|\d+[.)]\s|[-*] )",
    re.IGNORECASE,
)
DATE = re.compile(
    r"\b(?:\d{1,2}:\d\d|[0-9]{1,4}[-/][0-9]{1,2}|(?:mon|tues|wednes|thurs|fri|satur|sun)day|today|tonight|tomorrow|yesterday|noon|midnight|morning|afternoon|evening|jan(?:uary)?|feb(?:ruary)?|march|april|may|june|july|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d+ ?(?:[ap]m|days?|hours?|weeks?|months?|years?))\b",
    re.IGNORECASE,
)
SLOTS = [
    (r"\b(?:when|what (?:time|date|day))\b", "time", DATE),
    (
        r"\b(?:how (?:many|much)|what (?:price|cost))\b",
        "quantity",
        re.compile(
            r"\d|\b(?:none|zero|one|two|three|four|five|six|seven|eight|nine|ten|free)\b",
            re.IGNORECASE,
        ),
    ),
    (
        r"\bwho\b",
        "person",
        re.compile(
            r"\b(?:[A-Z][a-z]+ (?:did|was|will|has|[A-Z]\w+)|(?:by|is|was) [A-Z]\w+|I did|[A-Z][a-z]+[.!]?$)"
        ),
    ),
    (
        r"\bwhere\b",
        "place",
        re.compile(
            r"\b(?:on|at|in|near|across|beside|inside|outside|between|behind|next to|opposite|north|south|east|west)\b",
            re.IGNORECASE,
        ),
    ),
]
SLOTS = [(re.compile(r, re.IGNORECASE), key, test) for r, key, test in SLOTS]


@dataclass(frozen=True)
class Act:
    start: int
    stop: int
    kind: str
    words: frozenset


def role(text):
    if text.endswith("?"):
        return "clarify"
    if DEFER.search(text):
        return "defer"
    if UNKNOWN.search(text):
        return "unknown"
    if CORRECT.search(text):
        return "correct"
    if FRAMING.fullmatch(text):
        return "ack"
    return "candidate"


@lru_cache(maxsize=512)
def analyze(request, reply):
    asked = bool(REQUEST.search(request))
    terms = bag(request)
    slots = [test for pattern, _, test in SLOTS if pattern.search(request)]
    result = []
    for match in CLAUSE.finditer(reply):
        text = match[0].strip()
        if not text:
            continue
        start = match.start() + len(match[0]) - len(match[0].lstrip())
        words = bag(text)
        kind = role(text)
        if kind in {"correct", "candidate"}:
            if not asked:
                kind = "unbound"
            elif (
                slots
                and not any(test.search(text) for test in slots)
                or not slots
                and not (words & terms or HELP.search(text))
            ):
                kind = "unresolved"
            elif kind != "correct":
                kind = "answer"
        result.append(Act(start, start + len(text), kind, words))
    return tuple(result)


def best(acts, want):
    valid = [a for a in acts if a.kind in {"answer", "correct"}]
    return max(
        valid,
        key=lambda a: (
            len(want & a.words),
            a.kind == "correct",
            len(a.words) >= 4,
            -a.start,
        ),
        default=None,
    )


def center(reply, act, want, width=160):
    # Move toward matching words inside a long clause without changing the text.
    if act.stop - act.start <= width:
        return act.start
    starts = range(act.start, act.stop - width + 1, width // 2)
    return max(
        [*starts, act.stop - width],
        key=lambda j: (len(bag(reply[j : j + width]) & want), -j),
    )
